from __future__ import annotations

import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any

from ..models import ShortJob, TopicIdea
from ..secrets_catalog import EARTH_SECRETS_CATALOG, find_secret_by_title
from .base import AgentContext, BaseAgent


class TrendScoutAgent(BaseAgent):
    name = "TrendScoutAgent"
    role = "Trend & Idea Researcher"
    stage = "ideation"

    def run(self, job: ShortJob, ctx: AgentContext) -> tuple[str, dict[str, Any]]:
        used_topics = {t.lower().strip() for t in ctx.store.get_used_topics()}

        if job.requested_topic:
            requested = job.requested_topic.strip()
            catalog_match = find_secret_by_title(requested)
            meta: dict[str, Any] = {}
            keywords = _extract_keywords(requested)
            hook_idea = f"Zoom into these coordinates on Google Earth — you will not believe what appears."
            pillar = ctx.config.content_pillars[0] if ctx.config.content_pillars else ctx.config.niche
            source = "user_prompt"
            viral_score = 84.0
            if catalog_match:
                meta = {
                    "place_name": catalog_match.place_name,
                    "coordinates_label": catalog_match.coordinates_label,
                    "lat": catalog_match.lat,
                    "lon": catalog_match.lon,
                    "zoom": catalog_match.zoom,
                    "region": catalog_match.region,
                }
                keywords = list(catalog_match.keywords)
                hook_idea = catalog_match.hook
                pillar = catalog_match.pillar
                source = "earth_secrets_catalog"
                viral_score = 92.0

            idea = TopicIdea(
                title=requested,
                angle=f"Satellite breakdown tailored for {ctx.config.target_audience}",
                pillar=pillar,
                hook_idea=hook_idea,
                viral_score=viral_score,
                source=source,
                keywords=keywords,
                metadata=meta,
            )
            job.topic = idea
            ctx.store.record_topic(idea.title, idea.pillar, idea.source, job.job_id)
            return f"Locked requested topic: '{idea.title}'.", {"source": idea.source, "viral_score": idea.viral_score}

        ideas = self.brainstorm_ideas(ctx, count=5, used_topics=used_topics)
        best = max(ideas, key=lambda i: i.viral_score)
        job.topic = best
        ctx.store.record_topic(best.title, best.pillar, best.source, job.job_id)
        return (
            f"Selected top idea '{best.title}' (viral score {best.viral_score:.0f}/100, source={best.source}).",
            {"candidates": len(ideas), "source": best.source, "viral_score": best.viral_score},
        )

    def brainstorm_ideas(
        self, ctx: AgentContext, count: int = 5, used_topics: set[str] | None = None
    ) -> list[TopicIdea]:
        used = used_topics if used_topics is not None else {t.lower().strip() for t in ctx.store.get_used_topics()}
        trend_hints = self._fetch_google_trends()

        if ctx.llm.is_live():
            system_prompt = (
                "You are the Trend Scout for a viral Google Earth mystery YouTube Shorts channel. "
                "Return valid JSON only with key 'ideas' containing an array of objects with keys: "
                "title, angle, pillar, hook_idea, viral_score (0-100 number), keywords (array of 3-5 short strings), "
                "and metadata (object with optional place_name, coordinates_label, lat, lon, zoom, region)."
            )
            user_prompt = (
                f"Channel: {ctx.config.channel_name} ({ctx.config.channel_handle})\n"
                f"Niche: {ctx.config.niche}\n"
                f"Audience: {ctx.config.target_audience}\n"
                f"Content pillars: {', '.join(ctx.config.content_pillars)}\n"
                f"Current trend signals (use only if relevant): {', '.join(trend_hints[:10]) or 'none'}\n"
                f"Already used topics (do NOT repeat): {', '.join(list(used)[:20]) or 'none'}\n"
                f"Generate {count} real, verifiable, bizarre places visible on Google Earth with accurate coordinates."
            )
            data, provider = ctx.llm.generate_json(system_prompt, user_prompt, temperature=0.95)
            if data and isinstance(data.get("ideas"), list):
                parsed = []
                for item in data["ideas"]:
                    title = str(item.get("title", "")).strip()
                    if not title or title.lower() in used:
                        continue
                    parsed.append(
                        TopicIdea(
                            title=title,
                            angle=str(item.get("angle", "Real satellite anomaly explained")).strip(),
                            pillar=str(item.get("pillar", ctx.config.niche)).strip(),
                            hook_idea=str(item.get("hook_idea", f"Zoom into this spot on Google Earth: {title}.")).strip(),
                            viral_score=float(re.search(r"(\d+(?:\.\d+)?)", str(item.get("viral_score", 82))).group(1)) if re.search(r"(\d+(?:\.\d+)?)", str(item.get("viral_score", 82))) else 82.0,
                            source=provider,
                            keywords=[str(k).strip() for k in item.get("keywords", [])][:5] or _extract_keywords(title),
                            metadata=item.get("metadata", {}) if isinstance(item.get("metadata"), dict) else {},
                        )
                    )
                if parsed:
                    return parsed

        return self._fallback_ideas(ctx, used, count, trend_hints)

    def _fetch_google_trends(self) -> list[str]:
        """Best-effort Google Trends daily RSS reader (non-fatal offline)."""
        url = "https://trends.google.com/trending/rss?geo=US"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "shorts-crew/0.1"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                xml_bytes = resp.read()
            root = ET.fromstring(xml_bytes)
            titles = []
            for item in root.findall(".//item/title"):
                if item.text:
                    titles.append(item.text.strip())
            return titles[:15]
        except (urllib.error.URLError, TimeoutError, ET.ParseError, OSError):
            return []

    def _fallback_ideas(
        self, ctx: AgentContext, used: set[str], count: int, trend_hints: list[str]
    ) -> list[TopicIdea]:
        import random

        # Prioritize unused curated Earth secrets with real GPS coordinates (shuffled for variety)
        fresh_secrets = [s for s in EARTH_SECRETS_CATALOG if s.title.lower().strip() not in used]
        if not fresh_secrets:
            fresh_secrets = list(EARTH_SECRETS_CATALOG)
        random.shuffle(fresh_secrets)
        ideas: list[TopicIdea] = []
        for s in fresh_secrets[:count]:
            ideas.append(
                TopicIdea(
                    title=s.title,
                    angle=f"Zoom into {s.place_name} ({s.region}) on Google Earth",
                    pillar=s.pillar,
                    hook_idea=s.hook,
                    viral_score=_heuristic_viral_score(s.title, trend_hints) + 6.0,
                    source="earth_secrets_catalog",
                    keywords=list(s.keywords),
                    metadata={
                        "place_name": s.place_name,
                        "coordinates_label": s.coordinates_label,
                        "lat": s.lat,
                        "lon": s.lon,
                        "zoom": s.zoom,
                        "region": s.region,
                    },
                )
            )
        if len(ideas) >= count:
            return ideas[:count]

        # Fill remaining slots from channel seed topics if needed
        pillars = ctx.config.content_pillars or [ctx.config.niche]
        extra = [t for t in ctx.config.seed_topics if t.lower().strip() not in used and all(i.title != t for i in ideas)]
        for idx, title in enumerate(extra[: count - len(ideas)]):
            ideas.append(
                TopicIdea(
                    title=title,
                    angle=f"Satellite mystery breakdown for {ctx.config.target_audience}",
                    pillar=pillars[idx % len(pillars)],
                    hook_idea=f"Zoom into these coordinates — {title[:55].rstrip('.')}.",
                    viral_score=_heuristic_viral_score(title, trend_hints),
                    source="template",
                    keywords=_extract_keywords(title),
                )
            )
        return ideas


def _extract_keywords(text: str) -> list[str]:
    stop = {"the", "and", "for", "your", "with", "that", "this", "from", "into", "when", "how", "why", "one", "you", "are"}
    words = re.findall(r"[a-zA-Z0-9]+", text.lower())
    seen: list[str] = []
    for w in words:
        if len(w) > 2 and w not in stop and w not in seen:
            seen.append(w)
        if len(seen) >= 5:
            break
    return seen or ["google earth", "mystery", "shorts"]


def _heuristic_viral_score(title: str, trends: list[str]) -> float:
    score = 74.0
    lower = title.lower()
    if any(ch.isdigit() for ch in title):
        score += 5.0
    for trigger in ("eye", "hell", "hidden", "secret", "mystery", "mysterious", "loneliest", "bleeding", "giant", "abyss", "red", "space", "face"):
        if trigger in lower:
            score += 3.0
    if len(title) <= 62:
        score += 4.0
    for trend in trends[:10]:
        if any(w in lower for w in trend.lower().split() if len(w) > 3):
            score += 4.0
            break
    return min(round(score, 1), 98.0)
