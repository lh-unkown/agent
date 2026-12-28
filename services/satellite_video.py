from __future__ import annotations

import math
import shutil
import subprocess
from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

try:
    import requests
except ImportError:  # pragma: no cover - fallback if requests not installed yet
    requests = None  # type: ignore[assignment]

ESRI_WORLD_IMAGERY_URL = (
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
)
TARGET_WIDTH = 1080
TARGET_HEIGHT = 1920
DEFAULT_ZOOM = 12
DEFAULT_FPS = 30
TILE_SIZE = 256
USER_AGENT = "ZoomedSecrets-SatelliteVideo/1.0"


def lat_lon_to_tile_xy(lat: float, lon: float, zoom: int) -> tuple[int, int]:
    """Convert geographic (lat, lon) coordinates to Web Mercator slippy tile (x, y)."""
    lat_clamped = max(-85.05112878, min(85.05112878, float(lat)))
    lon_wrapped = ((float(lon) + 180.0) % 360.0) - 180.0
    n = 1 << int(zoom)
    lat_rad = math.radians(lat_clamped)
    x = int((lon_wrapped + 180.0) / 360.0 * n)
    y = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
    x = max(0, min(n - 1, x))
    y = max(0, min(n - 1, y))
    return x, y


def _download_tile_bytes(url: str, timeout: int = 12) -> bytes | None:
    """Download a single Esri satellite tile using requests (or urllib fallback)."""
    headers = {"User-Agent": USER_AGENT}
    if requests is not None:
        try:
            resp = requests.get(url, headers=headers, timeout=timeout)
            if resp.status_code == 200 and resp.content:
                return resp.content
        except Exception:
            return None
    try:
        import urllib.request

        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except Exception:
        return None


