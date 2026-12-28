from __future__ import annotations

import shutil
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from services.satellite_video import (
    fetch_satellite_grid_image,
    lat_lon_to_tile_xy,
    render_satellite_zoom_video,
)
from shorts_crew.gdrive_export import collect_job_review_assets, is_allowed_media_filename


def _fake_tile_png(color: tuple[int, int, int] = (24, 90, 140)) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (256, 256), color).save(buf, format="PNG")
    return buf.getvalue()


class TestSatelliteVideoService(unittest.TestCase):
    def test_lat_lon_to_tile_xy(self) -> None:
        x, y = lat_lon_to_tile_xy(21.1240, -11.4016, 12)
        self.assertEqual(x, 1918)
        self.assertEqual(y, 1802)
        self.assertTrue(is_allowed_media_filename("output.mp4"))

    def test_fetch_grid_and_render_zoom_mp4(self) -> None:
        if not shutil.which("ffmpeg"):
            self.skipTest("ffmpeg not available")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            voice_path = tmp_path / "voiceover.wav"
            ass_path = tmp_path / "captions.ass"
            out_mp4 = tmp_path / "output.mp4"

            # Create a 2-second silent WAV via ffmpeg
            import subprocess

            subprocess.run(
                [
                    "ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                    "-t", "2", str(voice_path),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            ass_path.write_text(
                "[Script Info]\nScriptType: v4.00+\nPlayResX: 540\nPlayResY: 960\n\n"
                "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
                "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
                "Alignment, MarginL, MarginR, MarginV, Encoding\n"
                "Style: Default,Liberation Sans,40,&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,3,1,2,20,20,120,1\n\n"
                "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
                "Dialogue: 0,0:00:00.00,0:00:02.00,Default,,0,0,0,,RICHET STRUCTURE\n",
                encoding="utf-8",
            )

            tile_bytes = _fake_tile_png()
            with patch("services.satellite_video._download_tile_bytes", return_value=tile_bytes):
                img = fetch_satellite_grid_image(21.1240, -11.4016, zoom=12, width=540, height=960)
                self.assertEqual(img.size, (540, 960))

                res = render_satellite_zoom_video(
                    lat=21.1240,
                    lon=-11.4016,
                    duration=2.0,
                    voiceover_path=voice_path,
                    ass_captions_path=ass_path,
                    output_path=out_mp4,
                    zoom=12,
                    fps=30,
                    width=540,
                    height=960,
                )

            self.assertTrue(out_mp4.exists())
            self.assertGreater(res["file_size_bytes"], 5000)
            self.assertEqual(res["fps"], 30)
            assets = collect_job_review_assets(tmp_path)
            self.assertTrue(assets["has_video"])
            self.assertEqual(assets["video_file"], "output.mp4")


if __name__ == "__main__":
    unittest.main()
