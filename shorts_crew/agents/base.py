from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from ..config import ChannelConfig, RuntimeEnv
from ..llm import LLMClient
from ..models import AgentEvent, ShortJob
from ..store import StateStore


@dataclass
class AgentContext:
    config: ChannelConfig
    env: RuntimeEnv
    llm: LLMClient
    store: StateStore
    dry_run: bool = True
    privacy_status: str = "private"
    scheduled_publish_at: str | None = None
    event_callback: Any | None = None


class BaseAgent(ABC):
    """Base contract for every specialized agent in the Shorts Crew group."""

    name: str = "BaseAgent"
    role: str = "Agent"
    stage: str = "unknown"

    def execute(self, job: ShortJob, ctx: AgentContext) -> ShortJob:
        started = time.perf_counter()
        self._emit(job, ctx, "started", 0, f"{self.name} started {self.stage}.")
        try:
            summary, details = self.run(job, ctx)
            duration_ms = int((time.perf_counter() - started) * 1000)
            self._emit(job, ctx, "completed", duration_ms, summary, details)
        except Exception as exc:
            duration_ms = int((time.perf_counter() - started) * 1000)
            self._emit(
                job,
                ctx,
                "failed",
                duration_ms,
                f"{self.name} failed: {exc}",
                {"error_type": type(exc).__name__},
            )
            raise
        return job

    def _emit(
        self,
        job: ShortJob,
        ctx: AgentContext,
        status: str,
        duration_ms: int,
        summary: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        event = AgentEvent(
            agent_name=self.name,
            stage=self.stage,
            status=status,
            duration_ms=duration_ms,
            summary=summary,
            details=details or {},
        )
        job.events.append(event)
        ctx.store.record_event(
            job_id=job.job_id,
            agent_name=event.agent_name,
            stage=event.stage,
            status=event.status,
            duration_ms=event.duration_ms,
            summary=event.summary,
            details=event.details,
            timestamp=event.timestamp,
        )
        if ctx.event_callback:
            ctx.event_callback(event)

    @abstractmethod
    def run(self, job: ShortJob, ctx: AgentContext) -> tuple[str, dict[str, Any]]:
        """Execute agent logic, mutating `job`, and return (summary, details)."""