def _cover_crop(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Resize and center-crop an image to exactly (target_w, target_h) preserving aspect ratio."""
    src_w, src_h = img.size
    if src_w == 0 or src_h == 0:
        return Image.new("RGB", (target_w, target_h), (6, 12, 24))
    scale = max(target_w / src_w, target_h / src_h)
    new_w = max(target_w, int(round(src_w * scale)))
    new_h = max(target_h, int(round(src_h * scale)))
    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def fetch_satellite_grid_image(
    lat: float,
    lon: float,
    zoom: int = DEFAULT_ZOOM,
    width: int = TARGET_WIDTH,
    height: int = TARGET_HEIGHT,
    output_path: Path | str | None = None,
) -> Image.Image:
    """Download a centered 3x3 Esri World Imagery grid at zoom level z and crop to 1080x1920."""
    z = max(1, min(18, int(zoom)))
    cx, cy = lat_lon_to_tile_xy(lat, lon, z)
    n = 1 << z

    mosaic = Image.new("RGB", (TILE_SIZE * 3, TILE_SIZE * 3), (8, 16, 30))
    hits = 0

    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            tx = (cx + dx) % n
            ty = cy + dy
            if ty < 0 or ty >= n:
                continue
            url = ESRI_WORLD_IMAGERY_URL.format(z=z, y=ty, x=tx)
            raw = _download_tile_bytes(url)
            if not raw:
                continue
            try:
                with Image.open(BytesIO(raw)) as tile:
                    mosaic.paste(tile.convert("RGB"), ((dx + 1) * TILE_SIZE, (dy + 1) * TILE_SIZE))
                    hits += 1
            except Exception:
                continue

    if hits == 0:
        raise RuntimeError(f"Failed to download Esri World Imagery tiles for ({lat}, {lon}) at z={z}.")

    base = _cover_crop(mosaic, width, height)

    # Subtle targeting reticle & coordinates stamp burned lightly into the base plate
    draw = ImageDraw.Draw(base, "RGBA")
    cx_px, cy_px = width // 2, height // 2
    draw.ellipse([cx_px - 62, cy_px - 62, cx_px + 62, cy_px + 62], outline=(34, 211, 238, 150), width=3)
    draw.ellipse([cx_px - 8, cy_px - 8, cx_px + 8, cy_px + 8], fill=(34, 211, 238, 220))
    draw.line([cx_px - 96, cy_px, cx_px - 68, cy_px], fill=(34, 211, 238, 180), width=3)
    draw.line([cx_px + 68, cy_px, cx_px + 96, cy_px], fill=(34, 211, 238, 180), width=3)
    draw.line([cx_px, cy_px - 96, cx_px, cy_px - 68], fill=(34, 211, 238, 180), width=3)
    draw.line([cx_px, cy_px + 68, cx_px, cy_px + 96], fill=(34, 211, 238, 180), width=3)

    if output_path is not None:
        out_p = Path(output_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        base.save(out_p, format="PNG")
    return base


def _escape_ffmpeg_filter_path(path: Path) -> str:
    return path.resolve().as_posix().replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def render_satellite_zoom_video(
    lat: float,
    lon: float,
    duration: float,
    voiceover_path: str | Path,
    ass_captions_path: str | Path | None = None,
    output_path: str | Path = "output.mp4",
    zoom: int = DEFAULT_ZOOM,
    fps: int = DEFAULT_FPS,
    width: int = TARGET_WIDTH,
    height: int = TARGET_HEIGHT,
) -> dict[str, Any]:
    """Fetch a 3x3 Esri World Imagery mosaic and render a smooth z=1.0 -> z=1.8 zoom-in MP4.

    Burns in captions.ass (when provided and exists), muxes voiceover audio, and adds a subtle
    `Imagery: Esri World Imagery` attribution footer.
    """
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg binary is not installed or not on PATH.")

    voice_p = Path(voiceover_path)
    if not voice_p.exists():
        raise FileNotFoundError(f"Voiceover audio file not found: {voice_p}")

    out_p = Path(output_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    dur = max(2.0, float(duration))
    total_frames = max(int(round(dur * fps)), fps)
    zoom_step = 0.8 / max(total_frames - 1, 1)  # Smoothly ramps from z=1.0 to z=1.8

    # 1. Fetch & stitch 3x3 satellite grid into a crisp 1080x1920 base plate
    base_plate_path = out_p.parent / "satellite_base.png"
    fetch_satellite_grid_image(
        lat=lat,
        lon=lon,
        zoom=zoom,
        width=width,
        height=height,
        output_path=base_plate_path,
    )

    # 2. Build FFmpeg zoompan + optional ASS captions + subtle attribution footer
    # Upscale 2x prior to zoompan for smoother sub-pixel zoom interpolation
    zoompan_filter = (
        f"scale={width * 2}:{height * 2}:flags=lanczos,"
        f"zoompan=z='min(1.0+on*{zoom_step:.8f},1.8)':"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={total_frames}:s={width}x{height}:fps={fps}"
    )

    # Subtle target attribution footer at bottom center
    footer_filter = (
        "drawtext=text='Imagery\\: Esri World Imagery':"
        "fontsize=22:fontcolor=white@0.72:box=1:boxcolor=black@0.38:boxborderw=8:"
        "x=(w-text_w)/2:y=h-48"
    )

    vf_parts = [zoompan_filter, footer_filter]
    ass_p = Path(ass_captions_path) if ass_captions_path else None
    burned_captions = False
    if ass_p is not None and ass_p.exists():
        vf_parts.append(f"ass='{_escape_ffmpeg_filter_path(ass_p)}'")
        burned_captions = True

    def _run_ffmpeg(filters: list[str]) -> None:
        cmd = [
            ffmpeg,
            "-y",
            "-loop",
            "1",
            "-i",
            str(base_plate_path),
            "-i",
            str(voice_p),
            "-t",
            f"{dur:.3f}",
            "-vf",
            ",".join(filters),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "21",
            "-pix_fmt",
            "yuv420p",
            "-r",
            str(fps),
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-movflags",
            "+faststart",
            "-shortest",
            str(out_p),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=240)

    try:
        _run_ffmpeg(vf_parts)
    except subprocess.CalledProcessError:
        # Fallback if libass or drawtext font is missing in a minimal container build
        burned_captions = False
        _run_ffmpeg([zoompan_filter])

    size_bytes = out_p.stat().st_size if out_p.exists() else 0
    return {
        "video_path": str(out_p),
        "base_image_path": str(base_plate_path),
        "duration_seconds": round(dur, 2),
        "width": width,
        "height": height,
        "fps": fps,
        "zoom_level": zoom,
        "burned_captions": burned_captions,
        "file_size_bytes": size_bytes,
    }
