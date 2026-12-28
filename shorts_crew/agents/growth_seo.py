from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ..models import SEOPackage, ShortJob
from .base import AgentContext, BaseAgent


class GrowthSEOAgent(BaseAgent):
    name = "GrowthSEOAgent"
    role = "SEO & Growth Strategist"
    stage = "growth_seo"

    def run(self, job: ShortJob, ctx: AgentContext) -> tuple[str, dict[str, Any]]:
        if not job.topic or not job.script:
            raise ValueError("GrowthSEOAgent requires job.topic and job.script.")

        seo = self._build_seo(job, ctx)
        job.seo = seo
        return (
            f"Prepared SEO package: '{seo.primary_title}' ({len(seo.tags)} tags, {len(seo.hashtags)} hashtags, best slot {seo.best_posting_window_local}).",
            {
                "primary_title": seo.primary_title,
                "best_posting_window_local": seo.best_posting_window_local,
                "provider": seo.provider,
            },
        )

    def _build_seo(self, job: ShortJob, ctx: AgentContext) -> SEOPackage:
        topic = job.topic
        script = job.script
        assert topic is not None and script is not None

        publish_utc_iso, local_label = compute_next_posting_window(
            tz_name=ctx.config.schedule.timezone,
            preferred_hours=ctx.config.schedule.preferred_hours_local,
        )

        if ctx.llm.is_live():
            system_prompt = (
                "You are a YouTube Shorts Growth & SEO Strategist. Return ONLY valid JSON with keys:\n"
                "- primary_title: <= 58 chars, curiosity-driven, no misleading clickbait\n"
                "- alternate_titles: array of 2 A/B title variants (<= 58 chars each)\n"
                "- hook_variants: array of 2 alternative 0-3s spoken hooks\n"
                "- description: 2-4 crisp SEO sentences + short hashtag line\n"
                "- tags: array of 8-12 relevant YouTube tags (lowercase, no #)\n"
                "- hashtags: array of 4-6 hashtags starting with # (must include #shorts)\n"
                "- pinned_comment: short engagement question to boost comments"
            )
            user_prompt = (
                f"Channel: {ctx.config.channel_name} ({ctx.config.channel_handle})\n"
                f"Niche: {ctx.config.niche}\n"
                f"Topic: {topic.title}\n"
                f"Hook: {script.hook}\n"
                f"Script: {script.full_narration[:600]}"
            )
            data, provider = ctx.llm.generate_json(system_prompt, user_prompt, temperature=0.7)
            if data and data.get("primary_title"):
                hashtags = [
                    h if str(h).startswith("#") else f"#{h}"
                    for h in data.get("hashtags", ["#shorts"])
                ]
                if not any(h.lower() == "#shorts" for h in hashtags):
                    hashtags.insert(0, "#shorts")
                tags = list(dict.fromkeys([str(t).strip().lstrip("#").lower() for t in data.get("tags", []) if str(t).strip()]))
                return SEOPackage(
                    primary_title=_fit_title(str(data["primary_title"])),
                    alternate_titles=[_fit_title(str(t)) for t in data.get("alternate_titles", [])][:2],
                    hook_variants=[str(h).strip() for h in data.get("hook_variants", [])][:2],
                    description=str(data.get("description", "")).strip(),
                    tags=tags[:15],
                    hashtags=hashtags[:6],
                    pinned_comment=str(data.get("pinned_comment", "Which tip surprised you most?")).strip(),
                    recommended_publish_at=publish_utc_iso,
                    best_posting_window_local=local_label,
                    provider=provider,
                )

        # Deterministic template SEO
        clean_title = _fit_title(topic.title)
        primary_title = clean_title if "#shorts" in clean_title.lower() else _fit_title(f"{clean_title} #Shorts")
        coords_val = topic.metadata.get("coordinates_label", "") if isinstance(topic.metadata, dict) else ""
        alternate_titles = [
            _fit_title(f"What Is This? {topic.title}"),
            _fit_title(f"Found on Google Earth: {topic.title}"),
        ]
        hook_variants = [
            script.hook,
            (
                f"Type {coords_val} into Google Earth and wait until you see what appears."
                if coords_val
                else f"Zoom into this hidden spot on Google Earth — most people miss it."
            ),
        ]
        merged_tags = list(
            dict.fromkeys(
                [t.lower() for t in ctx.config.publishing.default_tags]
                + [k.lower() for k in topic.keywords]
                + ["youtube shorts", "hidden earth"]
            )
        )[:14]
        tag_slugs = [re.sub(r"[^a-z0-9]", "", k.lower()) for k in topic.keywords[:3]]
        hashtags = list(dict.fromkeys(["#shorts", "#googleearth", "#zoomedsecrets"] + [f"#{s}" for s in tag_slugs if s]))[:6]
        coords = topic.metadata.get("coordinates_label", "") if isinstance(topic.metadata, dict) else ""
        region = topic.metadata.get("region", "") if isinstance(topic.metadata, dict) else ""
        coords_line = f"Coordinates: {coords}" + (f" ({region})" if region else "") + "\n\n" if coords else ""
        description = (
            f"{topic.title}\n\n"
            f"{coords_line}"
            f"{script.hook}\n\n"
            f"{ctx.config.cta_style}\n\n"
            f"{' '.join(hashtags)}"
        )
        pinned = (
            f"Search these exact coordinates on Google Earth: {coords} — what do you think caused it?"
            if coords
            else f"Which hidden coordinate on Earth should {ctx.config.channel_name} zoom into next? Drop it below."
        )

        return SEOPackage(
            primary_title=primary_title,
            alternate_titles=alternate_titles,
            hook_variants=hook_variants,
            description=description,
            tags=merged_tags,
            hashtags=hashtags,
            pinned_comment=pinned,
            recommended_publish_at=publish_utc_iso,
            best_posting_window_local=local_label,
            provider="template",
        )


def _fit_title(text: str, max_len: int = 70) -> str:
    cleaned = " ".join(text.strip().split())
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 3].rstrip() + "..."


def compute_next_posting_window(tz_name: str, preferred_hours: list[int]) -> tuple[str, str]:
    """Compute the next recommended posting slot in UTC ISO format and local display text."""
    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        tz = timezone.utc
        tz_name = "UTC"

    now_local = datetime.now(tz)
    hours = sorted({h for h in preferred_hours if 0 <= h <= 23}) or [18]

    for day_offset in range(0, 3):
        candidate_date = (now_local + timedelta(days=day_offset)).date()
        for hour in hours:
            candidate = datetime(
                candidate_date.year,
                candidate_date.month,
                candidate_date.day,
                hour,
                0,
                0,
                tzinfo=tz,
            )
            if candidate > now_local + timedelta(minutes=20):
                utc_iso = candidate.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                local_label = candidate.strftime(f"%Y-%m-%d %H:%M {tz_name}")
                return utc_iso, local_label

    fallback = (now_local + timedelta(hours=3)).replace(minute=0, second=0, microsecond=0)
    return (
        fallback.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        fallback.strftime(f"%Y-%m-%d %H:%M {tz_name}"),
    )
