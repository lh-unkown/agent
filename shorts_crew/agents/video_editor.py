from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from ..models import RenderArtifact, ShortJob, WordTiming
from .base import AgentContext, BaseAgent


class VideoEditorAgent(BaseAgent):
    name = "VideoEditorAgent"
    role = "Editor & Caption Specialist"
    stage = "editing"

    def run(self, job: ShortJob, ctx: AgentContext) -> tuple[str, dict[str, Any]]:
        if not job.visuals or not job.voice or not job.script:
            raise ValueError("VideoEditorAgent requires job.script, job.voice, and job.visuals.")

        out_dir = Path(job.output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        w, h, fps = ctx.config.video.width, ctx.config.video.height, ctx.config.video.fps

        # 1. Generate SRT & styled ASS karaoke-chunk captions
        srt_path = out_dir / "captions.srt"
        ass_path = out_dir / "captions.ass"
        _write_srt(job.voice.word_timings, srt_path)
        _write_ass(
            job.voice.word_timings,
            ass_path,
            width=w,
            height=h,
            highlight_hex=ctx.config.video.caption_highlight,
        )

        # Export cover thumbnail and animated mobile review GIF immediately
        thumb_path = out_dir / "thumbnail.png"
        shutil.copyfile(job.visuals[0].image_path, thumb_path)
        preview_gif_path = _build_animated_preview_gif(job, out_dir)

        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            artifact = RenderArtifact(
                video_path="",
                thumbnail_path=str(thumb_path),
                captions_srt_path=str(srt_path),
                captions_ass_path=str(ass_path),
                duration_seconds=round(job.voice.duration_seconds, 2),
                width=w,
                height=h,
                fps=fps,
                has_audio=Path(job.voice.audio_path).exists(),
                file_size_bytes=thumb_path.stat().st_size,
                burned_captions=False,
            )
            job.render = artifact
            return (
                f"Prepared mobile review bundle ({len(job.visuals)} vertical {w}x{h} frames, animated preview.gif, voiceover, SRT/ASS captions, thumbnail). Run FFmpeg locally to encode MP4.",
                {
                    "mode": "preproduction_only",
                    "duration_seconds": artifact.duration_seconds,
                    "resolution": f"{w}x{h}",
                    "has_audio": artifact.has_audio,
                    "preview_gif": bool(preview_gif_path),
                    "burned_captions": False,
                },
            )

        # 2. If target GPS coordinates exist, render smooth z=1.0 -> z=1.8 satellite zoom-in directly to output.mp4
        topic_meta = job.topic.metadata if job.topic and isinstance(job.topic.metadata, dict) else {}
        if "lat" in topic_meta and "lon" in topic_meta:
            try:
                from services.satellite_video import render_satellite_zoom_video

                sat_out = out_dir / "output.mp4"
                sat_zoom = max(12, min(13, int(topic_meta.get("zoom", 12))))
                sat_res = render_satellite_zoom_video(
                    lat=float(topic_meta["lat"]),
                    lon=float(topic_meta["lon"]),
                    duration=job.voice.duration_seconds,
                    voiceover_path=job.voice.audio_path,
                    ass_captions_path=ass_path,
                    output_path=sat_out,
                    zoom=sat_zoom,
                    fps=fps,
                    width=w,
                    height=h,
                )
                # Keep short.mp4 alias synced so existing CLI/tests remain compatible
                shutil.copyfile(sat_out, out_dir / "short.mp4")
                artifact = RenderArtifact(
                    video_path=str(sat_out),
                    thumbnail_path=str(thumb_path),
                    captions_srt_path=str(srt_path),
                    captions_ass_path=str(ass_path),
                    duration_seconds=sat_res["duration_seconds"],
                    width=sat_res["width"],
                    height=sat_res["height"],
                    fps=sat_res["fps"],
                    has_audio=Path(job.voice.audio_path).exists(),
                    file_size_bytes=sat_res["file_size_bytes"],
                    burned_captions=sat_res["burned_captions"],
                )
                job.render = artifact
                size_mb = artifact.file_size_bytes / (1024 * 1024)
                return (
                    f"Rendered real Esri satellite zoom MP4 ({artifact.width}x{artifact.height}, {artifact.duration_seconds:.1f}s, {size_mb:.2f} MB, z={sat_zoom}).",
                    {
                        "mode": "satellite_zoom_mp4",
                        "duration_seconds": artifact.duration_seconds,
                        "size_mb": round(size_mb, 2),
                        "resolution": f"{artifact.width}x{artifact.height}",
                        "burned_captions": artifact.burned_captions,
                        "has_audio": artifact.has_audio,
                        "zoom_level": sat_zoom,
                    },
                )
            except Exception:
                # Fall through gracefully to standard scene-clip concat if tile download fails
                pass

        # 3. Fallback: Render each scene clip with smooth Ken Burns zoom (if enabled)
        clips_dir = out_dir / "clips"
        clips_dir.mkdir(parents=True, exist_ok=True)
        clip_paths: list[Path] = []
        for idx, vis in enumerate(job.visuals):
            clip_path = clips_dir / f"clip_{vis.scene_index:02d}.mp4"
            dur = max(1.5, float(vis.duration_seconds))
            frames = max(int(round(dur * fps)), fps)
            if ctx.config.video.use_ken_burns:
                # Subtle zoom in on even scenes, zoom out on odd scenes
                if idx % 2 == 0:
                    z_expr = f"min(zoom+0.0008,1.08)"
                else:
                    z_expr = f"if(eq(on,1),1.07,max(zoom-0.0007,1.0))"
                vf = (
                    f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,"
                    f"crop={w*2}:{h*2},"
                    f"zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={w}x{h}:fps={fps},"
                    f"format=yuv420p"
                )
            else:
                vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},format=yuv420p"

            cmd = [
                ffmpeg,
                "-y",
                "-loop",
                "1",
                "-i",
                vis.image_path,
                "-t",
                f"{dur:.3f}",
                "-vf",
                vf,
                "-r",
                str(fps),
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "23",
                "-an",
                str(clip_path),
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
            clip_paths.append(clip_path)

        # 3. Concat scene clips
        concat_txt = clips_dir / "concat.txt"
        concat_txt.write_text(
            "\n".join(f"file '{p.resolve().as_posix()}'" for p in clip_paths) + "\n",
            encoding="utf-8",
        )
        silent_video = out_dir / "raw_video.mp4"
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_txt),
                "-c",
                "copy",
                str(silent_video),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=120,
        )

        # 4. Burn ASS captions + mux narration (+ optional ducked background music)
        final_video = out_dir / "short.mp4"
        burned = True
        bg_music = Path(ctx.env.bg_music_path) if ctx.env.bg_music_path else None
        use_bg = bg_music is not None and bg_music.exists()

        # Escape ASS path cleanly for ffmpeg filtergraph
        ass_escaped = ass_path.resolve().as_posix().replace("\\", "/").replace(":", "\\:")

        def _build_final_cmd(with_ass: bool) -> list[str]:
            cmd = [ffmpeg, "-y", "-i", str(silent_video), "-i", job.voice.audio_path]
            if use_bg and bg_music is not None:
                cmd.extend(["-stream_loop", "-1", "-i", str(bg_music)])
                vol = max(0.02, min(0.35, ctx.config.video.bg_music_volume))
                audio_filter = (
                    f"[1:a]volume=1.0[narr];[2:a]volume={vol:.2f}[bg];"
                    f"[narr][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]"
                )
                cmd.extend(["-filter_complex", audio_filter, "-map", "0:v:0", "-map", "[aout]"])
            else:
                cmd.extend(["-map", "0:v:0", "-map", "1:a:0"])
            if with_ass:
                cmd.extend(["-vf", f"ass='{ass_escaped}'"])
            cmd.extend(
                [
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
                    str(final_video),
                ]
            )
            return cmd

        try:
            subprocess.run(
                _build_final_cmd(with_ass=True),
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=180,
            )
        except subprocess.CalledProcessError:
            burned = False
            subprocess.run(
                _build_final_cmd(with_ass=False),
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=180,
            )

        # Clean intermediate silent video
        if silent_video.exists():
            silent_video.unlink(missing_ok=True)

        # 5. Export crisp cover thumbnail from scene 1 frame (or frame at ~0.5s)
        thumb_path = out_dir / "thumbnail.png"
        shutil.copyfile(job.visuals[0].image_path, thumb_path)

        # 6. Probe rendered video metadata
        meta = _probe_video(final_video)
        artifact = RenderArtifact(
            video_path=str(final_video),
            thumbnail_path=str(thumb_path),
            captions_srt_path=str(srt_path),
            captions_ass_path=str(ass_path),
            duration_seconds=meta["duration"],
            width=meta["width"],
            height=meta["height"],
            fps=fps,
            has_audio=meta["has_audio"],
            file_size_bytes=final_video.stat().st_size,
            burned_captions=burned,
        )
        job.render = artifact
        size_mb = artifact.file_size_bytes / (1024 * 1024)
        return (
            f"Rendered {artifact.width}x{artifact.height} Short ({artifact.duration_seconds:.1f}s, {size_mb:.2f} MB, burned_captions={burned}).",
            {
                "duration_seconds": round(artifact.duration_seconds, 2),
                "size_mb": round(size_mb, 2),
                "resolution": f"{artifact.width}x{artifact.height}",
                "burned_captions": burned,
                "has_audio": artifact.has_audio,
            },
        )


def _chunk_words(words: list[WordTiming], chunk_size: int = 3) -> list[list[WordTiming]]:
    return [words[i : i + chunk_size] for i in range(0, len(words), chunk_size)]


def _fmt_srt_time(seconds: float) -> str:
    ms = int(round(max(0.0, seconds) * 1000))
    hrs, rem = divmod(ms, 3_600_000)
    mins, rem = divmod(rem, 60_000)
    secs, millis = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{millis:03d}"


def _fmt_ass_time(seconds: float) -> str:
    cs = int(round(max(0.0, seconds) * 100))
    hrs, rem = divmod(cs, 360_000)
    mins, rem = divmod(rem, 6_000)
    secs, centis = divmod(rem, 100)
    return f"{hrs}:{mins:02d}:{secs:02d}.{centis:02d}"


def _write_srt(words: list[WordTiming], path: Path) -> None:
    lines: list[str] = []
    for idx, chunk in enumerate(_chunk_words(words, chunk_size=4), start=1):
        start = _fmt_srt_time(chunk[0].start)
        end = _fmt_srt_time(chunk[-1].end)
        text = " ".join(w.word for w in chunk)
        lines.append(f"{idx}\n{start} --> {end}\n{text}\n")
    path.write_text("\n".join(lines), encoding="utf-8")


def _hex_to_ass_color(hex_color: str) -> str:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        r, g, b = h[0:2], h[2:4], h[4:6]
        return f"&H00{b.upper()}{g.upper()}{r.upper()}"
    except Exception:
        return "&H0015CCFA"


def _write_ass(
    words: list[WordTiming],
    path: Path,
    width: int,
    height: int,
    highlight_hex: str = "#FACC15",
) -> None:
    hl = _hex_to_ass_color(highlight_hex)
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {width}\n"
        f"PlayResY: {height}\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: ShortCap,Liberation Sans,72,&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,"
        "1,0,0,0,100,100,1,0,1,6,2,2,80,80,380,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    events: list[str] = []
    for chunk in _chunk_words(words, chunk_size=3):
        for active_idx, active_w in enumerate(chunk):
            start = _fmt_ass_time(active_w.start)
            end = _fmt_ass_time(max(active_w.end, active_w.start + 0.08))
            parts: list[str] = []
            for j, w in enumerate(chunk):
                clean = w.word.replace("{", "").replace("}", "").upper()
                if j == active_idx:
                    parts.append(f"{{\\c{hl}\\fscx108\\fscy108}}{clean}{{\\c&H00FFFFFF&\\fscx100\\fscy100}}")
                else:
                    parts.append(clean)
            line_text = " ".join(parts)
            events.append(f"Dialogue: 0,{start},{end},ShortCap,,0,0,0,,{line_text}")

    path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")


def _probe_video(video_path: Path) -> dict[str, Any]:
    ffprobe = shutil.which("ffprobe")
    result = {"duration": 0.0, "width": 0, "height": 0, "has_audio": False}
    if not ffprobe:
        return result
    try:
        out = subprocess.check_output(
            [
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format=duration:stream=codec_type,width,height",
                "-of",
                "json",
                str(video_path),
            ],
            text=True,
            timeout=15,
        )
        data = json.loads(out)
        result["duration"] = float(data.get("format", {}).get("duration", 0.0))
        for stream in data.get("streams", []):
            if stream.get("codec_type") == "video":
                result["width"] = int(stream.get("width", 0))
                result["height"] = int(stream.get("height", 0))
            elif stream.get("codec_type") == "audio":
                result["has_audio"] = True
    except Exception:
        pass
    return result


def _build_animated_preview_gif(job: ShortJob, out_dir: Path, max_width: int = 480) -> Path | None:
    """Create a crisp animated vertical GIF from scene frames for instant mobile preview."""
    if not job.visuals:
        return None
    try:
        from PIL import Image, ImageDraw, ImageFont  # type: ignore

        font_path = Path(__file__).resolve().parent.parent / "assets" / "fonts" / "DejaVuSans-Bold.ttf"
        badge_font = ImageFont.truetype(str(font_path), 14) if font_path.exists() else ImageFont.load_default()

        frames = []
        durations_ms = []
        total = len(job.visuals)
        for idx, vis in enumerate(job.visuals, start=1):
            img_path = Path(vis.image_path)
            if not img_path.exists():
                continue
            with Image.open(img_path) as im:
                rgb = im.convert("RGB")
                ratio = max_width / max(rgb.width, 1)
                new_h = max(1, int(round(rgb.height * ratio)))
                resized = rgb.resize((max_width, new_h), Image.Resampling.LANCZOS)
                draw = ImageDraw.Draw(resized)
                # Bottom-right pill so it never overlaps the top progress bar or channel header
                badge = f"SCENE {idx}/{total}"
                bx1, by1 = max_width - 118, new_h - 42
                bx2, by2 = max_width - 14, new_h - 14
                draw.rounded_rectangle([bx1, by1, bx2, by2], radius=8, fill=(5, 7, 15))
                draw.text((bx1 + 12, by1 + 6), badge, font=badge_font, fill=(34, 211, 238))
                frames.append(resized.convert("P", palette=Image.Palette.ADAPTIVE, colors=256))
                dur_ms = int(max(1200, min(4200, round(float(vis.duration_seconds) * 550))))
                durations_ms.append(dur_ms)

        if not frames:
            return None
        gif_path = out_dir / "preview.gif"
        frames[0].save(
            gif_path,
            save_all=True,
            append_images=frames[1:],
            duration=durations_ms,
            loop=0,
            optimize=True,
        )
        return gif_path
    except Exception:
        return None

