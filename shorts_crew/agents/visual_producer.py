from __future__ import annotations

import json
import math
import textwrap
import urllib.error
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

from ..models import SceneBeat, ShortJob, VisualAsset
from .base import AgentContext, BaseAgent


PALETTES = [
    ("#05070F", "#0C1E35", "#22D3EE", "#C084FC"),
    ("#050814", "#101E38", "#38BDF8", "#A855F7"),
    ("#060913", "#0D2433", "#2DD4BF", "#E879F9"),
    ("#080716", "#1A1238", "#22D3EE", "#F472B6"),
    ("#04070E", "#0B1B30", "#38BDF8", "#C084FC"),
]


class VisualProducerAgent(BaseAgent):
    name = "VisualProducerAgent"
    role = "Visual & B-Roll Designer"
    stage = "visuals"

    def run(self, job: ShortJob, ctx: AgentContext) -> tuple[str, dict[str, Any]]:
        if not job.script or not job.voice:
            raise ValueError("VisualProducerAgent requires job.script and job.voice.")

        scenes_dir = Path(job.output_dir) / "scenes"
        scenes_dir.mkdir(parents=True, exist_ok=True)
        w, h = ctx.config.video.width, ctx.config.video.height
        topic_meta = job.topic.metadata if job.topic and isinstance(job.topic.metadata, dict) else {}

        durations = _allocate_scene_durations(job.script.scenes, job.voice.duration_seconds)
        assets: list[VisualAsset] = []
        sat_hits = 0
        pexels_hits = 0

        # Attempt to fetch a real satellite mosaic ONCE per job when coordinates exist
        satellite_base: Image.Image | None = None
        if "lat" in topic_meta and "lon" in topic_meta:
            try:
                lat = float(topic_meta["lat"])
                lon = float(topic_meta["lon"])
                base_zoom = int(topic_meta.get("zoom", 11))
                satellite_base = _fetch_satellite_mosaic(lat, lon, base_zoom, w, h)
            except Exception:
                satellite_base = None

        for idx, (scene, dur) in enumerate(zip(job.script.scenes, durations)):
            out_path = scenes_dir / f"scene_{scene.index:02d}.png"
            bg_image = None
            source = "satellite_hud_card"

            if satellite_base is not None:
                # Progressive "Google Earth zoom" feel across scenes!
                zoom_factor = 1.0 + idx * 0.14
                bg_image = _zoom_crop(satellite_base, zoom_factor, w, h)
                source = "esri_satellite+hud"
                sat_hits += 1
            elif ctx.env.pexels_api_key:
                bg_image = self._try_fetch_pexels(scene.visual_query, ctx.env.pexels_api_key, w, h)
                if bg_image is not None:
                    source = "pexels+hud"
                    pexels_hits += 1

            self._render_scene_card(
                out_path=out_path,
                scene=scene,
                scene_pos=idx,
                total_scenes=len(job.script.scenes),
                width=w,
                height=h,
                channel_handle=ctx.config.channel_handle,
                channel_name=ctx.config.channel_name,
                topic_title=job.topic.title if job.topic else job.script.topic,
                coordinates_label=str(topic_meta.get("coordinates_label", "")),
                region_label=str(topic_meta.get("region", "")),
                bg_image=bg_image,
                theme_colors=(
                    ctx.config.video.theme_primary,
                    ctx.config.video.theme_secondary,
                    ctx.config.video.accent_color,
                    ctx.config.video.accent_secondary,
                ),
            )
            assets.append(
                VisualAsset(
                    scene_index=scene.index,
                    image_path=str(out_path),
                    source=source,
                    width=w,
                    height=h,
                    query=scene.visual_query,
                    duration_seconds=round(dur, 3),
                )
            )

        job.visuals = assets
        return (
            f"Prepared {len(assets)} vertical {w}x{h} ZoomedSecrets visuals ({sat_hits} real satellite, {pexels_hits} Pexels, {len(assets) - sat_hits - pexels_hits} HUD cards).",
            {"count": len(assets), "satellite_hits": sat_hits, "pexels_hits": pexels_hits, "resolution": f"{w}x{h}"},
        )

    def _try_fetch_pexels(self, query: str, api_key: str, target_w: int, target_h: int) -> Image.Image | None:
        encoded = urllib.parse.quote_plus(query or "earth from space")
        url = f"https://api.pexels.com/v1/search?query={encoded}&orientation=portrait&per_page=3"
        try:
            req = urllib.request.Request(
                url,
                headers={"Authorization": api_key, "User-Agent": "ZoomedSecrets-ShortsCrew/0.1"},
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            photos = data.get("photos", [])
            if not photos:
                return None
            img_url = photos[0]["src"].get("large2x") or photos[0]["src"].get("portrait")
            if not img_url:
                return None
            img_req = urllib.request.Request(img_url, headers={"User-Agent": "ZoomedSecrets-ShortsCrew/0.1"})
            with urllib.request.urlopen(img_req, timeout=15) as resp:
                im = Image.open(BytesIO(resp.read())).convert("RGB")
            return _cover_crop(im, target_w, target_h)
        except (urllib.error.URLError, TimeoutError, KeyError, OSError):
            return None

    def _render_scene_card(
        self,
        out_path: Path,
        scene: SceneBeat,
        scene_pos: int,
        total_scenes: int,
        width: int,
        height: int,
        channel_handle: str,
        channel_name: str,
        topic_title: str,
        coordinates_label: str,
        region_label: str,
        bg_image: Image.Image | None,
        theme_colors: tuple[str, str, str, str],
    ) -> None:
        c1, c2, acc1, acc2 = PALETTES[scene_pos % len(PALETTES)]
        if scene_pos == 0:
            c1, c2, acc1, acc2 = theme_colors
        a1 = _hex_to_rgb(acc1)
        a2 = _hex_to_rgb(acc2)

        if bg_image is not None:
            enhanced = ImageEnhance.Contrast(bg_image.convert("RGB")).enhance(1.12)
            base = enhanced.convert("RGBA")
            # Darker cinematic gradient scrim top/bottom so satellite center stays bright & vivid!
            scrim = _make_cinematic_scrim(width, height)
            base = Image.alpha_composite(base, scrim)
        else:
            base = _make_vertical_gradient(width, height, _hex_to_rgb(c1), _hex_to_rgb(c2)).convert("RGBA")
            glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
            for r in range(420, 60, -45):
                alpha = max(3, int(18 * (1 - r / 460)))
                gd.ellipse([width - 260 - r, 320 - r, width - 260 + r, 320 + r], fill=(*a1, alpha))
                gd.ellipse([220 - r, height - 520 - r, 220 + r, height - 520 + r], fill=(*a2, alpha))
            # Subtle radar rings centered in hero area (Earth scan vibe)
            cx, cy = width // 2, int(height * 0.44)
            for rad in (180, 290, 410):
                gd.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(*a1, 48), width=2)
            gd.line([(cx - 460, cy), (cx + 460, cy)], fill=(*a1, 30), width=2)
            gd.line([(cx, cy - 460), (cx, cy + 460)], fill=(*a1, 30), width=2)
            base = Image.alpha_composite(base, glow)

        draw = ImageDraw.Draw(base, "RGBA")

        # Subtle HUD corner brackets around satellite viewport (centered in open space below card)
        cx, cy = width // 2, int(height * 0.51)
        rx, ry = 390, 270
        bracket = 48
        bcol = (*a1, 195)
        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            px, py = cx + sx * rx, cy + sy * ry
            draw.line([(px, py), (px - sx * bracket, py)], fill=bcol, width=4)
            draw.line([(px, py), (px, py - sy * bracket)], fill=bcol, width=4)

        # Tiny pulsing center reticle on real satellite images
        if bg_image is not None:
            draw.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], outline=(*a1, 220), width=3)
            draw.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(*a2, 240))

        # Top progress segments
        margin_x = 64
        seg_gap = 12
        usable_w = width - 2 * margin_x - seg_gap * (total_scenes - 1)
        seg_w = usable_w / max(1, total_scenes)
        for i in range(total_scenes):
            x0 = margin_x + i * (seg_w + seg_gap)
            color = (*a1, 245) if i <= scene_pos else (255, 255, 255, 70)
            draw.rounded_rectangle([x0, 86, x0 + seg_w, 96], radius=5, fill=color)

        font_brand = _load_font(34, bold=True)
        font_sub = _load_font(28, bold=False)
        font_badge = _load_font(30, bold=True)
        font_coords = _load_font(30, bold=True)

        # Header brand + live scan indicator
        draw.text((margin_x, 126), channel_name.upper(), font=font_brand, fill=(248, 250, 252, 245))
        draw.text((margin_x, 168), f"{channel_handle}  •  EARTH SCAN", font=font_sub, fill=(*a1, 235))

        # Top-right coordinates pill if available
        if coordinates_label:
            cb = draw.textbbox((0, 0), coordinates_label, font=font_coords)
            cw = cb[2] - cb[0] + 40
            draw.rounded_rectangle(
                [width - margin_x - cw, 128, width - margin_x, 184],
                radius=28,
                fill=(5, 7, 15, 205),
                outline=(*a1, 190),
                width=2,
            )
            draw.text((width - margin_x - cw + 20, 140), coordinates_label, font=font_coords, fill=(250, 204, 21, 255))

        # Clean upper-middle headline badge + text card (keeps center satellite view visible when real imagery exists!)
        card_top = 248 if bg_image is not None else 450
        text_lines = []
        for raw_line in scene.on_screen_text.split("\n"):
            text_lines.extend(textwrap.wrap(raw_line.upper(), width=18))
        text_lines = text_lines[:4]
        font_title = _load_font(56 if bg_image is not None else 66, bold=True)
        line_h = 68 if bg_image is not None else 82
        card_h = 128 + len(text_lines) * line_h + 36
        card_bottom = min(card_top + card_h, 1140)

        draw.rounded_rectangle(
            [margin_x, card_top, width - margin_x, card_bottom],
            radius=34,
            fill=(5, 8, 18, 185 if bg_image is not None else 195),
            outline=(*a1, 175),
            width=3,
        )

        # Scene badge pill
        badge_text = f"0{scene.index}  •  {scene.label}"
        bb = draw.textbbox((0, 0), badge_text, font=font_badge)
        bw = bb[2] - bb[0] + 46
        draw.rounded_rectangle(
            [margin_x + 36, card_top + 32, margin_x + 36 + bw, card_top + 88],
            radius=28,
            fill=(*a2, 235),
        )
        draw.text((margin_x + 59, card_top + 43), badge_text, font=font_badge, fill=(255, 255, 255, 255))

        # Headline text
        start_y = card_top + 114
        for li, line in enumerate(text_lines):
            draw.text((margin_x + 36, start_y + li * line_h), line, font=font_title, fill=(248, 250, 252, 255))

        # Subtle bottom metadata footer (below caption safe zone)
        footer_parts = [p for p in [region_label, _shorten(topic_title, 34)] if p]
        footer_text = "  •  ".join(footer_parts) if footer_parts else topic_title
        draw.text((margin_x, height - 110), footer_text, font=_load_font(26, bold=False), fill=(248, 250, 252, 165))
        if bg_image is not None:
            draw.text(
                (margin_x, height - 74),
                "Imagery: Esri World Imagery / Satellite View",
                font=_load_font(20, bold=False),
                fill=(248, 250, 252, 110),
            )

        base.convert("RGB").save(out_path, format="PNG")


