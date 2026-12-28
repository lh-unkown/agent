from __future__ import annotations

import asyncio
import json
import os
import queue
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from pydantic import BaseModel

from .cloud_auth import (
    get_firestore_admin_client,
    is_cloud_auth_enforced,
    load_firebase_client_config,
    verify_optional_owner_token,
    verify_owner_request,
)


def _token_is_owner(token: str) -> bool:
    return verify_optional_owner_token(token) is not None


def _request_is_owner(request: Request) -> bool:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return False
    return _token_is_owner(auth_header.split(" ", 1)[1].strip())
from .agents.chat_dispatcher import handle_boss_message
from .config import load_channel_config, save_channel_config
from .gdrive_export import (
    build_job_bundle_zip,
    collect_job_review_assets,
    export_job_to_drive,
    get_drive_folder_url,
    is_drive_upload_configured,
    resolve_job_media_path,
)
from .office import GLOBAL_OFFICE_HUB
from .office_ui import OFFICE_HTML
from .orchestrator import AgentGroupDirector


class CreateShortRequest(BaseModel):
    topic: str | None = None
    dry_run: bool = True
    privacy_status: str = "private"


class StartMeetingRequest(BaseModel):
    count: int | None = None
    step_delay: float = 0.7


class SelectPitchesRequest(BaseModel):
    pitch_ids: list[str]
    dry_run: bool = True
    privacy_status: str = "private"


class ChatMessageRequest(BaseModel):
    message: str
    target_agent: str = "auto"
    mode: str = "auto"  # auto | question | task


def _sync_message_to_firestore(msg: dict[str, Any], owner_id: str) -> None:
    db = get_firestore_admin_client()
    if db is None:
        return
    try:
        payload = {
            "ownerId": owner_id,
            "msg_id": msg["msg_id"],
            "agent_id": msg["agent_id"],
            "sender_role": msg.get("sender_role", "agent"),
            "message": msg["message"],
            "pitch_title": msg.get("pitch_title", ""),
            "verdict": msg.get("verdict", ""),
            "score": msg.get("score"),
            "task_id": msg.get("task_id", ""),
            "timestamp": msg["timestamp"],
        }
        db.collection("office_messages").document(msg["msg_id"]).set(payload)
    except Exception:
        pass


def _sync_task_to_firestore(task: dict[str, Any], owner_id: str) -> None:
    db = get_firestore_admin_client()
    if db is None:
        return
    try:
        payload = {
            "ownerId": owner_id,
            "task_id": task["task_id"],
            "assigned_agent": task["assigned_agent"],
            "instruction": task["instruction"],
            "status": task["status"],
            "result_summary": task.get("result_summary", ""),
            "created_at": task["created_at"],
            "updated_at": task["updated_at"],
        }
        db.collection("manual_tasks").document(task["task_id"]).set(payload)
    except Exception:
        pass


class ConfigUpdateRequest(BaseModel):
    channel_name: str | None = None
    channel_handle: str | None = None
    niche: str | None = None
    target_audience: str | None = None
    tone: str | None = None
    cta_style: str | None = None
    timezone: str | None = None
    shorts_per_day: int | None = None
    morning_pitch_time: str | None = None
    pitches_per_morning: int | None = None
    auto_morning_meeting: bool | None = None
    gdrive_folder_id: str | None = None


def _sync_batch_to_firestore(batch: dict[str, Any], owner_id: str) -> None:
    db = get_firestore_admin_client()
    if db is None:
        return
    try:
        payload = {
            "ownerId": owner_id,
            "batch_id": batch["batch_id"],
            "scheduled_for": batch["scheduled_for"],
            "status": batch["status"],
            "pitches": batch["pitches"],
            "discussion": batch["discussion"],
            "selected_ids": batch.get("selected_ids", []),
            "job_ids": batch.get("job_ids", []),
            "created_at": batch["created_at"],
            "updated_at": batch["updated_at"],
        }
        db.collection("pitch_batches").document(batch["batch_id"]).set(payload)
    except Exception:
        pass


def _sync_job_to_firestore(job_dict: dict[str, Any], owner_id: str) -> None:
    db = get_firestore_admin_client()
    if db is None:
        return
    try:
        summary = {
            "script": job_dict.get("script"),
            "seo": job_dict.get("seo"),
            "qa": job_dict.get("qa"),
            "publish": job_dict.get("publish"),
            "events": [e for e in job_dict.get("events", []) if e.get("status") != "started"][-12:],
        }
        summary_str = json.dumps(summary, ensure_ascii=False)[:29500]
        doc = {
            "ownerId": owner_id,
            "job_id": job_dict["job_id"],
            "status": job_dict["status"],
            "topic_title": (job_dict.get("topic") or {}).get("title") or job_dict.get("requested_topic") or "",
            "primary_title": (job_dict.get("seo") or {}).get("primary_title") or "",
            "qa_score": int((job_dict.get("qa") or {}).get("total_score") or 0),
            "publish_status": (job_dict.get("publish") or {}).get("status") or "",
            "summary_json": summary_str,
            "created_at": job_dict["created_at"],
            "updated_at": job_dict["updated_at"],
        }
        db.collection("shorts_jobs").document(job_dict["job_id"]).set(doc)
    except Exception:
        pass


