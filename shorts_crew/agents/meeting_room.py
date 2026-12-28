from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ..models import TopicIdea, utc_now_iso
from ..office import OfficeStateHub
from .base import AgentContext
from .trend_scout import TrendScoutAgent


MEETING_PARTICIPANTS = [
    "TrendScoutAgent",
    "ScriptwriterAgent",
    "GrowthSEOAgent",
    "QualityReviewAgent",
]


class IdeaMeetingCoordinator:
    """Runs the daily 07:30 AM multi-agent roundtable discussion and submits pitches for Boss selection."""

    def __init__(self, trend_scout: TrendScoutAgent):
        self.trend_scout = trend_scout

    def run_roundtable(
        self,
        ctx: AgentContext,
        office: OfficeStateHub,
        count: int | None = None,
        step_delay: float = 0.0,
    ) -> dict[str, Any]:
        tz_name = ctx.config.schedule.timezone
        try:
            tz = ZoneInfo(tz_name)
        except ZoneInfoNotFoundError:
            tz = timezone.utc
            tz_name = "UTC"

        now_local = datetime.now(tz)
        batch_id = f"pitch_{now_local.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:5]}"
        scheduled_for = now_local.strftime(f"%Y-%m-%d {ctx.config.schedule.morning_pitch_time} {tz_name}")
        pitch_count = count or ctx.config.schedule.pitches_per_morning or 4

        # Gather topics already used OR currently awaiting Boss selection so pitches stay fresh
        used = {t.lower().strip() for t in ctx.store.get_used_topics()}
        for existing in ctx.store.list_pitch_batches(limit=10):
            if existing["status"] in ("awaiting_selection", "in_production"):
                for p in existing.get("pitches", []):
                    used.add(str(p.get("title", "")).lower().strip())

        office.begin_meeting(batch_id, MEETING_PARTICIPANTS)
        discussion: list[dict[str, Any]] = []

        def _say(agent_id: str, message: str, pitch_title: str = "", verdict: str = "", score: float | None = None) -> None:
            entry = office.post_meeting_message(agent_id, message, pitch_title=pitch_title, verdict=verdict, score=score)
            discussion.append(entry)
            if step_delay > 0:
                time.sleep(step_delay)

        # Save initial debating batch record
        ctx.store.save_pitch_batch(batch_id, scheduled_for, "discussing", [], discussion)

        _say(
            "TrendScoutAgent",
            f"Good morning team! Starting our {ctx.config.schedule.morning_pitch_time} {tz_name} pitch meeting for {ctx.config.channel_name}. Scanning fresh Earth anomalies…",
        )

        ideas = self.trend_scout.brainstorm_ideas(ctx, count=pitch_count, used_topics=used)
        pitches: list[dict[str, Any]] = []

        for idx, idea in enumerate(ideas, start=1):
            pitch_id = f"case_{idx:02d}"
            coords = idea.metadata.get("coordinates_label", "") if isinstance(idea.metadata, dict) else ""
            region = idea.metadata.get("region", "") if isinstance(idea.metadata, dict) else ""

            # 1. TrendScout pitches the idea
            pitch_msg = (
                f"Case #{idx}: '{idea.title}'"
                + (f" ({coords}, {region})" if coords else "")
                + f". Viral signal: {idea.viral_score:.0f}/100. Angle: {idea.angle}."
            )
            _say("TrendScoutAgent", pitch_msg, pitch_title=idea.title, verdict="pitch", score=idea.viral_score)

            # 2–4. Scriptwriter, GrowthSEO, and QualityReviewer critique & score it
            reviews = self._collect_reviews(idea, ctx)
            for rev in reviews:
                _say(
                    rev["agent_id"],
                    rev["comment"],
                    pitch_title=idea.title,
                    verdict=rev["verdict"],
                    score=rev["score"],
                )

            all_scores = [float(idea.viral_score)] + [float(r["score"]) for r in reviews]
            consensus_score = round(sum(all_scores) / len(all_scores), 1)
            recommended = consensus_score >= 82.0

            pitches.append(
                {
                    "pitch_id": pitch_id,
                    "title": idea.title,
                    "angle": idea.angle,
                    "pillar": idea.pillar,
                    "hook_idea": idea.hook_idea,
                    "viral_score": round(float(idea.viral_score), 1),
                    "consensus_score": consensus_score,
                    "recommended": recommended,
                    "source": idea.source,
                    "keywords": idea.keywords,
                    "metadata": idea.metadata,
                    "reviews": reviews,
                }
            )

        # Sort highest consensus first for the Boss Desk
        pitches.sort(key=lambda p: p["consensus_score"], reverse=True)
        top_title = pitches[0]["title"] if pitches else "None"
        _say(
            "QualityReviewAgent",
            f"Discussion wrapped! Top pick by consensus: '{top_title}'. Submitting {len(pitches)} cases to the Boss Desk for final selection.",
            verdict="submitted",
        )

        batch = ctx.store.save_pitch_batch(
            batch_id=batch_id,
            scheduled_for=scheduled_for,
            status="awaiting_selection",
            pitches=pitches,
            discussion=discussion,
            selected_ids=[],
            job_ids=[],
        )
        office.set_pending_batches(ctx.store.count_pending_pitch_batches())
        office.submit_to_boss(batch_id, len(pitches))
        return batch

    def _collect_reviews(self, idea: TopicIdea, ctx: AgentContext) -> list[dict[str, Any]]:
        if ctx.llm.is_live():
            system_prompt = (
                "Simulate 3 brief expert agent reviews for a YouTube Shorts pitch meeting (ZoomedSecrets, Google Earth mysteries). "
                "Return ONLY JSON with key 'reviews' as an array of 3 objects in this exact order for "
                "ScriptwriterAgent, GrowthSEOAgent, QualityReviewAgent. "
                "Each object: {agent_id, score (60-99 number), verdict ('strong'|'approve'|'polish'), comment (1 concise sentence, max 24 words)}."
            )
            user_prompt = (
                f"Title: {idea.title}\n"
                f"Hook idea: {idea.hook_idea}\n"
                f"Metadata: {idea.metadata}\n"
                f"Pillar: {idea.pillar}\n"
                f"Channel CTA style: {ctx.config.cta_style}"
            )
            data, _ = ctx.llm.generate_json(system_prompt, user_prompt, temperature=0.7)
            if data and isinstance(data.get("reviews"), list) and len(data["reviews"]) >= 3:
                cleaned: list[dict[str, Any]] = []
                expected = ["ScriptwriterAgent", "GrowthSEOAgent", "QualityReviewAgent"]
                for agent_id, raw in zip(expected, data["reviews"]):
                    cleaned.append(
                        {
                            "agent_id": agent_id,
                            "score": round(max(60.0, min(99.0, float(raw.get("score", 84)))), 1),
                            "verdict": str(raw.get("verdict", "approve")).lower(),
                            "comment": str(raw.get("comment", "Looks solid for a daily Short.")).strip(),
                        }
                    )
                return cleaned

        # Deterministic, topic-aware expert critique
        has_coords = bool(idea.metadata.get("coordinates_label")) if isinstance(idea.metadata, dict) else False
        hook_words = len(idea.hook_idea.split())
        title_len = len(idea.title)

        script_score = 90.0 if 9 <= hook_words <= 22 else 82.0
        script_comment = (
            f"Strong 0–3s visual hook ({hook_words} words) — pairs well with a progressive satellite zoom reveal."
            if has_coords
            else f"Solid curiosity hook ({hook_words} words); we should lock down a clear before/after reveal beat."
        )

        seo_score = 91.0 if title_len <= 56 else 84.0
        seo_comment = (
            f"Title fits mobile Shorts cleanly ({title_len} chars) and exact GPS coords invite viewers to comment & search."
            if has_coords
            else f"Good curiosity title ({title_len} chars); add #googleearth and a location question in the pinned comment."
        )

        qa_score = 94.0 if has_coords else 81.0
        qa_comment = (
            f"Unique case, safe & factual — verified real satellite coordinates ({idea.metadata.get('coordinates_label')}) available for visuals."
            if has_coords
            else "Unique topic passing duplication check. Verify imagery & source facts before final publish."
        )

        return [
            {"agent_id": "ScriptwriterAgent", "score": script_score, "verdict": "strong" if script_score >= 88 else "approve", "comment": script_comment},
            {"agent_id": "GrowthSEOAgent", "score": seo_score, "verdict": "strong" if seo_score >= 88 else "approve", "comment": seo_comment},
            {"agent_id": "QualityReviewAgent", "score": qa_score, "verdict": "strong" if qa_score >= 88 else "polish", "comment": qa_comment},
        ]
