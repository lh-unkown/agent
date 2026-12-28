from __future__ import annotations

import math
import shutil
import subprocess
from io import BytesIO
from pathlib import Path
from typing import Tuple

import requests
from PIL import Image, ImageDraw

TILE_SIZE = 256
ESRI_TILE_URL = (
    "https://server.arcgisonline.com/ArcGIS/rest/services/"
    "World_Imagery/MapServer/tile/{z}/{y}/{x}"
)
ATTRIBUTION_TEXT = "Imagery: Esri World Imagery"
USER_AGENT = "ZoomedSecrets-HQ/1.0 (https://zoomedsecrets-hq.cloud.run/)"


def lat_lon_to_tile(lat: float, lon: float, zoom: int) -> Tuple[float, float]:
    """Convert geographic (lat, lon) in degrees to Web Mercator slippy tile coordinates (x, y).

    Returns fractional tile coordinates so callers can compute both integer tile
    indices (int(x), int(y)) and the exact sub-tile offset.
    """
    lat = max(-85.05112878, min(85.05112878, float(lat)))
    lon = float(lon)
    n = 2.0 ** zoom
    x = (lon + 180.0) / 360.0 * n
    lat_rad = math.radians(lat)
    y = (1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n
    return x, y


def _fetch_tile(z: int, x: int, y: int, timeout: float = 15.0) -> Image.Image:
    """Download a single Esri World Imagery tile, wrapping x across the antimeridian."""
    n = 2 ** z
    x_wrapped = x % n
    y_clamped = max(0, min(n - 1, y))
    url = ESRI_TILE_URL.format(z=z, y=y_clamped, x=x_wrapped)
    resp = requests.get(
        url,
        headers={"User-Agent": USER_AGENT},
        timeout=timeout,
    )
    resp.raise_for_status()
    return Image.open(BytesIO(resp.content)).convert("RGB")


def _fallback_tile(x: int, y: int) -> Image.Image:
    """Create a subtle dark-slate placeholder tile if a tile download fails."""
    img = Image.new("RGB", (TILE_SIZE, TILE_SIZE), (18, 28, 42))
    draw = ImageDraw.Draw(img)
    draw.rectangle([(0, 0), (TILE_SIZE - 1, TILE_SIZE - 1)], outline=(34, 52, 74))
    return img


def download_satellite_grid(
    lat: float,
    lon: float,
    zoom: int = 12,
    output_size: Tuple[int, int] = (1080, 1920),
    timeout: float = 15.0,
) -> Image.Image:
    """Download a centered 3x3 grid of Esri World Imagery tiles and crop to 9:16.

    Stitches the 9 tiles (768x768) around the target coordinate, centers the 9:16
    crop on the exact fractional (lat, lon) pixel inside the center tile, and
    upscales to `output_size` (default 1080x1920) with Lanczos resampling.
    """
    fx, fy = lat_lon_to_tile(lat, lon, zoom)
    cx, cy = int(math.floor(fx)), int(math.floor(fy))
    frac_x, frac_y = fx - cx, fy - cy

    grid_w, grid_h = TILE_SIZE * 3, TILE_SIZE * 3
    canvas = Image.new("RGB", (grid_w, grid_h))

    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            try:
                tile = _fetch_tile(zoom, cx + dx, cy + dy, timeout=timeout)
            except Exception:
                tile = _fallback_tile(cx + dx, cy + dy)
            canvas.paste(tile, ((dx + 1) * TILE_SIZE, (dy + 1) * TILE_SIZE))

    # Exact pixel position of (lat, lon) on the stitched 768x768 canvas
    target_px = TILE_SIZE + frac_x * TILE_SIZE
    target_py = TILE_SIZE + frac_y * TILE_SIZE

    target_w, target_h = output_size
    aspect = target_w / target_h  # 9/16 = 0.5625

    crop_h = grid_h
    crop_w = int(round(crop_h * aspect))
    if crop_w > grid_w:
        crop_w = grid_w
        crop_h = int(round(crop_w / aspect))

    left = int(round(target_px - crop_w / 2.0))
    top = int(round(target_py - crop_h / 2.0))
    left = max(0, min(grid_w - crop_w, left))
    top = max(0, min(grid_h - crop_h, top))

    cropped = canvas.crop((left, top, left + crop_w, top + crop_h))
    return cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)