def _sync_config_to_firestore(cfg_dict: dict[str, Any], owner_id: str) -> None:
    db = get_firestore_admin_client()
    if db is None:
        return
    try:
        doc = {
            "ownerId": owner_id,
            "channel_name": cfg_dict["channel_name"],
            "channel_handle": cfg_dict["channel_handle"],
            "niche": cfg_dict["niche"],
            "cta_style": cfg_dict["cta_style"],
            "timezone": cfg_dict["timezone"],
            "morning_pitch_time": cfg_dict["morning_pitch_time"],
            "pitches_per_morning": int(cfg_dict["pitches_per_morning"]),
            "auto_morning_meeting": bool(cfg_dict["auto_morning_meeting"]),
            "gdrive_folder_id": str(cfg_dict.get("gdrive_folder_id", ""))[:128],
            "updatedAt": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        }
        db.collection("channel_configs").document(owner_id).set(doc)
    except Exception:
        pass


def create_app() -> FastAPI:
    app = FastAPI(title="ZoomedSecrets — Live Top-Down AI Agents Office", version="0.3.0")
    lock = threading.Lock()
    state: dict[str, Any] = {"running": False, "last_error": None, "last_job_id": None, "owner_uid": os.getenv("OWNER_UID", "").strip()}
    fired_morning_dates: set[str] = set()

    def _resolve_owner_uid() -> str:
        if state["owner_uid"]:
            return str(state["owner_uid"])
        db = get_firestore_admin_client()
        if db is not None:
            try:
                docs = list(db.collection("channel_configs").limit(1).stream())
                if docs:
                    uid = str(docs[0].to_dict().get("ownerId") or docs[0].id)
                    state["owner_uid"] = uid
                    return uid
            except Exception:
                pass
        return "local"

    def get_director() -> AgentGroupDirector:
        cfg = load_channel_config()
        if is_cloud_auth_enforced():
            # Use writable /tmp on Cloud Run for ephemeral working media & SQLite scratch
            cfg.output_dir = Path("/tmp/zoomedsecrets/output")
            cfg.db_path = Path("/tmp/zoomedsecrets/shorts_crew.db")
        return AgentGroupDirector(config=cfg, office=GLOBAL_OFFICE_HUB)

    def _start_meeting_bg(count: int | None = None, step_delay: float = 0.7, owner_id: str | None = None) -> None:
        if not lock.acquire(blocking=False):
            return
        state["running"] = True
        state["last_error"] = None
        resolved_owner = owner_id or _resolve_owner_uid()

        def _worker() -> None:
            try:
                director = get_director()
                batch = director.hold_morning_meeting(count=count, step_delay=step_delay)
                _sync_batch_to_firestore(batch, resolved_owner)
            except Exception as exc:
                state["last_error"] = str(exc)
                GLOBAL_OFFICE_HUB.reset_idle(f"Meeting error: {exc}")
            finally:
                state["running"] = False
                lock.release()

        threading.Thread(target=_worker, daemon=True).start()

    # Background watcher for daily 07:30 AM (Asia/Colombo) automated pitch meeting
    def _morning_clock_watcher() -> None:
        while True:
            try:
                cfg = load_channel_config()
                if cfg.schedule.auto_morning_meeting:
                    try:
                        tz = ZoneInfo(cfg.schedule.timezone)
                    except ZoneInfoNotFoundError:
                        tz = timezone.utc
                    now_local = datetime.now(tz)
                    hh_mm = now_local.strftime("%H:%M")
                    day_key = now_local.strftime("%Y-%m-%d")
                    target_hh_mm = (cfg.schedule.morning_pitch_time or "07:30").strip()
                    if hh_mm == target_hh_mm and day_key not in fired_morning_dates and not state["running"]:
                        fired_morning_dates.add(day_key)
                        _start_meeting_bg(step_delay=0.75)
            except Exception:
                pass
            time.sleep(20)

    threading.Thread(target=_morning_clock_watcher, daemon=True).start()

    # Sync pending Boss Desk inbox indicator and arrange workers naturally across all rooms
    try:
        d = get_director()
        GLOBAL_OFFICE_HUB.set_pending_batches(d.store.count_pending_pitch_batches())
        GLOBAL_OFFICE_HUB.move_idle_scene("living")
    except Exception:
        pass

    @app.get("/api/firebase-config")
    def firebase_config() -> dict[str, Any]:
        return {
            "config": load_firebase_client_config(),
            "authRequired": is_cloud_auth_enforced(),
        }

    @app.post("/api/office/scene/{scene}")
    def switch_office_scene(scene: str, user: dict[str, Any] = Depends(verify_owner_request)) -> dict[str, Any]:
        allowed = {"desks", "tea", "lobby", "meeting_preview", "living"}
        if scene not in allowed:
            raise HTTPException(status_code=400, detail=f"Scene must be one of {sorted(allowed)}")
        GLOBAL_OFFICE_HUB.move_idle_scene(scene)
        return {"ok": True, "scene": scene}

    @app.get("/api/overview")
    def overview(user: dict[str, Any] = Depends(verify_owner_request)) -> dict[str, Any]:
        director = get_director()
        return {
            "health": director.health_summary(),
            "agents": director.roster(),
            "running": state["running"],
            "last_error": state["last_error"],
            "last_job_id": state["last_job_id"],
            "jobs": director.store.list_jobs(limit=30),
            "analytics": director.store.get_recent_analytics(limit=15),
        }

    @app.get("/api/office/state")
    def office_state(request: Request) -> dict[str, Any]:
        snap = GLOBAL_OFFICE_HUB.snapshot()
        if is_cloud_auth_enforced() and not _request_is_owner(request):
            snap["meeting_feed"] = []
        return snap

    @app.get("/api/office/feed")
    def office_feed(user: dict[str, Any] = Depends(verify_owner_request)) -> dict[str, Any]:
        director = get_director()
        snap = GLOBAL_OFFICE_HUB.snapshot()
        feed = list(snap.get("meeting_feed", []))
        stored_msgs = director.store.list_chat_messages(limit=50)
        if not feed and stored_msgs:
            feed = stored_msgs
        elif not feed:
            batches = director.store.list_pitch_batches(limit=1)
            if batches:
                feed = list(batches[0].get("discussion", []))
            elif get_firestore_admin_client() is not None:
                try:
                    db = get_firestore_admin_client()
                    msg_docs = list(
                        db.collection("office_messages")
                        .where("ownerId", "==", str(user["uid"]))
                        .limit(40)
                        .stream()
                    )
                    if msg_docs:
                        feed = sorted(
                            [d.to_dict() for d in msg_docs],
                            key=lambda x: (
                                str(x.get("timestamp", "")),
                                0 if (x.get("sender_role") == "boss" or x.get("agent_id") == "Boss") else 1,
                                str(x.get("msg_id", "")),
                            ),
                        )
                    else:
                        docs = list(
                            db.collection("pitch_batches")
                            .where("ownerId", "==", str(user["uid"]))
                            .limit(5)
                            .stream()
                        )
                        if docs:
                            latest = max((d.to_dict() for d in docs), key=lambda x: x.get("created_at", ""))
                            feed = list(latest.get("discussion", []))
                except Exception:
                    pass
        tasks = director.store.list_manual_tasks(limit=20)
        if not tasks and get_firestore_admin_client() is not None:
            try:
                db = get_firestore_admin_client()
                t_docs = list(
                    db.collection("manual_tasks")
                    .where("ownerId", "==", str(user["uid"]))
                    .limit(20)
                    .stream()
                )
                tasks = sorted(
                    [d.to_dict() for d in t_docs],
                    key=lambda x: x.get("created_at", ""),
                    reverse=True,
                )
            except Exception:
                pass
        return {
            "mode": snap.get("mode"),
            "banner": snap.get("banner"),
            "meeting_feed": feed,
            "tasks": tasks,
            "llm_live": director.llm.is_live(),
            "llm_provider": director.llm.active_provider,
            "timestamp": snap.get("timestamp"),
        }

    @app.post("/api/chat/send")
    def chat_send(
        req: ChatMessageRequest,
        user: dict[str, Any] = Depends(verify_owner_request),
    ) -> dict[str, Any]:
        msg_text = req.message.strip()
        if not msg_text:
            raise HTTPException(status_code=400, detail="Message cannot be empty.")
        if len(msg_text) > 1000:
            raise HTTPException(status_code=400, detail="Message too long (max 1000 chars).")
        owner_id = str(user.get("uid", "local"))
        if user.get("uid"):
            state["owner_uid"] = owner_id

        director = get_director()
        recent_history = director.store.list_chat_messages(limit=12)
        if not recent_history and get_firestore_admin_client() is not None:
            try:
                db = get_firestore_admin_client()
                docs = list(
                    db.collection("office_messages")
                    .where("ownerId", "==", owner_id)
                    .limit(20)
                    .stream()
                )
                recent_history = sorted(
                    [d.to_dict() for d in docs],
                    key=lambda x: (str(x.get("timestamp", "")), 0 if x.get("sender_role") == "boss" else 1),
                )[-12:]
            except Exception:
                pass

        # 1. Record & broadcast Boss message immediately
        boss_entry = GLOBAL_OFFICE_HUB.post_chat_entry(
            agent_id="Boss",
            sender_role="boss",
            message=msg_text,
            verdict="task" if req.mode == "task" else "boss",
        )
        director.store.save_chat_message(boss_entry)
        _sync_message_to_firestore(boss_entry, owner_id)

        # 2. Dispatch to specialist agent with conversation memory
        result = handle_boss_message(
            director=director,
            message=msg_text,
            explicit_target=req.target_agent,
            explicit_mode=req.mode,
            recent_messages=recent_history + [boss_entry],
        )

        # 3. Record & broadcast Agent reply
        agent_entry = GLOBAL_OFFICE_HUB.post_chat_entry(
            agent_id=result.target_agent,
            sender_role="agent",
            message=result.reply_text,
            verdict=result.verdict,
            task_id=(result.task or {}).get("task_id", ""),
        )
        director.store.save_chat_message(agent_entry)
        _sync_message_to_firestore(agent_entry, owner_id)

        if result.task:
            _sync_task_to_firestore(result.task, owner_id)

        # 4. Trigger real background action if requested
        if result.action == "start_meeting" and not state["running"]:
            _start_meeting_bg(step_delay=0.65, owner_id=owner_id)
        elif result.action == "create_short" and result.action_payload:
            topic = str(result.action_payload.get("topic", "")).strip()
            if topic and lock.acquire(blocking=False):
                state["running"] = True
                state["last_error"] = None
                task_ref = result.task

                def _run_short_task() -> None:
                    try:
                        d = get_director()
                        job = d.create_short(topic=topic, dry_run=True, privacy_status="private")
                        _sync_job_to_firestore(job.to_dict(), owner_id)
                        state["last_job_id"] = job.job_id
                        if task_ref:
                            updated_task = d.store.save_manual_task(
                                task_id=task_ref["task_id"],
                                assigned_agent=task_ref["assigned_agent"],
                                instruction=task_ref["instruction"],
                                status="done",
                                result_summary=f"Created job {job.job_id} (QA {job.qa.total_score if job.qa else 'N/A'}/100).",
                                created_at=task_ref["created_at"],
                            )
                            _sync_task_to_firestore(updated_task, owner_id)
                        done_entry = GLOBAL_OFFICE_HUB.post_chat_entry(
                            agent_id="QualityReviewAgent",
                            sender_role="agent",
                            message=f"Short complete! Check Queue for '{topic}' (Job {job.job_id}, QA {job.qa.total_score if job.qa else 'N/A'}/100).",
                            verdict="task_done",
                            task_id=(task_ref or {}).get("task_id", ""),
                        )
                        d.store.save_chat_message(done_entry)
                        _sync_message_to_firestore(done_entry, owner_id)
                    except Exception as exc:
                        state["last_error"] = str(exc)
                        GLOBAL_OFFICE_HUB.reset_idle(f"Task error: {exc}")
                    finally:
                        state["running"] = False
                        lock.release()

                threading.Thread(target=_run_short_task, daemon=True).start()
        elif result.action == "update_time":
            _sync_config_to_firestore(get_config(), owner_id)

        return {
            "ok": True,
            "intent": result.intent,
            "target_agent": result.target_agent,
            "boss_message": boss_entry,
            "agent_reply": agent_entry,
            "task": result.task,
            "action": result.action,
        }

    @app.get("/api/tasks")
    def list_tasks(
        limit: int = 30,
        user: dict[str, Any] = Depends(verify_owner_request),
    ) -> dict[str, Any]:
        director = get_director()
        tasks = director.store.list_manual_tasks(limit=limit)
        if not tasks and get_firestore_admin_client() is not None:
            try:
                db = get_firestore_admin_client()
                docs = list(
                    db.collection("manual_tasks")
                    .where("ownerId", "==", str(user["uid"]))
                    .limit(limit)
                    .stream()
                )
                tasks = sorted([d.to_dict() for d in docs], key=lambda x: x.get("created_at", ""), reverse=True)
            except Exception:
                pass
        return {"tasks": tasks}

    @app.post("/api/tasks/{task_id}/status/{new_status}")
    def update_task_status(
        task_id: str,
        new_status: str,
        user: dict[str, Any] = Depends(verify_owner_request),
    ) -> dict[str, Any]:
        if new_status not in ("queued", "in_progress", "done", "cancelled"):
            raise HTTPException(status_code=400, detail="Invalid task status.")
        director = get_director()
        existing = director.store.get_manual_task(task_id)
        if not existing:
            db = get_firestore_admin_client()
            if db is not None:
                snap = db.collection("manual_tasks").document(task_id).get()
                if snap.exists and snap.to_dict().get("ownerId") == str(user["uid"]):
                    existing = snap.to_dict()
        if not existing:
            raise HTTPException(status_code=404, detail="Task not found.")
        updated = director.store.save_manual_task(
            task_id=task_id,
            assigned_agent=existing["assigned_agent"],
            instruction=existing["instruction"],
            status=new_status,
            result_summary=existing.get("result_summary", ""),
            created_at=existing.get("created_at"),
        )
        _sync_task_to_firestore(updated, str(user.get("uid", "local")))
        GLOBAL_OFFICE_HUB.assign_task_animation(
            existing["assigned_agent"],
            f"Task {new_status}: {existing['instruction'][:30]}",
            status="done" if new_status == "done" else "idle",
        )
        return {"ok": True, "task": updated}

    @app.get("/api/office/stream")
    async def office_stream(token: str = "") -> StreamingResponse:
        include_chat = (not is_cloud_auth_enforced()) or _token_is_owner(token)
        q = GLOBAL_OFFICE_HUB.subscribe()

        async def _events():
            try:
                snap = GLOBAL_OFFICE_HUB.snapshot()
                if not include_chat:
                    snap["meeting_feed"] = []
                yield f"data: {json.dumps(snap, ensure_ascii=False)}\n\n"
                while True:
                    try:
                        msg = await asyncio.get_running_loop().run_in_executor(None, lambda: q.get(timeout=15.0))
                        if not include_chat:
                            parsed = json.loads(msg)
                            parsed["meeting_feed"] = []
                            msg = json.dumps(parsed, ensure_ascii=False)
                        yield f"data: {msg}\n\n"
                    except queue.Empty:
                        yield ": keepalive\n\n"
            finally:
                GLOBAL_OFFICE_HUB.unsubscribe(q)

        return StreamingResponse(_events(), media_type="text/event-stream")

    @app.post("/api/meetings/start")
    def start_meeting(
        req: StartMeetingRequest,
        user: dict[str, Any] = Depends(verify_owner_request),
    ) -> dict[str, Any]:
        if state["running"]:
            raise HTTPException(status_code=409, detail="Agents are currently busy in a meeting or production run.")
        if user.get("uid"):
            state["owner_uid"] = str(user["uid"])
        _start_meeting_bg(
            count=req.count,
            step_delay=max(0.0, min(3.0, req.step_delay)),
            owner_id=str(user.get("uid", "local")),
        )
        return {"accepted": True, "message": "Morning idea roundtable started."}

    @app.get("/api/pitches")
    def list_pitches(
        limit: int = 20,
        user: dict[str, Any] = Depends(verify_owner_request),
    ) -> dict[str, Any]:
        director = get_director()
        batches = director.store.list_pitch_batches(limit=limit)
        if not batches and get_firestore_admin_client() is not None:
            try:
                db = get_firestore_admin_client()
                docs = (
                    db.collection("pitch_batches")
                    .where("ownerId", "==", str(user["uid"]))
                    .limit(limit)
                    .stream()
                )
                batches = sorted(
                    [d.to_dict() for d in docs],
                    key=lambda x: x.get("created_at", ""),
                    reverse=True,
                )
            except Exception:
                pass
        return {"batches": batches}

    @app.get("/api/pitches/{batch_id}")
    def get_pitch(
        batch_id: str,
        user: dict[str, Any] = Depends(verify_owner_request),
    ) -> dict[str, Any]:
        director = get_director()
        batch = director.store.get_pitch_batch(batch_id)
        if not batch:
            db = get_firestore_admin_client()
            if db is not None:
                snap = db.collection("pitch_batches").document(batch_id).get()
                if snap.exists and snap.to_dict().get("ownerId") == str(user["uid"]):
                    return snap.to_dict()
            raise HTTPException(status_code=404, detail="Pitch batch not found")
        return batch

    @app.post("/api/pitches/{batch_id}/select")
    def select_pitches(
        batch_id: str,
        req: SelectPitchesRequest,
        user: dict[str, Any] = Depends(verify_owner_request),
    ) -> dict[str, Any]:
        if not req.pitch_ids:
            raise HTTPException(status_code=400, detail="Select at least one pitch_id.")
        if not lock.acquire(blocking=False):
            raise HTTPException(status_code=409, detail="Agents are currently busy.")
        state["running"] = True
        state["last_error"] = None
        owner_id = str(user.get("uid", "local"))

        def _worker() -> None:
            try:
                director = get_director()
                # Hydrate batch from Firestore into local scratch if container restarted
                if not director.store.get_pitch_batch(batch_id):
                    db = get_firestore_admin_client()
                    if db is not None:
                        snap = db.collection("pitch_batches").document(batch_id).get()
                        if snap.exists and snap.to_dict().get("ownerId") == owner_id:
                            b = snap.to_dict()
                            director.store.save_pitch_batch(
                                batch_id=b["batch_id"],
                                scheduled_for=b["scheduled_for"],
                                status=b["status"],
                                pitches=b["pitches"],
                                discussion=b["discussion"],
                                selected_ids=b.get("selected_ids", []),
                                job_ids=b.get("job_ids", []),
                                created_at=b.get("created_at"),
                            )
                jobs = director.produce_selected_pitches(
                    batch_id=batch_id,
                    pitch_ids=req.pitch_ids,
                    dry_run=req.dry_run,
                    privacy_status=req.privacy_status,
                )
                for j in jobs:
                    _sync_job_to_firestore(j.to_dict(), owner_id)
                updated_batch = director.store.get_pitch_batch(batch_id)
                if updated_batch:
                    _sync_batch_to_firestore(updated_batch, owner_id)
                if jobs:
                    state["last_job_id"] = jobs[-1].job_id
            except Exception as exc:
                state["last_error"] = str(exc)
                GLOBAL_OFFICE_HUB.reset_idle(f"Production error: {exc}")
            finally:
                state["running"] = False
                lock.release()

        threading.Thread(target=_worker, daemon=True).start()
        return {"accepted": True, "selected_count": len(req.pitch_ids)}

    @app.get("/api/config")
    def get_config() -> dict[str, Any]:
        cfg = load_channel_config()
        director = get_director()
        folder_id = director.env.gdrive_folder_id or cfg.publishing.gdrive_folder_id
        return {
            "channel_name": cfg.channel_name,
            "channel_handle": cfg.channel_handle,
            "niche": cfg.niche,
            "target_audience": cfg.target_audience,
            "tone": cfg.tone,
            "cta_style": cfg.cta_style,
            "timezone": cfg.schedule.timezone,
            "preferred_hours_local": cfg.schedule.preferred_hours_local,
            "shorts_per_day": cfg.schedule.shorts_per_day,
            "morning_pitch_time": cfg.schedule.morning_pitch_time,
            "pitches_per_morning": cfg.schedule.pitches_per_morning,
            "auto_morning_meeting": cfg.schedule.auto_morning_meeting,
            "default_privacy": cfg.publishing.default_privacy,
            "gdrive_folder_id": folder_id,
            "gdrive_folder_url": get_drive_folder_url(folder_id),
            "gdrive_configured": is_drive_upload_configured(director.env),
        }

    @app.post("/api/config")
    def update_config(
        req: ConfigUpdateRequest,
        user: dict[str, Any] = Depends(verify_owner_request),
    ) -> dict[str, Any]:
        import re as _re

        cfg = load_channel_config()
        if req.channel_name is not None:
            cfg.channel_name = req.channel_name.strip()[:120] or cfg.channel_name
        if req.channel_handle is not None:
            cfg.channel_handle = req.channel_handle.strip()[:80] or cfg.channel_handle
        if req.niche is not None:
            cfg.niche = req.niche.strip()[:300] or cfg.niche
        if req.target_audience is not None:
            cfg.target_audience = req.target_audience.strip()[:300] or cfg.target_audience
        if req.tone is not None:
            cfg.tone = req.tone.strip()[:200] or cfg.tone
        if req.cta_style is not None:
            cfg.cta_style = req.cta_style.strip()[:300] or cfg.cta_style
        if req.timezone is not None:
            cfg.schedule.timezone = req.timezone.strip()[:80] or cfg.schedule.timezone
        if req.shorts_per_day is not None:
            cfg.schedule.shorts_per_day = max(1, min(6, int(req.shorts_per_day)))
        if req.morning_pitch_time is not None:
            t_val = req.morning_pitch_time.strip()
            if not _re.match(r"^([01][0-9]|2[0-3]):[0-5][0-9]$", t_val):
                raise HTTPException(status_code=400, detail="morning_pitch_time must be 24h HH:MM (00:00–23:59).")
            cfg.schedule.morning_pitch_time = t_val
        if req.pitches_per_morning is not None:
            cfg.schedule.pitches_per_morning = max(2, min(8, int(req.pitches_per_morning)))
        if req.auto_morning_meeting is not None:
            cfg.schedule.auto_morning_meeting = bool(req.auto_morning_meeting)
        if req.gdrive_folder_id is not None:
            fid = req.gdrive_folder_id.strip()
            if fid and not _re.match(r"^[a-zA-Z0-9_-]{1,128}$", fid):
                raise HTTPException(status_code=400, detail="Invalid Google Drive folder ID format.")
            cfg.publishing.gdrive_folder_id = fid
        save_channel_config(cfg)
        updated = get_config()
        _sync_config_to_firestore(updated, str(user.get("uid", "local")))
        return {"ok": True, "config": updated}

    @app.get("/api/ideas")
    def ideas(count: int = 5, user: dict[str, Any] = Depends(verify_owner_request)) -> dict[str, Any]:
        director = get_director()
        items = director.brainstorm(count=max(1, min(10, count)))
        return {"ideas": [vars(i) for i in items]}

    @app.post("/api/run")
    def trigger_run(
        req: CreateShortRequest,
        user: dict[str, Any] = Depends(verify_owner_request),
    ) -> dict[str, Any]:
        if not lock.acquire(blocking=False):
            raise HTTPException(status_code=409, detail="Agent group is already running.")
        state["running"] = True
        state["last_error"] = None
        owner_id = str(user.get("uid", "local"))

        def _worker() -> None:
            try:
                director = get_director()
                job = director.create_short(
                    topic=req.topic,
                    dry_run=req.dry_run,
                    privacy_status=req.privacy_status,
                )
                _sync_job_to_firestore(job.to_dict(), owner_id)
                state["last_job_id"] = job.job_id
            except Exception as exc:
                state["last_error"] = str(exc)
                GLOBAL_OFFICE_HUB.reset_idle(f"Run error: {exc}")
            finally:
                state["running"] = False
                lock.release()

        threading.Thread(target=_worker, daemon=True).start()
        return {"accepted": True, "message": "Agent group started producing your Short."}

    @app.get("/api/jobs/{job_id}")
    def get_job(job_id: str, user: dict[str, Any] = Depends(verify_owner_request)) -> dict[str, Any]:
        director = get_director()
        folder_id = director.env.gdrive_folder_id or director.config.publishing.gdrive_folder_id
        drive_meta = {
            "gdrive_folder_id": folder_id,
            "gdrive_folder_url": get_drive_folder_url(folder_id),
            "gdrive_configured": is_drive_upload_configured(director.env),
        }
        data = director.store.get_job(job_id)
        if not data:
            db = get_firestore_admin_client()
            if db is not None:
                snap = db.collection("shorts_jobs").document(job_id).get()
                if snap.exists and snap.to_dict().get("ownerId") == str(user["uid"]):
                    d = snap.to_dict()
                    parsed = json.loads(d.get("summary_json", "{}"))
                    return {
                        "job_id": d["job_id"],
                        "status": d["status"],
                        "created_at": d["created_at"],
                        "updated_at": d["updated_at"],
                        "assets": collect_job_review_assets(Path(director.config.output_dir) / job_id),
                        **drive_meta,
                        **parsed,
                    }
            raise HTTPException(status_code=404, detail="Job not found")
        out_dir = Path(data.get("output_dir") or (Path(director.config.output_dir) / job_id))
        return {
            **data,
            "assets": collect_job_review_assets(out_dir),
            **drive_meta,
        }

    @app.post("/api/jobs/{job_id}/status/{new_status}")
    def set_job_status(
        job_id: str,
        new_status: str,
        user: dict[str, Any] = Depends(verify_owner_request),
    ) -> dict[str, Any]:
        if new_status not in ("approved", "rejected", "awaiting_approval"):
            raise HTTPException(status_code=400, detail="Unsupported status")
        director = get_director()
        updated = director.store.update_job_status(job_id, new_status)
        if updated:
            _sync_job_to_firestore(updated, str(user.get("uid", "local")))
            return {"ok": True, "status": new_status}
        db = get_firestore_admin_client()
        if db is not None:
            ref = db.collection("shorts_jobs").document(job_id)
            snap = ref.get()
            if snap.exists and snap.to_dict().get("ownerId") == str(user["uid"]):
                ref.update({"status": new_status, "updated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat()})
                return {"ok": True, "status": new_status}
        raise HTTPException(status_code=404, detail="Job not found")

    @app.post("/api/jobs/{job_id}/export-drive")
    def export_job_drive(
        job_id: str,
        user: dict[str, Any] = Depends(verify_owner_request),
    ) -> dict[str, Any]:
        """Approve a reviewed Short and export its package/video into Google Drive (ZoomedSecrets Exports)."""
        director = get_director()
        owner_id = str(user.get("uid", "local"))
        job_data = director.store.get_job(job_id)
        if not job_data:
            db = get_firestore_admin_client()
            if db is not None:
                snap = db.collection("shorts_jobs").document(job_id).get()
                if snap.exists and snap.to_dict().get("ownerId") == owner_id:
                    d = snap.to_dict()
                    parsed = json.loads(d.get("summary_json", "{}"))
                    job_data = {
                        "job_id": d["job_id"],
                        "status": d["status"],
                        "output_dir": str(Path(director.config.output_dir) / job_id),
                        "created_at": d["created_at"],
                        "updated_at": d["updated_at"],
                        **parsed,
                    }
        if not job_data:
            raise HTTPException(status_code=404, detail="Job not found")

        # Mark approved once Boss explicitly taps Approve & Export to Drive
        updated = director.store.update_job_status(job_id, "approved")
        out_dir = Path(job_data.get("output_dir") or (Path(director.config.output_dir) / job_id))
        title = ((job_data.get("seo") or {}).get("primary_title") or (job_data.get("topic") or {}).get("title") or job_id)
        folder_id = director.env.gdrive_folder_id or director.config.publishing.gdrive_folder_id

        # Render real satellite zoom-in output.mp4 if voiceover audio is present and output.mp4 is missing
        output_mp4 = out_dir / "output.mp4"
        if not output_mp4.exists():
            voice_file = (out_dir / "voiceover.mp3") if (out_dir / "voiceover.mp3").exists() else (out_dir / "voiceover.wav")
            if voice_file.exists():
                import re as _re
                from services.satellite_video import render_satellite_zoom_video

                lat, lon = 25.1972, 55.2744
                topic_obj = job_data.get("topic") or {}
                seo_obj = job_data.get("seo") or {}
                if isinstance(topic_obj.get("lat"), (int, float)) and isinstance(topic_obj.get("lon"), (int, float)):
                    lat, lon = float(topic_obj["lat"]), float(topic_obj["lon"])
                else:
                    blob = f"{topic_obj.get('title', '')} {topic_obj.get('angle', '')} {seo_obj.get('description', '')}"
                    m = _re.search(r"(-?\d{1,2}\.\d+)\s*,\s*(-?\d{1,3}\.\d+)", blob)
                    if m:
                        lat, lon = float(m.group(1)), float(m.group(2))

                duration = float(
                    (job_data.get("voice") or {}).get("duration_seconds")
                    or (job_data.get("render") or {}).get("duration_seconds")
                    or 30.0
                )
                ass_path = out_dir / "captions.ass"
                try:
                    render_satellite_zoom_video(
                        lat=lat,
                        lon=lon,
                        duration=duration,
                        voiceover_path=voice_file,
                        ass_captions_path=ass_path if ass_path.exists() else None,
                        output_path=output_mp4,
                    )
                except Exception:
                    # Keep export flowing with existing assets if ffmpeg or network is unavailable
                    pass

        result = export_job_to_drive(
            out_dir=out_dir,
            job_id=job_id,
            title=str(title),
            folder_id=folder_id,
            env=director.env,
        )

        # Persist Drive status back to Firestore & local job metadata when possible
        now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        if updated:
            pub = dict(updated.get("publish") or {})
            pub["status"] = result.get("status", pub.get("status", "approved_ready_for_drive"))
            if result.get("primary_url"):
                pub["video_url"] = result["primary_url"]
            elif result.get("folder_url"):
                pub["video_url"] = result["folder_url"]
            pub["message"] = result.get("message", "")
            updated["publish"] = pub
            updated["updated_at"] = now_iso
            _sync_job_to_firestore(updated, owner_id)
        else:
            db = get_firestore_admin_client()
            if db is not None:
                ref = db.collection("shorts_jobs").document(job_id)
                ref.update(
                    {
                        "status": "approved",
                        "publish_status": result.get("status", "approved_ready_for_drive"),
                        "updated_at": now_iso,
                    }
                )

        # Notify HQ live chat
        entry = GLOBAL_OFFICE_HUB.post_chat_entry(
            agent_id="PublisherAgent",
            sender_role="agent",
            message=f"{title}: {result.get('message', 'Ready for Google Drive export.')}",
            verdict="exported" if result.get("mode") == "uploaded" else "approved",
        )
        director.store.save_chat_message(entry)
        _sync_message_to_firestore(entry, owner_id)

        return {
            **result,
            "job_id": job_id,
            "job_status": "approved",
            "bundle_url": f"/api/media/{job_id}/bundle.zip" if (out_dir / "bundle.zip").exists() else "",
        }

    @app.get("/api/media/{job_id}/{filename}")
    def get_media(
        job_id: str,
        filename: str,
        request: Request,
        token: str = "",
    ) -> FileResponse:
        # Support Authorization header OR ?token= query param so <img>, <video>, <audio>, and download links work securely on Cloud Run
        if is_cloud_auth_enforced():
            if not _request_is_owner(request) and not _token_is_owner(token):
                raise HTTPException(status_code=401, detail="Sign in with Google to preview or download media.")

        director = get_director()
        data = director.store.get_job(job_id)
        out_dir = Path(data["output_dir"]) if data and data.get("output_dir") else (Path(director.config.output_dir) / job_id)
        if filename == "bundle.zip" and out_dir.exists() and not (out_dir / "bundle.zip").exists():
            try:
                build_job_bundle_zip(out_dir)
            except Exception:
                pass
        path = resolve_job_media_path(out_dir, filename)
        if path is None or not path.exists():
            raise HTTPException(status_code=404, detail="Asset not found")
        media_headers = {"Content-Disposition": f'attachment; filename="{job_id}_{filename}"'} if filename == "bundle.zip" else {}
        return FileResponse(str(path), headers=media_headers)

    @app.get("/manifest.webmanifest")
    def manifest() -> dict[str, Any]:
        return {
            "name": "ZoomedSecrets HQ — Live Agents Office",
            "short_name": "ZoomedSecrets",
            "start_url": "/",
            "display": "standalone",
            "background_color": "#040710",
            "theme_color": "#040710",
            "icons": [
                {
                    "src": "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 192 192'%3E%3Crect width='192' height='192' rx='40' fill='%2305070f'/%3E%3Ccircle cx='96' cy='96' r='64' fill='none' stroke='%2322d3ee' stroke-width='10'/%3E%3Ccircle cx='96' cy='96' r='28' fill='none' stroke='%23c084fc' stroke-width='10'/%3E%3C/svg%3E",
                    "sizes": "192x192",
                    "type": "image/svg+xml",
                }
            ],
        }

    @app.get("/", response_class=HTMLResponse)
    def index() -> HTMLResponse:
        return HTMLResponse(
            OFFICE_HTML,
            headers={
                "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                "Pragma": "no-cache",
                "Expires": "0",
            },
        )

    return app


app = create_app()
