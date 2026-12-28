from __future__ import annotations

import json
import queue
import threading
from dataclasses import asdict, dataclass, field
from typing import Any

from .models import utc_now_iso


# Top-down floorplan coordinate map (percentage x, y in 0..100):
#   Office Area:  x 2..58,  y 4..57   (2 rows x 4 ergonomic workstations; desk seats aligned inside chair circles)
#   Meeting Room: x 60..98, y 4..57   (Glass-walled conference room, 8 seats around oval table)
#   TV Lobby:     x 2..42,  y 61..96  (Lounge sofa, coffee table, bottom-wall TV)
#   Boss Cabin:   x 44..60, y 61..96  (Executive command desk)
#   Tea Area:     x 62..98, y 61..96  (Pantry counter, espresso/tea bar, round cafe table)
AGENT_DESK_LAYOUT: list[dict[str, Any]] = [
    {
        "id": "TrendScoutAgent", "short": "Scout", "mono": "TS", "role": "Trend & Idea Researcher",
        "zone": "strategy", "color": "#22D3EE",
        "desk": {"x": 10, "y": 23}, "seat": {"x": 70.5, "y": 23}, "tea": {"x": 68, "y": 75}, "lobby": {"x": 15, "y": 73},
    },
    {
        "id": "ScriptwriterAgent", "short": "Script", "mono": "SW", "role": "Hook & Script Writer",
        "zone": "strategy", "color": "#A78BFA",
        "desk": {"x": 23, "y": 23}, "seat": {"x": 79, "y": 20.5}, "tea": {"x": 76, "y": 73}, "lobby": {"x": 23, "y": 73},
    },
    {
        "id": "GrowthSEOAgent", "short": "SEO", "mono": "SE", "role": "SEO & Growth Strategist",
        "zone": "strategy", "color": "#34D399",
        "desk": {"x": 36, "y": 23}, "seat": {"x": 87.5, "y": 23}, "tea": {"x": 85, "y": 73}, "lobby": {"x": 31, "y": 73},
    },
    {
        "id": "VoiceoverAgent", "short": "Voice", "mono": "VO", "role": "Narration & Timing",
        "zone": "studio", "color": "#F472B6",
        "desk": {"x": 49, "y": 23}, "seat": {"x": 90.2, "y": 32.5}, "tea": {"x": 92, "y": 76}, "lobby": {"x": 10, "y": 80},
    },
    {
        "id": "VisualProducerAgent", "short": "Visuals", "mono": "VP", "role": "Satellite & B-Roll Lab",
        "zone": "studio", "color": "#38BDF8",
        "desk": {"x": 10, "y": 48}, "seat": {"x": 87.5, "y": 42}, "tea": {"x": 68, "y": 86}, "lobby": {"x": 19, "y": 81},
    },
    {
        "id": "VideoEditorAgent", "short": "Editor", "mono": "VE", "role": "FFmpeg & Captions Suite",
        "zone": "studio", "color": "#FB923C",
        "desk": {"x": 23, "y": 48}, "seat": {"x": 79, "y": 44.5}, "tea": {"x": 76, "y": 88}, "lobby": {"x": 28, "y": 81},
    },
    {
        "id": "QualityReviewAgent", "short": "QA", "mono": "QA", "role": "QA & Policy Gatekeeper",
        "zone": "launch", "color": "#FACC15",
        "desk": {"x": 36, "y": 48}, "seat": {"x": 70.5, "y": 42}, "tea": {"x": 85, "y": 88}, "lobby": {"x": 36, "y": 78},
    },
    {
        "id": "PublisherAgent", "short": "Publish", "mono": "PB", "role": "YouTube Upload & Stats",
        "zone": "launch", "color": "#F43F5E",
        "desk": {"x": 49, "y": 48}, "seat": {"x": 67.8, "y": 32.5}, "tea": {"x": 92, "y": 86}, "lobby": {"x": 36, "y": 87},
    },
]

