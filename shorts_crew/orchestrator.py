from __future__ import annotations

import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .agents import (
    AGENT_ROSTER,
    AgentContext,
    GrowthSEOAgent,
    PublisherAgent,
    QualityReviewAgent,
    ScriptwriterAgent,
    TrendScoutAgent,
    VideoEditorAgent,
    VisualProducerAgent,
    VoiceoverAgent,
)
from .agents.meeting_room import IdeaMeetingCoordinator
from .config import ChannelConfig, RuntimeEnv, load_channel_config, load_runtime_env
from .llm import LLMClient
from .models import AgentEvent, ShortJob, TopicIdea, utc_now_iso
from .office import GLOBAL_OFFICE_HUB, OfficeStateHub
from .store import StateStore


class AgentGroupDirector:
    """Orchestrates the 8 specialized YouTube Shorts AI agents + daily 07:30 AM pitch meetings."""

    def __init__(
        self,
        config: ChannelConfig | None = None,
        env: RuntimeEnv | None = None,
        office: OfficeStateHub | None = None,
    ):
        self.config = config or load_channel_config()
        self.env = env or load_runtime_env()
        self.llm = LLMClient(self.env)
        self.store = StateStore(self.config.db_path)
        self.office = office or GLOBAL_OFFICE_HUB

        # Ordered production crew
        self.trend_scout = TrendScoutAgent()
        self.scriptwriter = ScriptwriterAgent()
        self.growth_seo = GrowthSEOAgent()
        self.voiceover = VoiceoverAgent()
        self.visual_producer = VisualProducerAgent()
        self.video_editor = VideoEditorAgent()
        self.quality_reviewer = QualityReviewAgent()
        self.publisher = PublisherAgent()
        self.meeting_room = IdeaMeetingCoordinator(self.trend_scout)

        self.pipeline = [
            self.trend_scout,
            self.scriptwriter,
            self.growth_seo,
            self.voiceover,
            self.visual_producer,
            self.video_editor,
            self.quality_reviewer,
            self.publisher,
        ]
        # Sync pending Boss Desk counter on startup
        self.office.set_pending_batches(self.store.count_pending_pitch_batches())

    def roster(self) -> list[dict[str, str]]:
        return list(AGENT_ROSTER)

    def brainstorm(self, count: int = 5) -> list[TopicIdea]:
        ctx = AgentContext(config=self.config, env=self.env, llm=self.llm, store=self.store)
        return self.trend_scout.brainstorm_ideas(ctx, count=count)

    def hold_morning_meeting(self, count: int | None = None, step_delay: float = 0.0) -> dict[str, Any]:
        """Run the daily 07:30 AM roundtable where agents pitch, debate, and submit cases for Boss approval."""
        ctx = AgentContext(config=self.config, env=self.env, llm=self.llm, store=self.store)
        return self.meeting_room.run_roundtable(ctx, self.office, count=count, step_delay=step_delay)

    def produce_selected_pitches(
        self,
        batch_id: str,
        pitch_ids: list[str],
        dry_run: bool = True,
        privacy_status: str | None = None,
        event_callback: Callable[[AgentEvent], None] | None = None,
    ) -> list[ShortJob]:
        """After the Boss selects suitable case(s), launch the production crew for each selected pitch."""
        batch = self.store.get_pitch_batch(batch_id)
        if not batch:
            raise ValueError(f"Pitch batch not found: {batch_id}")

        chosen_set = {pid.strip() for pid in pitch_ids if pid.strip()}
        selected_pitches = [p for p in batch["pitches"] if p["pitch_id"] in chosen_set]
        if not selected_pitches:
            raise ValueError("No matching pitch_ids found in batch.")

        # Mark batch in production immediately
        self.store.save_pitch_batch(
            batch_id=batch["batch_id"],
            scheduled_for=batch["scheduled_for"],
            status="in_production",
            pitches=batch["pitches"],
            discussion=batch["discussion"],
            selected_ids=[p["pitch_id"] for p in selected_pitches],
            job_ids=list(batch.get("job_ids", [])),
            created_at=batch["created_at"],
        )
        self.office.set_pending_batches(self.store.count_pending_pitch_batches())

        produced_jobs: list[ShortJob] = []
        job_ids: list[str] = list(batch.get("job_ids", []))
        for pitch in selected_pitches:
            idea = TopicIdea(
                title=str(pitch["title"]),
                angle=str(pitch.get("angle", "")),
                pillar=str(pitch.get("pillar", self.config.niche)),
                hook_idea=str(pitch.get("hook_idea", "")),
                viral_score=float(pitch.get("viral_score", 85.0)),
                source=str(pitch.get("source", "morning_pitch")),
                keywords=list(pitch.get("keywords", [])),
                metadata=dict(pitch.get("metadata", {})),
            )
            job = self.create_short(
                topic=idea.title,
                topic_idea=idea,
                dry_run=dry_run,
                privacy_status=privacy_status,
                event_callback=event_callback,
            )
            produced_jobs.append(job)
            job_ids.append(job.job_id)

        self.store.save_pitch_batch(
            batch_id=batch["batch_id"],
            scheduled_for=batch["scheduled_for"],
            status="completed",
            pitches=batch["pitches"],
            discussion=batch["discussion"],
            selected_ids=[p["pitch_id"] for p in selected_pitches],
            job_ids=job_ids,
            created_at=batch["created_at"],
        )
        self.office.set_pending_batches(self.store.count_pending_pitch_batches())
        return produced_jobs

    def create_short(
        self,
        topic: str | None = None,
        topic_idea: TopicIdea | None = None,
        dry_run: bool = True,
        privacy_status: str | None = None,
        scheduled_publish_at: str | None = None,
        event_callback: Callable[[AgentEvent], None] | None = None,
    ) -> ShortJob:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        job_id = f"short_{stamp}_{uuid.uuid4().hex[:6]}"
        out_dir = Path(self.config.output_dir) / job_id
        out_dir.mkdir(parents=True, exist_ok=True)

        privacy = (privacy_status or self.env.youtube_default_privacy or self.config.publishing.default_privacy).lower()
        now = utc_now_iso()
        job = ShortJob(
            job_id=job_id,
            status="running",
            created_at=now,
            updated_at=now,
            output_dir=str(out_dir),
            channel_name=self.config.channel_name,
            niche=self.config.niche,
            requested_topic=(topic_idea.title if topic_idea else (topic.strip() if topic else None)),
        )
        if topic_idea is not None:
            job.topic = topic_idea
            self.store.record_topic(topic_idea.title, topic_idea.pillar, topic_idea.source, job.job_id)
        self.store.save_job(job)

        last_agent: list[str | None] = [None]

        def _wrapped_callback(event: AgentEvent) -> None:
            if event.status == "started":
                self.office.update_agent_work(event.agent_name, "working", event.summary, prev_agent_id=last_agent[0])
            elif event.status == "completed":
                self.office.update_agent_work(event.agent_name, "done", event.summary)
                last_agent[0] = event.agent_name
            elif event.status == "failed":
                self.office.update_agent_work(event.agent_name, "error", event.summary)
            if event_callback:
                event_callback(event)

        ctx = AgentContext(
            config=self.config,
            env=self.env,
            llm=self.llm,
            store=self.store,
            dry_run=dry_run,
            privacy_status=privacy,
            scheduled_publish_at=scheduled_publish_at,
            event_callback=_wrapped_callback,
        )

        self.office.begin_production(job.job_id, job.requested_topic or "Auto-selected Earth Mystery")
        try:
            for agent in self.pipeline:
                # If user already picked a topic from the morning meeting, lock it with full metadata
                if agent is self.trend_scout and topic_idea is not None:
                    self.office.update_agent_work(
                        "TrendScoutAgent",
                        "done",
                        f"Handing Boss-selected case: {topic_idea.title[:40]}",
                    )
                    last_agent[0] = "TrendScoutAgent"
                    continue
                agent.execute(job, ctx)
                self.store.save_job(job)

            if job.publish and job.publish.status.startswith("uploaded_"):
                job.status = "published"
            elif job.publish and job.publish.status == "scheduled":
                job.status = "published"
            elif job.qa and not job.qa.passed:
                job.status = "needs_review"
            else:
                job.status = "awaiting_approval"
            self.store.save_job(job)
            self.office.finish_production(job.job_id, job.qa.total_score if job.qa else None, ok=True)
        except Exception as exc:
            job.status = "failed"
            job.error = str(exc)
            self.store.save_job(job)
            self.office.finish_production(job.job_id, None, ok=False)
            raise

        return job

    def sync_analytics(self, max_videos: int = 10) -> list[dict[str, Any]]:
        ctx = AgentContext(config=self.config, env=self.env, llm=self.llm, store=self.store)
        return self.publisher.fetch_channel_analytics(ctx, max_videos=max_videos)

    def health_summary(self) -> dict[str, Any]:
        return {
            "channel_name": self.config.channel_name,
            "channel_handle": self.config.channel_handle,
            "niche": self.config.niche,
            "llm_provider": self.llm.active_provider,
            "voice_provider_pref": self.env.voice_provider,
            "ffmpeg_installed": shutil.which("ffmpeg") is not None,
            "espeak_installed": shutil.which("espeak-ng") is not None or shutil.which("espeak") is not None,
            "pexels_configured": bool(self.env.pexels_api_key),
            "youtube_oauth_ready": Path(self.env.youtube_client_secrets).exists() or Path(self.env.youtube_token_path).exists(),
            "timezone": self.config.schedule.timezone,
            "morning_pitch_time": self.config.schedule.morning_pitch_time,
            "auto_morning_meeting": self.config.schedule.auto_morning_meeting,
            "stats": self.store.get_summary_stats(),
        }