def _latlon_to_tile(lat: float, lon: float, zoom: int) -> tuple[int, int]:
    lat_rad = math.radians(max(-85.05, min(85.05, lat)))
    n = 2.0 ** zoom
    xtile = int((lon + 180.0) / 360.0 * n)
    ytile = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
    return xtile, ytile


def _fetch_satellite_mosaic(lat: float, lon: float, zoom: int, target_w: int, target_h: int) -> Image.Image | None:
    """Fetch a 3x3 Esri World Imagery tile mosaic (public satellite tiles, no API key)."""
    cx, cy = _latlon_to_tile(lat, lon, zoom)
    tile_size = 256
    mosaic = Image.new("RGB", (tile_size * 3, tile_size * 3))
    hits = 0
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            tx = cx + dx
            ty = cy + dy
            url = (
                f"https://server.arcgisonline.com/ArcGIS/rest/services/"
                f"World_Imagery/MapServer/tile/{zoom}/{ty}/{tx}"
            )
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "ZoomedSecrets-ShortsCrew/0.1"})
                with urllib.request.urlopen(req, timeout=8) as resp:
                    tile = Image.open(BytesIO(resp.read())).convert("RGB")
                mosaic.paste(tile, ((dx + 1) * tile_size, (dy + 1) * tile_size))
                hits += 1
            except Exception:
                continue
    if hits < 5:
        return None
    return _cover_crop(mosaic, target_w, target_h)


