from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from .models import ShortJob, utc_now_iso

try:
    import sqlite3  # type: ignore
    _HAS_SQLITE = True
except ImportError:
    sqlite3 = None  # type: ignore
    _HAS_SQLITE = False


class StateStore:
    """Persistence for jobs, topic history, agent traces, pitch batches, and analytics.

    Uses SQLite when available (standard Windows/macOS/Linux installs), and gracefully
    falls back to a thread-safe JSON-backed store on minimal container runtimes without
    `libsqlite3.so.0` (e.g. Cloud Run `--no-build` base images where Firestore holds durable state).
    """

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._json_mode = not _HAS_SQLITE
        self._lock = threading.Lock()
        if self._json_mode:
            self._json_path = self.db_path.with_suffix(".json")
            self._mem = self._load_json_mem()
        else:
            self._init_schema()

    def _load_json_mem(self) -> dict[str, Any]:
        if self._json_path.exists():
            try:
                return json.loads(self._json_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {
            "jobs": {},
            "topic_history": [],
            "agent_events": [],
            "analytics_snapshots": [],
            "pitch_batches": {},
            "office_messages": [],
            "manual_tasks": {},
        }

    def _flush_json(self) -> None:
        try:
            self._json_path.write_text(json.dumps(self._mem, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass

    def _connect(self) -> Any:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    job_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    topic_title TEXT,
                    primary_title TEXT,
                    qa_score INTEGER,
                    qa_passed INTEGER,
                    publish_status TEXT,
                    video_url TEXT,
                    output_dir TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS topic_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic_title TEXT NOT NULL,
                    pillar TEXT,
                    source TEXT,
                    job_id TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS agent_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    status TEXT NOT NULL,
                    duration_ms INTEGER NOT NULL,
                    summary TEXT NOT NULL,
                    details_json TEXT,
                    timestamp TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS analytics_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    video_id TEXT NOT NULL,
                    title TEXT,
                    views INTEGER DEFAULT 0,
                    likes INTEGER DEFAULT 0,
                    comments INTEGER DEFAULT 0,
                    fetched_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS pitch_batches (
                    batch_id TEXT PRIMARY KEY,
                    scheduled_for TEXT NOT NULL,
                    status TEXT NOT NULL,
                    pitches_json TEXT NOT NULL,
                    discussion_json TEXT NOT NULL,
                    selected_ids_json TEXT NOT NULL,
                    job_ids_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS office_messages (
                    msg_id TEXT PRIMARY KEY,
                    agent_id TEXT NOT NULL,
                    sender_role TEXT NOT NULL,
                    message TEXT NOT NULL,
                    pitch_title TEXT,
                    verdict TEXT,
                    score REAL,
                    task_id TEXT,
                    timestamp TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS manual_tasks (
                    task_id TEXT PRIMARY KEY,
                    assigned_agent TEXT NOT NULL,
                    instruction TEXT NOT NULL,
                    status TEXT NOT NULL,
                    result_summary TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )

    def save_job(self, job: ShortJob) -> None:
        job.updated_at = utc_now_iso()
        job_dict = job.to_dict()
        topic_title = job.topic.title if job.topic else job.requested_topic
        primary_title = job.seo.primary_title if job.seo else None
        qa_score = job.qa.total_score if job.qa else None
        qa_passed = (1 if job.qa.passed else 0) if job.qa else None
        publish_status = job.publish.status if job.publish else None
        video_url = job.publish.video_url if job.publish else None

        if self._json_mode:
            with self._lock:
                self._mem["jobs"][job.job_id] = {
                    "job_id": job.job_id,
                    "status": job.status,
                    "topic_title": topic_title,
                    "primary_title": primary_title,
                    "qa_score": qa_score,
                    "qa_passed": qa_passed,
                    "publish_status": publish_status,
                    "video_url": video_url,
                    "output_dir": job.output_dir,
                    "payload": job_dict,
                    "created_at": job.created_at,
                    "updated_at": job.updated_at,
                }
                self._flush_json()
            return

        payload = json.dumps(job_dict, ensure_ascii=False)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO jobs (
                    job_id, status, topic_title, primary_title, qa_score, qa_passed,
                    publish_status, video_url, output_dir, payload_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(job_id) DO UPDATE SET
                    status=excluded.status,
                    topic_title=excluded.topic_title,
                    primary_title=excluded.primary_title,
                    qa_score=excluded.qa_score,
                    qa_passed=excluded.qa_passed,
                    publish_status=excluded.publish_status,
                    video_url=excluded.video_url,
                    output_dir=excluded.output_dir,
                    payload_json=excluded.payload_json,
                    updated_at=excluded.updated_at
                """,
                (
                    job.job_id,
                    job.status,
                    topic_title,
                    primary_title,
                    qa_score,
                    qa_passed,
                    publish_status,
                    video_url,
                    job.output_dir,
                    payload,
                    job.created_at,
                    job.updated_at,
                ),
            )

    def record_topic(self, topic_title: str, pillar: str, source: str, job_id: str) -> None:
        if self._json_mode:
            with self._lock:
                self._mem["topic_history"].append(
                    {
                        "topic_title": topic_title,
                        "pillar": pillar,
                        "source": source,
                        "job_id": job_id,
                        "created_at": utc_now_iso(),
                    }
                )
                self._flush_json()
            return

        with self._connect() as conn:
            conn.execute(
                "INSERT INTO topic_history (topic_title, pillar, source, job_id, created_at) VALUES (?, ?, ?, ?, ?)",
                (topic_title, pillar, source, job_id, utc_now_iso()),
            )

    def get_used_topics(self, limit: int = 200) -> list[str]:
        if self._json_mode:
            with self._lock:
                return [t["topic_title"] for t in reversed(self._mem["topic_history"][-limit:])]

        with self._connect() as conn:
            rows = conn.execute(
                "SELECT topic_title FROM topic_history ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [r["topic_title"] for r in rows]

    def record_event(
        self,
        job_id: str,
        agent_name: str,
        stage: str,
        status: str,
        duration_ms: int,
        summary: str,
        details: dict[str, Any] | None = None,
        timestamp: str | None = None,
    ) -> None:
        ts = timestamp or utc_now_iso()
        if self._json_mode:
            with self._lock:
                self._mem["agent_events"].append(
                    {
                        "job_id": job_id,
                        "agent_name": agent_name,
                        "stage": stage,
                        "status": status,
                        "duration_ms": duration_ms,
                        "summary": summary,
                        "details": details or {},
                        "timestamp": ts,
                    }
                )
                if len(self._mem["agent_events"]) > 300:
                    self._mem["agent_events"] = self._mem["agent_events"][-300:]
            return

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO agent_events (job_id, agent_name, stage, status, duration_ms, summary, details_json, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job_id,
                    agent_name,
                    stage,
                    status,
                    duration_ms,
                    summary,
                    json.dumps(details or {}, ensure_ascii=False),
                    ts,
                ),
            )

    def list_jobs(self, limit: int = 50) -> list[dict[str, Any]]:
        if self._json_mode:
            with self._lock:
                items = sorted(
                    self._mem["jobs"].values(),
                    key=lambda r: r.get("created_at", ""),
                    reverse=True,
                )[:limit]
                return [{k: v for k, v in r.items() if k != "payload"} for r in items]

        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT job_id, status, topic_title, primary_title, qa_score, qa_passed,
                       publish_status, video_url, output_dir, created_at, updated_at
                FROM jobs ORDER BY created_at DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        if self._json_mode:
            with self._lock:
                rec = self._mem["jobs"].get(job_id)
                return dict(rec["payload"]) if rec else None

        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM jobs WHERE job_id = ?",
                (job_id,),
            ).fetchone()
        if not row:
            return None
        return json.loads(row["payload_json"])

    def update_job_status(self, job_id: str, new_status: str) -> dict[str, Any] | None:
        if self._json_mode:
            with self._lock:
                rec = self._mem["jobs"].get(job_id)
                if not rec:
                    return None
                now = utc_now_iso()
                rec["status"] = new_status
                rec["updated_at"] = now
                rec["payload"]["status"] = new_status
                rec["payload"]["updated_at"] = now
                self._flush_json()
                return dict(rec["payload"])

        data = self.get_job(job_id)
        if not data:
            return None
        data["status"] = new_status
        data["updated_at"] = utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                "UPDATE jobs SET status = ?, payload_json = ?, updated_at = ? WHERE job_id = ?",
                (new_status, json.dumps(data, ensure_ascii=False), data["updated_at"], job_id),
            )
        return data

    def save_analytics_snapshot(
        self, video_id: str, title: str, views: int, likes: int, comments: int
    ) -> None:
        if self._json_mode:
            with self._lock:
                self._mem["analytics_snapshots"].append(
                    {
                        "video_id": video_id,
                        "title": title,
                        "views": views,
                        "likes": likes,
                        "comments": comments,
                        "fetched_at": utc_now_iso(),
                    }
                )
                self._flush_json()
            return

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO analytics_snapshots (video_id, title, views, likes, comments, fetched_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (video_id, title, views, likes, comments, utc_now_iso()),
            )

    def get_recent_analytics(self, limit: int = 30) -> list[dict[str, Any]]:
        if self._json_mode:
            with self._lock:
                return list(reversed(self._mem["analytics_snapshots"][-limit:]))

        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM analytics_snapshots ORDER BY fetched_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def save_pitch_batch(
        self,
        batch_id: str,
        scheduled_for: str,
        status: str,
        pitches: list[dict[str, Any]],
        discussion: list[dict[str, Any]],
        selected_ids: list[str] | None = None,
        job_ids: list[str] | None = None,
        created_at: str | None = None,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        created = created_at or now
        sel = selected_ids or []
        jobs = job_ids or []
        batch_obj = {
            "batch_id": batch_id,
            "scheduled_for": scheduled_for,
            "status": status,
            "pitches": pitches,
            "discussion": discussion,
            "selected_ids": sel,
            "job_ids": jobs,
            "created_at": created,
            "updated_at": now,
        }

        if self._json_mode:
            with self._lock:
                self._mem["pitch_batches"][batch_id] = batch_obj
                self._flush_json()
            return batch_obj

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO pitch_batches (
                    batch_id, scheduled_for, status, pitches_json, discussion_json,
                    selected_ids_json, job_ids_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(batch_id) DO UPDATE SET
                    status=excluded.status,
                    pitches_json=excluded.pitches_json,
                    discussion_json=excluded.discussion_json,
                    selected_ids_json=excluded.selected_ids_json,
                    job_ids_json=excluded.job_ids_json,
                    updated_at=excluded.updated_at
                """,
                (
                    batch_id,
                    scheduled_for,
                    status,
                    json.dumps(pitches, ensure_ascii=False),
                    json.dumps(discussion, ensure_ascii=False),
                    json.dumps(sel, ensure_ascii=False),
                    json.dumps(jobs, ensure_ascii=False),
                    created,
                    now,
                ),
            )
        return batch_obj

    def get_pitch_batch(self, batch_id: str) -> dict[str, Any] | None:
        if self._json_mode:
            with self._lock:
                b = self._mem["pitch_batches"].get(batch_id)
                return dict(b) if b else None

        with self._connect() as conn:
            row = conn.execute("SELECT * FROM pitch_batches WHERE batch_id = ?", (batch_id,)).fetchone()
        if not row:
            return None
        return _hydrate_batch(row)

    def list_pitch_batches(self, limit: int = 20) -> list[dict[str, Any]]:
        if self._json_mode:
            with self._lock:
                return sorted(
                    self._mem["pitch_batches"].values(),
                    key=lambda b: b.get("created_at", ""),
                    reverse=True,
                )[:limit]

        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM pitch_batches ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [_hydrate_batch(r) for r in rows]

    def count_pending_pitch_batches(self) -> int:
        if self._json_mode:
            with self._lock:
                return sum(1 for b in self._mem["pitch_batches"].values() if b.get("status") == "awaiting_selection")

        with self._connect() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM pitch_batches WHERE status = 'awaiting_selection'").fetchone()[0])

    def get_summary_stats(self) -> dict[str, Any]:
        if self._json_mode:
            with self._lock:
                jobs = list(self._mem["jobs"].values())
                total = len(jobs)
                passed = sum(1 for j in jobs if j.get("qa_passed") == 1)
                published = sum(
                    1
                    for j in jobs
                    if j.get("status") == "published"
                    or str(j.get("publish_status") or "").startswith("uploaded_")
                    or j.get("publish_status") == "scheduled"
                )
                awaiting = sum(1 for j in jobs if j.get("status") in ("awaiting_approval", "ready"))
                scores = [j["qa_score"] for j in jobs if j.get("qa_score") is not None]
                pending_pitches = sum(
                    1 for b in self._mem["pitch_batches"].values() if b.get("status") == "awaiting_selection"
                )
                return {
                    "total_jobs": total,
                    "qa_passed_jobs": passed,
                    "published_jobs": published,
                    "awaiting_review": awaiting,
                    "avg_qa_score": round(sum(scores) / len(scores), 1) if scores else 0.0,
                    "topics_tracked": len(self._mem["topic_history"]),
                    "pending_pitch_batches": pending_pitches,
                }

        with self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
            passed = conn.execute("SELECT COUNT(*) FROM jobs WHERE qa_passed = 1").fetchone()[0]
            published = conn.execute(
                "SELECT COUNT(*) FROM jobs WHERE status = 'published' OR publish_status LIKE 'uploaded_%' OR publish_status = 'scheduled'"
            ).fetchone()[0]
            awaiting = conn.execute(
                "SELECT COUNT(*) FROM jobs WHERE status IN ('awaiting_approval', 'ready')"
            ).fetchone()[0]
            avg_qa = conn.execute("SELECT AVG(qa_score) FROM jobs WHERE qa_score IS NOT NULL").fetchone()[0]
            topics = conn.execute("SELECT COUNT(*) FROM topic_history").fetchone()[0]
            pending_pitches = conn.execute(
                "SELECT COUNT(*) FROM pitch_batches WHERE status = 'awaiting_selection'"
            ).fetchone()[0]
        return {
            "total_jobs": total,
            "qa_passed_jobs": passed,
            "published_jobs": published,
            "awaiting_review": awaiting,
            "avg_qa_score": round(avg_qa, 1) if avg_qa is not None else 0.0,
            "topics_tracked": topics,
            "pending_pitch_batches": pending_pitches,
        }


    def save_chat_message(self, msg: dict[str, Any]) -> dict[str, Any]:
        rec = {
            "msg_id": str(msg["msg_id"]),
            "agent_id": str(msg["agent_id"]),
            "sender_role": str(msg.get("sender_role", "agent")),
            "message": str(msg["message"]),
            "pitch_title": str(msg.get("pitch_title", "")),
            "verdict": str(msg.get("verdict", "")),
            "score": msg.get("score"),
            "task_id": str(msg.get("task_id", "")),
            "timestamp": str(msg.get("timestamp") or utc_now_iso()),
        }
        if self._json_mode:
            with self._lock:
                msgs = self._mem.setdefault("office_messages", [])
                msgs.append(rec)
                if len(msgs) > 120:
                    self._mem["office_messages"] = msgs[-120:]
                self._flush_json()
            return rec

        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO office_messages (
                    msg_id, agent_id, sender_role, message, pitch_title, verdict, score, task_id, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec["msg_id"],
                    rec["agent_id"],
                    rec["sender_role"],
                    rec["message"],
                    rec["pitch_title"],
                    rec["verdict"],
                    rec["score"],
                    rec["task_id"],
                    rec["timestamp"],
                ),
            )
        return rec

    def list_chat_messages(self, limit: int = 80) -> list[dict[str, Any]]:
        if self._json_mode:
            with self._lock:
                return list(self._mem.get("office_messages", [])[-limit:])

        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM office_messages ORDER BY timestamp DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in reversed(rows)]

    def save_manual_task(
        self,
        task_id: str,
        assigned_agent: str,
        instruction: str,
        status: str = "queued",
        result_summary: str = "",
        created_at: str | None = None,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        created = created_at or now
        rec = {
            "task_id": task_id,
            "assigned_agent": assigned_agent,
            "instruction": instruction,
            "status": status,
            "result_summary": result_summary,
            "created_at": created,
            "updated_at": now,
        }
        if self._json_mode:
            with self._lock:
                self._mem.setdefault("manual_tasks", {})[task_id] = rec
                self._flush_json()
            return rec

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO manual_tasks (
                    task_id, assigned_agent, instruction, status, result_summary, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(task_id) DO UPDATE SET
                    status=excluded.status,
                    result_summary=excluded.result_summary,
                    updated_at=excluded.updated_at
                """,
                (
                    task_id,
                    assigned_agent,
                    instruction,
                    status,
                    result_summary,
                    created,
                    now,
                ),
            )
        return rec

    def get_manual_task(self, task_id: str) -> dict[str, Any] | None:
        if self._json_mode:
            with self._lock:
                t = self._mem.get("manual_tasks", {}).get(task_id)
                return dict(t) if t else None
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM manual_tasks WHERE task_id = ?", (task_id,)).fetchone()
        return dict(row) if row else None

    def list_manual_tasks(self, limit: int = 30) -> list[dict[str, Any]]:
        if self._json_mode:
            with self._lock:
                return sorted(
                    self._mem.get("manual_tasks", {}).values(),
                    key=lambda t: t.get("created_at", ""),
                    reverse=True,
                )[:limit]
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM manual_tasks ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]


def _hydrate_batch(row: Any) -> dict[str, Any]:
    return {
        "batch_id": row["batch_id"],
        "scheduled_for": row["scheduled_for"],
        "status": row["status"],
        "pitches": json.loads(row["pitches_json"]),
        "discussion": json.loads(row["discussion_json"]),
        "selected_ids": json.loads(row["selected_ids_json"]),
        "job_ids": json.loads(row["job_ids_json"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }
