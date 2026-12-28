from __future__ import annotations

import asyncio
import json
import math
import shutil
import struct
import subprocess
import urllib.error
import urllib.request
import wave
from pathlib import Path
from typing import Any

from ..models import ShortJob, VoiceAsset, WordTiming
from .base import AgentContext, BaseAgent


class VoiceoverAgent(BaseAgent):
    name = "VoiceoverAgent"
    role = "Narration & Timing Producer"
    stage = "voiceover"

    def run(self, job: ShortJob, ctx: AgentContext) -> tuple[str, dict[str, Any]]:
        if not job.script:
            raise ValueError("VoiceoverAgent requires job.script.")

        out_dir = Path(job.output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        text = job.script.full_narration.strip()
        pref = (ctx.env.voice_provider or "auto").lower()

        asset: VoiceAsset | None = None
        if pref in ("auto", "edge-tts"):
            asset = self._try_edge_tts(text, out_dir, ctx.env.edge_tts_voice)
        if asset is None and pref in ("auto", "openai") and ctx.env.openai_api_key:
            asset = self._try_openai_tts(text, out_dir, ctx.env.openai_api_key, ctx.env.openai_base_url, ctx.env.openai_tts_voice)
        if asset is None and pref in ("auto", "espeak-ng"):
            asset = self._try_espeak_ng(text, out_dir)
        if asset is None:
            asset = self._generate_fallback_wav(text, out_dir, job.script.estimated_seconds)

        job.voice = asset
        return (
            f"Generated narration audio ({asset.duration_seconds:.1f}s via {asset.provider}, {len(asset.word_timings)} timed words).",
            {
                "provider": asset.provider,
                "voice_name": asset.voice_name,
                "duration_seconds": round(asset.duration_seconds, 2),
                "word_count": len(asset.word_timings),
            },
        )

    def _try_edge_tts(self, text: str, out_dir: Path, voice_name: str) -> VoiceAsset | None:
        try:
            import edge_tts  # type: ignore
        except ImportError:
            return None

        audio_path = out_dir / "voiceover.mp3"
        word_timings: list[WordTiming] = []

        async def _synth() -> None:
            communicate = edge_tts.Communicate(text, voice_name)
            with audio_path.open("wb") as fh:
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        fh.write(chunk["data"])
                    elif chunk["type"] == "WordBoundary":
                        start = float(chunk["offset"]) / 10_000_000.0
                        dur = float(chunk["duration"]) / 10_000_000.0
                        word = str(chunk["text"]).strip()
                        if word:
                            word_timings.append(WordTiming(word=word, start=start, end=start + max(dur, 0.08)))

        try:
            asyncio.run(_synth())
            if not audio_path.exists() or audio_path.stat().st_size < 1000:
                return None
            duration = _probe_audio_duration(audio_path)
            if not word_timings:
                word_timings = estimate_word_timings(text, duration)
            return VoiceAsset(
                audio_path=str(audio_path),
                duration_seconds=duration,
                provider="edge-tts",
                voice_name=voice_name,
                word_timings=word_timings,
            )
        except Exception:
            return None

    def _try_openai_tts(
        self, text: str, out_dir: Path, api_key: str, base_url: str, voice_name: str
    ) -> VoiceAsset | None:
        audio_path = out_dir / "voiceover.mp3"
        url = f"{base_url}/audio/speech"
        payload = {"model": "gpt-4o-mini-tts", "voice": voice_name, "input": text}
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=45) as resp:
                audio_path.write_bytes(resp.read())
            if audio_path.stat().st_size < 1000:
                return None
            duration = _probe_audio_duration(audio_path)
            return VoiceAsset(
                audio_path=str(audio_path),
                duration_seconds=duration,
                provider="openai-tts",
                voice_name=voice_name,
                word_timings=estimate_word_timings(text, duration),
            )
        except (urllib.error.URLError, TimeoutError, OSError):
            return None

    def _try_espeak_ng(self, text: str, out_dir: Path) -> VoiceAsset | None:
        exe = shutil.which("espeak-ng") or shutil.which("espeak")
        if not exe:
            return None
        audio_path = out_dir / "voiceover.wav"
        try:
            subprocess.run(
                [exe, "-s", "168", "-p", "48", "-w", str(audio_path), text],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=30,
            )
            if not audio_path.exists() or audio_path.stat().st_size < 1000:
                return None
            duration = _probe_audio_duration(audio_path)
            return VoiceAsset(
                audio_path=str(audio_path),
                duration_seconds=duration,
                provider="espeak-ng",
                voice_name="en-default",
                word_timings=estimate_word_timings(text, duration),
            )
        except (subprocess.SubprocessError, OSError):
            return None

    def _generate_fallback_wav(self, text: str, out_dir: Path, estimated_seconds: float) -> VoiceAsset:
        audio_path = out_dir / "voiceover.wav"
        duration = max(18.0, min(55.0, float(estimated_seconds or 28.0)))
        sample_rate = 22050
        n_frames = int(duration * sample_rate)
        with wave.open(str(audio_path), "w") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            # Soft subtle tone pulse so stream has valid non-empty audio in offline CI fallback
            frames = bytearray()
            for i in range(n_frames):
                t = i / sample_rate
                env = 0.015 * (0.5 + 0.5 * math.sin(2 * math.pi * 2.0 * t))
                sample = int(32767 * env * math.sin(2 * math.pi * 220.0 * t))
                frames.extend(struct.pack("<h", sample))
            wf.writeframes(bytes(frames))
        return VoiceAsset(
            audio_path=str(audio_path),
            duration_seconds=duration,
            provider="fallback-tone",
            voice_name="silent-placeholder",
            word_timings=estimate_word_timings(text, duration),
        )


def _probe_audio_duration(audio_path: Path) -> float:
    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        try:
            out = subprocess.check_output(
                [
                    ffprobe,
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "default=noprint_wrappers=1:nokey=1",
                    str(audio_path),
                ],
                text=True,
                timeout=10,
            ).strip()
            return max(1.0, float(out))
        except Exception:
            pass
    if audio_path.suffix.lower() == ".wav":
        with wave.open(str(audio_path), "r") as wf:
            return max(1.0, wf.getnframes() / float(wf.getframerate()))
    return 25.0


def estimate_word_timings(text: str, total_duration: float) -> list[WordTiming]:
    words = text.split()
    if not words:
        return []
    # Weight duration slightly by word length and punctuation pauses
    weights: list[float] = []
    for w in words:
        weight = max(1.0, len(w) * 0.65)
        if w.endswith((".", "!", "?")):
            weight += 2.2
        elif w.endswith((",", ";", ":", "—")):
            weight += 1.1
        weights.append(weight)
    total_w = sum(weights)
    t = 0.0
    timings: list[WordTiming] = []
    usable = max(1.0, total_duration - 0.15)
    for w, wt in zip(words, weights):
        dur = usable * (wt / total_w)
        timings.append(WordTiming(word=w, start=round(t, 3), end=round(t + dur, 3)))
        t += dur
    return timings