def _zoom_crop(img: Image.Image, zoom: float, target_w: int, target_h: int) -> Image.Image:
    if zoom <= 1.01:
        return img.copy()
    cw = max(100, int(img.width / zoom))
    ch = max(100, int(img.height / zoom))
    left = (img.width - cw) // 2
    top = (img.height - ch) // 2
    return img.crop((left, top, left + cw, top + ch)).resize((target_w, target_h), Image.Resampling.LANCZOS)


def _make_cinematic_scrim(w: int, h: int) -> Image.Image:
    col = Image.new("RGBA", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        if t < 0.25:
            alpha = int(175 - (t / 0.25) * 115)
        elif t > 0.65:
            alpha = int(55 + ((t - 0.65) / 0.35) * 150)
        else:
            alpha = 40
        col.putpixel((0, y), (5, 8, 18, max(0, min(220, alpha))))
    return col.resize((w, h), Image.Resampling.BILINEAR)


def _allocate_scene_durations(scenes: list[SceneBeat], total_audio_seconds: float) -> list[float]:
    weights = [max(1.5, len(s.narration.split()) / 2.5) for s in scenes]
    total_w = sum(weights) or 1.0
    return [total_audio_seconds * (wt / total_w) for wt in weights]


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except ValueError:
        return (5, 7, 15)


def _make_vertical_gradient(w: int, h: int, top_rgb: tuple[int, int, int], bot_rgb: tuple[int, int, int]) -> Image.Image:
    grad = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(top_rgb[0] + (bot_rgb[0] - top_rgb[0]) * t)
        g = int(top_rgb[1] + (bot_rgb[1] - top_rgb[1]) * t)
        b = int(top_rgb[2] + (bot_rgb[2] - top_rgb[2]) * t)
        grad.putpixel((0, y), (r, g, b))
    return grad.resize((w, h), Image.Resampling.BILINEAR)


def _cover_crop(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    src_ratio = img.width / img.height
    dst_ratio = target_w / target_h
    if src_ratio > dst_ratio:
        new_h = target_h
        new_w = int(new_h * src_ratio)
    else:
        new_w = target_w
        new_h = int(new_w / src_ratio)
    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    bundled_dir = Path(__file__).resolve().parent.parent / "assets" / "fonts"
    candidates = (
        [
            str(bundled_dir / "DejaVuSans-Bold.ttf"),
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        ]
        if bold
        else [
            str(bundled_dir / "DejaVuSans.ttf"),
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _shorten(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."