BOSS_VISITOR_SPOT = {"x": 52.0, "y": 75.5}


@dataclass
class AgentLiveState:
    id: str
    short: str
    mono: str
    role: str
    zone: str
    color: str
    status: str = "idle"
    location: str = "desk"
    x: float = 0.0
    y: float = 0.0
    desk_x: float = 0.0
    desk_y: float = 0.0
    seat_x: float = 0.0
    seat_y: float = 0.0
    tea_x: float = 0.0
    tea_y: float = 0.0
    lobby_x: float = 0.0
    lobby_y: float = 0.0
    bubble: str = ""
    current_task: str = "Standing by"
    updated_at: str = field(default_factory=utc_now_iso)


class OfficeStateHub:
    """Thread-safe real-time virtual office state & SSE event broadcaster."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._agents: dict[str, AgentLiveState] = {}
        for item in AGENT_DESK_LAYOUT:
            self._agents[item["id"]] = AgentLiveState(
                id=item["id"],
                short=item["short"],
                mono=item["mono"],
                role=item["role"],
                zone=item["zone"],
                color=item["color"],
                x=float(item["desk"]["x"]),
                y=float(item["desk"]["y"]),
                desk_x=float(item["desk"]["x"]),
                desk_y=float(item["desk"]["y"]),
                seat_x=float(item["seat"]["x"]),
                seat_y=float(item["seat"]["y"]),
                tea_x=float(item["tea"]["x"]),
                tea_y=float(item["tea"]["y"]),
                lobby_x=float(item["lobby"]["x"]),
                lobby_y=float(item["lobby"]["y"]),
            )
        self._mode: str = "idle"
        self._banner: str = "ZoomedSecrets HQ active — 8 workers across Office Area, Meeting Room, TV Lobby & Tea Area."
        self._active_batch_id: str | None = None
        self._active_job_id: str | None = None
        self._meeting_feed: list[dict[str, Any]] = []
        self._handoffs: list[dict[str, Any]] = []
        self._pending_batches_count: int = 0
        self._subscribers: list[queue.Queue[str]] = []

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "mode": self._mode,
                "banner": self._banner,
                "active_batch_id": self._active_batch_id,
                "active_job_id": self._active_job_id,
                "pending_batches_count": self._pending_batches_count,
                "agents": [asdict(a) for a in self._agents.values()],
                "meeting_feed": list(self._meeting_feed[-40:]),
                "handoffs": list(self._handoffs[-12:]),
                "timestamp": utc_now_iso(),
            }

    def subscribe(self) -> queue.Queue[str]:
        q: queue.Queue[str] = queue.Queue(maxsize=40)
        with self._lock:
            self._subscribers.append(q)
        return q

    def unsubscribe(self, q: queue.Queue[str]) -> None:
        with self._lock:
            if q in self._subscribers:
                self._subscribers.remove(q)

    def _broadcast_locked(self) -> None:
        payload = json.dumps(
            {
                "mode": self._mode,
                "banner": self._banner,
                "active_batch_id": self._active_batch_id,
                "active_job_id": self._active_job_id,
                "pending_batches_count": self._pending_batches_count,
                "agents": [asdict(a) for a in self._agents.values()],
                "meeting_feed": list(self._meeting_feed[-40:]),
                "handoffs": list(self._handoffs[-12:]),
                "timestamp": utc_now_iso(),
            },
            ensure_ascii=False,
        )
        dead: list[queue.Queue[str]] = []
        for q in self._subscribers:
            try:
                q.put_nowait(payload)
            except queue.Full:
                dead.append(q)
        for q in dead:
            self._subscribers.remove(q)

    def set_pending_batches(self, count: int) -> None:
        with self._lock:
            self._pending_batches_count = count
            self._broadcast_locked()

    def move_idle_scene(self, scene: str) -> None:
        """Move idle workers into a room ('desks', 'tea', 'lobby', 'meeting_preview', or 'living')."""
        with self._lock:
            if self._mode in ("meeting", "producing"):
                return
            agents_list = list(self._agents.values())
            if scene == "desks":
                self._mode = "idle"
                self._banner = "All 8 agent workers at their Office Area desks."
                for a in agents_list:
                    a.location = "desk"
                    a.x, a.y = a.desk_x, a.desk_y
                    a.status = "idle"
                    a.bubble = ""
                    a.current_task = "At workstation"
            elif scene == "tea":
                self._mode = "tea_break"
                self._banner = "Tea Area break! Agents grabbing fresh Ceylon tea & espresso."
                for idx, a in enumerate(agents_list):
                    a.location = "tea"
                    a.x, a.y = a.tea_x, a.tea_y
                    a.status = "break"
                    a.bubble = "☕ Fresh tea!" if idx == 1 else ""
                    a.current_task = "Enjoying tea break"
            elif scene == "lobby":
                self._mode = "lobby_hangout"
                self._banner = "TV Lobby hangout — agents reviewing ZoomedSecrets live feed on the big screen."
                for idx, a in enumerate(agents_list):
                    a.location = "lobby"
                    a.x, a.y = a.lobby_x, a.lobby_y
                    a.status = "watching_tv"
                    a.bubble = "Watching ON AIR" if idx == 1 else ""
                    a.current_task = "Watching TV Lobby"
            elif scene == "living":
                self._mode = "awaiting_boss" if self._pending_batches_count > 0 else "idle"
                self._banner = (
                    f"Office active — {self._pending_batches_count} pitch batch(es) waiting at Boss Cabin!"
                    if self._pending_batches_count > 0
                    else "ZoomedSecrets HQ active — live view across Office Area, Meeting Room, TV Lobby & Tea Area."
                )
                assignments = {
                    "TrendScoutAgent": ("boss_desk", BOSS_VISITOR_SPOT["x"], BOSS_VISITOR_SPOT["y"], "waiting_for_boss", "Cases ready, Boss!")
                    if self._pending_batches_count > 0
                    else ("desk", None, None, "idle", ""),
                    "ScriptwriterAgent": ("desk", None, None, "idle", "Drafting hooks…"),
                    "GrowthSEOAgent": ("lobby", None, None, "watching_tv", ""),
                    "VoiceoverAgent": ("tea", None, None, "break", "☕ Tea break"),
                    "VisualProducerAgent": ("desk", None, None, "idle", ""),
                    "VideoEditorAgent": ("desk", None, None, "idle", ""),
                    "QualityReviewAgent": ("tea", None, None, "break", ""),
                    "PublisherAgent": ("lobby", None, None, "watching_tv", ""),
                }
                for aid, a in self._agents.items():
                    loc, cx, cy, st, bub = assignments.get(aid, ("desk", None, None, "idle", ""))
                    a.location = loc
                    if loc == "desk":
                        a.x, a.y = a.desk_x, a.desk_y
                    elif loc == "tea":
                        a.x, a.y = a.tea_x, a.tea_y
                    elif loc == "lobby":
                        a.x, a.y = a.lobby_x, a.lobby_y
                    elif cx is not None and cy is not None:
                        a.x, a.y = cx, cy
                    a.status = st
                    a.bubble = bub
                    a.current_task = {
                        "desk": "At Office Area workstation",
                        "tea": "Relaxing in Tea Area",
                        "lobby": "Watching TV Lobby",
                        "boss_desk": "Waiting at Boss Cabin",
                    }.get(loc, "Active")
                    a.updated_at = utc_now_iso()
            elif scene == "meeting_preview":
                self._mode = "idle"
                self._banner = "Meeting Room view — all 8 agents gathered around the conference table."
                for idx, a in enumerate(agents_list):
                    a.location = "conference"
                    a.x, a.y = a.seat_x, a.seat_y
                    a.status = "discussing"
                    a.bubble = "07:30 brief" if idx == 1 else ""
                    a.current_task = "At Meeting Room table"
            for a in agents_list:
                a.updated_at = utc_now_iso()
            self._broadcast_locked()

    def begin_meeting(self, batch_id: str, participants: list[str]) -> None:
        with self._lock:
            self._mode = "meeting"
            self._active_batch_id = batch_id
            self._banner = "07:30 AM Roundtable in Meeting Room — agents are pitching & debating new Earth secrets!"
            self._meeting_feed = []
            for aid, a in self._agents.items():
                if aid in participants:
                    a.location = "conference"
                    a.x, a.y = a.seat_x, a.seat_y
                    a.status = "discussing"
                    a.current_task = "In Meeting Room"
                    a.bubble = ""
                elif aid in ("VoiceoverAgent", "VideoEditorAgent"):
                    a.location = "tea"
                    a.x, a.y = a.tea_x, a.tea_y
                    a.status = "break"
                    a.bubble = ""
                    a.current_task = "Waiting in Tea Area"
                else:
                    a.location = "lobby"
                    a.x, a.y = a.lobby_x, a.lobby_y
                    a.status = "watching_tv"
                    a.bubble = ""
                    a.current_task = "Waiting in TV Lobby"
                a.updated_at = utc_now_iso()
            self._broadcast_locked()

    def post_meeting_message(
        self,
        agent_id: str,
        message: str,
        pitch_title: str = "",
        verdict: str = "",
        score: float | None = None,
    ) -> dict[str, Any]:
        entry = {
            "agent_id": agent_id,
            "message": message,
            "pitch_title": pitch_title,
            "verdict": verdict,
            "score": score,
            "timestamp": utc_now_iso(),
        }
        with self._lock:
            self._meeting_feed.append(entry)
            # Keep only the active speaker's speech bubble visible so Meeting Room never clutters
            for a in self._agents.values():
                if a.location == "conference":
                    a.bubble = ""
            a = self._agents.get(agent_id)
            if a:
                a.status = "discussing"
                a.location = "conference"
                a.x, a.y = a.seat_x, a.seat_y
                a.bubble = (message[:46] + "…") if len(message) > 48 else message
                a.current_task = f"Debating: {pitch_title[:30]}" if pitch_title else "Speaking"
                a.updated_at = utc_now_iso()
            self._broadcast_locked()
        return entry

    def submit_to_boss(self, batch_id: str, pitch_count: int) -> None:
        with self._lock:
            self._mode = "awaiting_boss"
            self._active_batch_id = batch_id
            self._banner = f"{pitch_count} new cases delivered to Boss Cabin! Waiting for your selection."
            for aid, a in self._agents.items():
                if aid == "TrendScoutAgent":
                    a.location = "boss_desk"
                    a.x, a.y = BOSS_VISITOR_SPOT["x"], BOSS_VISITOR_SPOT["y"]
                    a.status = "waiting_for_boss"
                    a.bubble = f"{pitch_count} cases ready!"
                    a.current_task = "At Boss Cabin"
                elif aid in ("ScriptwriterAgent", "GrowthSEOAgent"):
                    a.location = "lobby"
                    a.x, a.y = a.lobby_x, a.lobby_y
                    a.status = "watching_tv"
                    a.bubble = ""
                    a.current_task = "TV Lobby"
                elif aid in ("QualityReviewAgent", "VoiceoverAgent"):
                    a.location = "tea"
                    a.x, a.y = a.tea_x, a.tea_y
                    a.status = "break"
                    a.bubble = "☕ Tea break" if aid == "VoiceoverAgent" else ""
                    a.current_task = "Tea Area"
                else:
                    a.location = "desk"
                    a.x, a.y = a.desk_x, a.desk_y
                    a.status = "waiting_for_boss"
                    a.bubble = ""
                    a.current_task = "Ready at desk"
                a.updated_at = utc_now_iso()
            self._broadcast_locked()

    def begin_production(self, job_id: str, topic_title: str) -> None:
        with self._lock:
            self._mode = "producing"
            self._active_job_id = job_id
            self._banner = f"All hands to Office Area! Producing: '{topic_title[:52]}'"
            for a in self._agents.values():
                a.location = "desk"
                a.x, a.y = a.desk_x, a.desk_y
                a.status = "idle"
                a.bubble = ""
                a.current_task = "At workstation"
                a.updated_at = utc_now_iso()
            self._broadcast_locked()

    def update_agent_work(
        self,
        agent_id: str,
        status: str,
        summary: str,
        prev_agent_id: str | None = None,
    ) -> None:
        with self._lock:
            for other in self._agents.values():
                if other.id != agent_id and other.status != "working":
                    other.bubble = ""
            a = self._agents.get(agent_id)
            if a:
                a.location = "desk"
                a.x, a.y = a.desk_x, a.desk_y
                a.status = status
                a.bubble = (summary[:46] + "…") if len(summary) > 48 else summary
                a.current_task = summary[:60]
                a.updated_at = utc_now_iso()
            if prev_agent_id and prev_agent_id != agent_id and status == "working":
                self._handoffs.append(
                    {
                        "from_agent": prev_agent_id,
                        "to_agent": agent_id,
                        "timestamp": utc_now_iso(),
                    }
                )
            self._broadcast_locked()

    def finish_production(self, job_id: str, qa_score: int | None, ok: bool = True) -> None:
        with self._lock:
            self._mode = "idle"
            self._banner = (
                f"Short {job_id} complete! QA {qa_score}/100 — ready in Launch Control."
                if ok
                else f"Production {job_id} hit an error — check job trace."
            )
            for a in self._agents.values():
                if a.status == "working":
                    a.status = "done" if ok else "error"
                a.updated_at = utc_now_iso()
            self._broadcast_locked()

    def post_chat_entry(
        self,
        agent_id: str,
        message: str,
        sender_role: str = "agent",
        pitch_title: str = "",
        verdict: str = "",
        score: float | None = None,
        task_id: str = "",
        msg_id: str | None = None,
    ) -> dict[str, Any]:
        import uuid
        from datetime import datetime, timezone

        entry = {
            "msg_id": msg_id or f"msg_{uuid.uuid4().hex[:10]}",
            "agent_id": agent_id,
            "sender_role": sender_role,
            "message": message,
            "pitch_title": pitch_title,
            "verdict": verdict,
            "score": score,
            "task_id": task_id,
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        }
        with self._lock:
            self._meeting_feed.append(entry)
            if len(self._meeting_feed) > 100:
                self._meeting_feed = self._meeting_feed[-100:]
            if sender_role == "agent":
                a = self._agents.get(agent_id)
                if a:
                    a.bubble = (message[:46] + "…") if len(message) > 48 else message
                    a.updated_at = utc_now_iso()
            self._broadcast_locked()
        return entry

    def assign_task_animation(self, agent_id: str, summary: str, status: str = "working") -> None:
        with self._lock:
            a = self._agents.get(agent_id)
            if a:
                a.location = "desk"
                a.x, a.y = a.desk_x, a.desk_y
                a.status = status
                a.bubble = (summary[:44] + "…") if len(summary) > 46 else summary
                a.current_task = summary[:60]
                a.updated_at = utc_now_iso()
            self._handoffs.append(
                {
                    "from_agent": "TrendScoutAgent" if agent_id != "TrendScoutAgent" else "QualityReviewAgent",
                    "to_agent": agent_id,
                    "timestamp": utc_now_iso(),
                }
            )
            self._broadcast_locked()

    def reset_idle(self, message: str | None = None) -> None:
        with self._lock:
            self._mode = "idle"
            if message:
                self._banner = message
            for a in self._agents.values():
                a.location = "desk"
                a.x, a.y = a.desk_x, a.desk_y
                a.status = "idle"
                a.bubble = ""
                a.current_task = "At workstation"
                a.updated_at = utc_now_iso()
            self._broadcast_locked()


GLOBAL_OFFICE_HUB = OfficeStateHub()
