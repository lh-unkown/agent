from __future__ import annotations

import re
from typing import Any

from ..models import SceneBeat, ShortJob, ShortScript
from ..secrets_catalog import find_secret_by_title
from .base import AgentContext, BaseAgent


def _parse_duration_hint(val: Any, default: float = 6.5) -> float:
    if isinstance(val, (int, float)):
        return max(1.5, min(20.0, float(val)))
    m = re.search(r"(\d+(?:\.\d+)?)", str(val or ""))
    if m:
        try:
            return max(1.5, min(20.0, float(m.group(1))))
        except ValueError:
            pass
    return default


class ScriptwriterAgent(BaseAgent):
    name = "ScriptwriterAgent"
    role = "Hook & Script Writer"
    stage = "scripting"

    def run(self, job: ShortJob, ctx: AgentContext) -> tuple[str, dict[str, Any]]:
        if not job.topic:
            raise ValueError("ScriptwriterAgent requires job.topic from TrendScoutAgent.")

        script = self._draft_script(job, ctx)
        job.script = script
        return (
            f"Wrote {len(script.scenes)}-scene script ({script.word_count} words, ~{script.estimated_seconds:.1f}s, provider={script.provider}).",
            {
                "scenes": len(script.scenes),
                "word_count": script.word_count,
                "estimated_seconds": script.estimated_seconds,
                "provider": script.provider,
            },
        )

    def _draft_script(self, job: ShortJob, ctx: AgentContext) -> ShortScript:
        topic = job.topic
        assert topic is not None

        if ctx.llm.is_live():
            system_prompt = (
                "You are a viral YouTube Shorts scriptwriter for a Google Earth mystery channel (ZoomedSecrets). "
                "Focus on curiosity, wonder, and factual accuracy. Return ONLY JSON with keys:\n"
                "- hook: punchy 1-sentence opening (max 16 words, no filler intro)\n"
                "- scenes: array of 4 to 5 objects with keys {label, narration, on_screen_text, visual_query, duration_hint}\n"
                "- loop_cta: 1-sentence CTA that invites viewers to subscribe & comment coordinates\n"
                "Total narration: 80-130 words."
            )
            user_prompt = (
                f"Channel: {ctx.config.channel_name} ({ctx.config.channel_handle})\n"
                f"Tone: {ctx.config.tone}\n"
                f"Topic: {topic.title}\n"
                f"Metadata: {topic.metadata}\n"
                f"Hook seed: {topic.hook_idea}\n"
                f"CTA vibe: {ctx.config.cta_style}\n"
                f"Target duration: {ctx.config.ideal_duration} seconds."
            )
            data, provider = ctx.llm.generate_json(system_prompt, user_prompt, temperature=0.75)
            if data and isinstance(data.get("scenes"), list) and len(data["scenes"]) >= 3:
                scenes: list[SceneBeat] = []
                for idx, s in enumerate(data["scenes"], start=1):
                    narr = str(s.get("narration", "")).strip()
                    if not narr:
                        continue
                    scenes.append(
                        SceneBeat(
                            index=idx,
                            label=str(s.get("label", f"SCAN {idx}")).strip().upper()[:22],
                            narration=narr,
                            on_screen_text=str(s.get("on_screen_text", narr[:52])).strip(),
                            visual_query=str(s.get("visual_query", " ".join(topic.keywords[:3]))).strip(),
                            duration_hint=_parse_duration_hint(s.get("duration_hint", 6.5)),
                        )
                    )
                if len(scenes) >= 3:
                    hook = str(data.get("hook", scenes[0].narration)).strip()
                    loop_cta = str(data.get("loop_cta", ctx.config.cta_style)).strip()
                    full_narration = " ".join([s.narration for s in scenes])
                    if loop_cta.lower() not in full_narration.lower():
                        scenes.append(
                            SceneBeat(
                                index=len(scenes) + 1,
                                label="NEXT SECRET",
                                narration=loop_cta,
                                on_screen_text=f"SUBSCRIBE {ctx.config.channel_handle.upper()}",
                                visual_query="planet earth from space night lights",
                                duration_hint=4.5,
                            )
                        )
                        full_narration = " ".join([s.narration for s in scenes])
                    words = len(full_narration.split())
                    est = round(words / 2.6, 1)
                    return ShortScript(
                        topic=topic.title,
                        hook=hook,
                        scenes=scenes,
                        loop_cta=loop_cta,
                        full_narration=full_narration,
                        estimated_seconds=est,
                        word_count=words,
                        provider=provider,
                    )

        return self._template_script(job, ctx)

    def _template_script(self, job: ShortJob, ctx: AgentContext) -> ShortScript:
        topic = job.topic
        assert topic is not None
        secret = find_secret_by_title(topic.title)

        if secret:
            scenes = [
                SceneBeat(
                    index=1,
                    label="SATELLITE HOOK",
                    narration=secret.hook,
                    on_screen_text=secret.on_screen_hook,
                    visual_query=secret.visual_query,
                    duration_hint=6.0,
                ),
                SceneBeat(
                    index=2,
                    label="COORDINATES",
                    narration=f"Target locked in {secret.region}. {secret.mystery_line}",
                    on_screen_text=f"{secret.place_name}\n{secret.coordinates_label}",
                    visual_query=secret.visual_query,
                    duration_hint=7.0,
                ),
                SceneBeat(
                    index=3,
                    label="THE MYSTERY",
                    narration=secret.detail_line,
                    on_screen_text="VISIBLE FROM SPACE",
                    visual_query=secret.visual_query,
                    duration_hint=6.5,
                ),
                SceneBeat(
                    index=4,
                    label="THE TRUTH",
                    narration=secret.explanation_line,
                    on_screen_text="HERE IS WHAT IT REALLY IS",
                    visual_query=secret.visual_query,
                    duration_hint=7.5,
                ),
                SceneBeat(
                    index=5,
                    label="ZOOM AGAIN",
                    narration=ctx.config.cta_style,
                    on_screen_text=f"FOLLOW {ctx.config.channel_handle.upper()}",
                    visual_query="earth from orbit space dark",
                    duration_hint=4.5,
                ),
            ]
            hook = secret.hook
            provider = "earth_secrets_catalog"
        else:
            kw_query = " ".join((topic.keywords or ["earth", "satellite"])[:3])
            hook = topic.hook_idea or f"Zoom into this spot on Google Earth and you will question what is really down there."
            scenes = [
                SceneBeat(
                    index=1,
                    label="SATELLITE HOOK",
                    narration=hook,
                    on_screen_text=_shorten(topic.title, 40),
                    visual_query=f"{kw_query} satellite",
                    duration_hint=5.5,
                ),
                SceneBeat(
                    index=2,
                    label="THE ANOMALY",
                    narration=(
                        f"From street level, almost nobody notices it — but switch to satellite view "
                        f"and the pattern stands out immediately against the landscape."
                    ),
                    on_screen_text="ONLY VISIBLE FROM ABOVE",
                    visual_query=f"{kw_query} aerial view",
                    duration_hint=6.5,
                ),
                SceneBeat(
                    index=3,
                    label="THE MYSTERY",
                    narration=(
                        f"Explorers and online sleuths have debated {topic.title.lower()} for years, "
                        f"pointing out how strangely unnatural the shape looks from orbit."
                    ),
                    on_screen_text="STRANGE SHAPE FROM ORBIT",
                    visual_query=f"{kw_query} map view",
                    duration_hint=7.0,
                ),
                SceneBeat(
                    index=4,
                    label="THE CLUE",
                    narration=(
                        f"Every hidden place on Earth leaves clues in terrain, shadow, and history — "
                        f"and this coordinate is one of the wildest examples yet."
                    ),
                    on_screen_text="CHECK THE COORDINATES",
                    visual_query=f"{kw_query} landscape",
                    duration_hint=6.5,
                ),
                SceneBeat(
                    index=5,
                    label="ZOOM AGAIN",
                    narration=ctx.config.cta_style,
                    on_screen_text=f"FOLLOW {ctx.config.channel_handle.upper()}",
                    visual_query="planet earth from space",
                    duration_hint=4.5,
                ),
            ]
            provider = "template"

        full_narration = " ".join(s.narration for s in scenes)
        words = len(full_narration.split())
        est = round(words / 2.6, 1)
        return ShortScript(
            topic=topic.title,
            hook=hook,
            scenes=scenes,
            loop_cta=ctx.config.cta_style,
            full_narration=full_narration,
            estimated_seconds=est,
            word_count=words,
            provider=provider,
        )


def _shorten(text: str, limit: int) -> str:
    text = text.strip()
    if len(text) <= limit:
        return text
    return text[: limit - 3].rstrip() + "..."