def _escape_ffmpeg_path(path: Path) -> str:
    """Escape a filesystem path for use inside an FFmpeg filtergraph string."""
    return (
        path.resolve()
        .as_posix()
        .replace("\\", "/")
        .replace(":", "\\:")
        .replace("'", "\\'")
    )


def render_satellite_zoom_video(
    lat: float,
    lon: float,
    duration: float,
    voiceover_path: str | Path,
    ass_captions_path: str | Path | None = None,
    output_path: str | Path | None = None,
    zoom: int = 12,
    fps: int = 30,
    width: int = 1080,
    height: int = 1920,
    start_zoom: float = 1.0,
    end_zoom: float = 1.8,
) -> Path:
    """Fetch satellite tiles for (lat, lon) and render a smooth zoom-in MP4 via FFmpeg.

    Args:
        lat: Target latitude in degrees.
        lon: Target longitude in degrees.
        duration: Video duration in seconds (typically audio duration).
        voiceover_path: Path to the voiceover audio file (e.g. voiceover.mp3).
        ass_captions_path: Optional path to ASS subtitles file (e.g. captions.ass).
        output_path: Destination MP4 path. Defaults to `<voiceover_dir>/output.mp4`.
        zoom: Slippy map zoom level (12 or 13 recommended).
        fps: Output video frame rate (default 30).
        width: Output video width (default 1080).
        height: Output video height (default 1920).
        start_zoom: Initial zoompan magnification (default 1.0).
        end_zoom: Final zoompan magnification (default 1.8).

    Returns:
        Path to the rendered MP4 file.
    """
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg binary is not installed or not on PATH.")

    voice_path = Path(voiceover_path)
    if not voice_path.exists():
        raise FileNotFoundError(f"Voiceover audio not found: {voice_path}")

    out_path = Path(output_path) if output_path else (voice_path.parent / "output.mp4")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    base_img_path = out_path.parent / "satellite_base.png"
    base_img = download_satellite_grid(
        lat=lat,
        lon=lon,
        zoom=zoom,
        output_size=(width, height),
    )
    base_img.save(base_img_path, format="PNG")

    dur = max(1.0, float(duration))
    total_frames = max(int(round(dur * fps)), fps)
    zoom_delta = max(0.0, float(end_zoom) - float(start_zoom))
    z_step = zoom_delta / max(1, total_frames - 1)

    zoompan_filter = (
        f"zoompan="
        f"z='min({start_zoom:.4f}+on*{z_step:.6f},{end_zoom:.4f})':"
        f"x='iw/2-(iw/zoom/2)':"
        f"y='ih/2-(ih/zoom/2)':"
        f"d={total_frames}:"
        f"s={width}x{height}:"
        f"fps={fps}"
    )

    ass_path = Path(ass_captions_path) if ass_captions_path else None
    has_ass = ass_path is not None and ass_path.exists()

    drawtext_filter = (
        f"drawtext=text='{ATTRIBUTION_TEXT}':"
        f"fontcolor=white@0.72:fontsize=24:"
        f"box=1:boxcolor=black@0.42:boxborderw=8:"
        f"x=(w-text_w)/2:y=h-text_h-36"
    )

    def _run_ffmpeg(with_ass: bool, with_drawtext: bool) -> None:
        filters = [zoompan_filter]
        if with_ass and ass_path is not None:
            filters.append(f"ass='{_escape_ffmpeg_path(ass_path)}'")
        if with_drawtext:
            filters.append(drawtext_filter)
        filters.append("format=yuv420p")

        cmd = [
            ffmpeg,
            "-y",
            "-loop",
            "1",
            "-i",
            str(base_img_path),
            "-i",
            str(voice_path),
            "-vf",
            ",".join(filters),
            "-t",
            f"{dur:.3f}",
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "21",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-movflags",
            "+faststart",
            "-shortest",
            str(out_path),
        ]
        subprocess.run(
            cmd,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=240,
        )

    # Try full pipeline (ASS + attribution), then gracefully degrade if a filter is unavailable
    attempts = [
        (has_ass, True),
        (False, True),
        (has_ass, False),
        (False, False),
    ]
    last_err: Exception | None = None
    for with_ass, with_drawtext in attempts:
        try:
            _run_ffmpeg(with_ass=with_ass, with_drawtext=with_drawtext)
            return out_path
        except subprocess.CalledProcessError as exc:
            last_err = exc
            continue

    raise RuntimeError(f"FFmpeg failed to render satellite video: {last_err}")
