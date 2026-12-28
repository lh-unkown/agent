from __future__ import annotations

from pathlib import Path
from typing import Any

from ..models import QACheck, QAReport, ShortJob
from .base import AgentContext, BaseAgent


class QualityReviewAgent(BaseAgent):
    name = "QualityReviewAgent"
    role = "QA & Policy Gatekeeper"
    stage = "qa_review"

    def run(self, job: ShortJob, ctx: AgentContext) -> tuple[str, dict[str, Any]]:
        checks: list[QACheck] = []
        recommendations: list[str] = []

        # 1. Duration fit (20 pts)
        dur = job.render.duration_seconds if job.render else 0.0
        min_d, max_d = ctx.config.min_duration, ctx.config.max_duration
        if min_d <= dur <= max_d:
            checks.append(QACheck("duration_fit", True, 20, 20, f"Duration {dur:.1f}s is in ideal Shorts range ({min_d}-{max_d}s)."))
        elif 10.0 <= dur <= 60.0:
            checks.append(QACheck("duration_fit", True, 14, 20, f"Duration {dur:.1f}s is valid for Shorts (<=60s), tune closer to {ctx.config.ideal_duration}s."))
            recommendations.append(f"Aim closer to {ctx.config.ideal_duration}s for stronger retention.")
        else:
            checks.append(QACheck("duration_fit", False, 0, 20, f"Duration {dur:.1f}s is outside Shorts bounds (10-60s)."))
            recommendations.append("Adjust script length to stay between 20 and 58 seconds.")

        # 2. Vertical 9:16 video spec (20 pts)
        if job.render and job.render.width > 0 and job.render.height > job.render.width:
            ratio = job.render.height / job.render.width
            ok_ratio = abs(ratio - (16 / 9)) < 0.05
            checks.append(
                QACheck(
                    "vertical_format",
                    ok_ratio,
                    20 if ok_ratio else 12,
                    20,
                    f"Resolution {job.render.width}x{job.render.height} (aspect {ratio:.2f}).",
                )
            )
        else:
            checks.append(QACheck("vertical_format", False, 0, 20, "Rendered video is missing or not vertical 9:16."))

        # 3. Audio presence (15 pts)
        if job.render and job.render.has_audio and job.voice and Path(job.voice.audio_path).exists():
            is_fallback = job.voice.provider == "fallback-tone"
            score = 10 if is_fallback else 15
            note = (
                "Valid audio stream present (placeholder tone; install edge-tts or set OpenAI key for neural voice)."
                if is_fallback
                else f"Narration audio verified via {job.voice.provider}."
            )
            checks.append(QACheck("audio_stream", True, score, 15, note))
            if is_fallback:
                recommendations.append("Upgrade narration by installing `edge-tts` (`pip install edge-tts`).")
        else:
            checks.append(QACheck("audio_stream", False, 0, 15, "Audio track is missing from rendered video."))

        # 4. Captions readiness (15 pts)
        if job.render and Path(job.render.captions_srt_path).exists():
            if job.render.burned_captions:
                checks.append(QACheck("captions", True, 15, 15, "Word-highlighted ASS captions burned into video + SRT exported."))
            else:
                checks.append(QACheck("captions", True, 9, 15, "SRT captions exported (burn-in skipped)."))
                recommendations.append("Verify FFmpeg libass support for burned-in captions.")
        else:
            checks.append(QACheck("captions", False, 0, 15, "Captions file missing."))

        # 5. Hook strength (15 pts)
        hook = job.script.hook.strip() if job.script else ""
        weak_openers = ("hey guys", "welcome back", "hello everyone", "today i want to")
        if hook and not hook.lower().startswith(weak_openers) and len(hook.split()) <= 20:
            checks.append(QACheck("hook_punch", True, 15, 15, f"Direct hook ({len(hook.split())} words) skips filler intro."))
        elif hook:
            checks.append(QACheck("hook_punch", True, 9, 15, "Hook exists but could be tighter/punchier for the first 3 seconds."))
            recommendations.append("Open immediately with curiosity or a bold number (<=14 words).")
        else:
            checks.append(QACheck("hook_punch", False, 0, 15, "Missing opening hook."))

        # 6. SEO & Metadata completeness (15 pts)
        if job.seo and job.seo.primary_title and "#shorts" in " ".join(job.seo.hashtags).lower() and len(job.seo.tags) >= 5:
            checks.append(QACheck("seo_metadata", True, 15, 15, f"Title '{job.seo.primary_title}' + {len(job.seo.tags)} tags + #shorts ready."))
        else:
            checks.append(QACheck("seo_metadata", False, 5, 15, "SEO title/tags/hashtags incomplete."))
            recommendations.append("Ensure title <= 60 chars, >= 5 tags, and #shorts hashtag.")

        total = sum(c.score for c in checks)
        critical_ok = all(c.passed for c in checks if c.name in ("vertical_format", "audio_stream"))
        passed = critical_ok and total >= ctx.config.publishing.min_qa_score
        summary = (
            f"QA {'PASSED' if passed else 'NEEDS REVIEW'} — Score {total}/100 "
            f"(threshold {ctx.config.publishing.min_qa_score})."
        )
        job.qa = QAReport(
            total_score=total,
            passed=passed,
            checks=checks,
            summary=summary,
            recommendations=recommendations,
        )
        return summary, {"score": total, "passed": passed, "recommendations": len(recommendations)}
