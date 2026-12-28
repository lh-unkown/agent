from __future__ import annotations

import asyncio
import queue
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from pydantic import BaseModel

from .config import load_channel_config, save_channel_config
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


def create_app() -> FastAPI:
    app = FastAPI(title="ZoomedSecrets — Live AI Agents Office", version="0.2.0")
    lock = threading.Lock()
    state: dict[str, Any] = {"running": False, "last_error": None, "last_job_id": None}
    fired_morning_dates: set[str] = set()

    def get_director() -> AgentGroupDirector:
        return AgentGroupDirector(config=load_channel_config(), office=GLOBAL_OFFICE_HUB)

    def _start_meeting_bg(count: int | None = None, step_delay: float = 0.7) -> None:
        if not lock.acquire(blocking=False):
            return
        state["running"] = True
        state["last_error"] = None

        def _worker() -> None:
            try:
                director = get_director()
                director.hold_morning_meeting(count=count, step_delay=step_delay)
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

    @app.post("/api/office/scene/{scene}")
    def switch_office_scene(scene: str) -> dict[str, Any]:
        allowed = {"desks", "tea", "lobby", "meeting_preview", "living"}
        if scene not in allowed:
            raise HTTPException(status_code=400, detail=f"Scene must be one of {sorted(allowed)}")
        GLOBAL_OFFICE_HUB.move_idle_scene(scene)
        return {"ok": True, "scene": scene}

    @app.get("/api/overview")
    def overview() -> dict[str, Any]:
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
    def office_state() -> dict[str, Any]:
        return GLOBAL_OFFICE_HUB.snapshot()

    @app.get("/api/office/stream")
    async def office_stream() -> StreamingResponse:
        q = GLOBAL_OFFICE_HUB.subscribe()

        async def _events():
            try:
                import json

                yield f"data: {json.dumps(GLOBAL_OFFICE_HUB.snapshot(), ensure_ascii=False)}\n\n"
                while True:
                    try:
                        msg = await asyncio.get_running_loop().run_in_executor(None, lambda: q.get(timeout=15.0))
                        yield f"data: {msg}\n\n"
                    except queue.Empty:
                        yield ": keepalive\n\n"
            finally:
                GLOBAL_OFFICE_HUB.unsubscribe(q)

        return StreamingResponse(_events(), media_type="text/event-stream")

    @app.post("/api/meetings/start")
    def start_meeting(req: StartMeetingRequest) -> dict[str, Any]:
        if state["running"]:
            raise HTTPException(status_code=409, detail="Agents are currently busy in a meeting or production run.")
        _start_meeting_bg(count=req.count, step_delay=max(0.0, min(3.0, req.step_delay)))
        return {"accepted": True, "message": "Morning idea roundtable started."}

    @app.get("/api/pitches")
    def list_pitches(limit: int = 20) -> dict[str, Any]:
        director = get_director()
        return {"batches": director.store.list_pitch_batches(limit=limit)}

    @app.get("/api/pitches/{batch_id}")
    def get_pitch(batch_id: str) -> dict[str, Any]:
        director = get_director()
        batch = director.store.get_pitch_batch(batch_id)
        if not batch:
            raise HTTPException(status_code=404, detail="Pitch batch not found")
        return batch

    @app.post("/api/pitches/{batch_id}/select")
    def select_pitches(batch_id: str, req: SelectPitchesRequest) -> dict[str, Any]:
        if not req.pitch_ids:
            raise HTTPException(status_code=400, detail="Select at least one pitch_id.")
        if not lock.acquire(blocking=False):
            raise HTTPException(status_code=409, detail="Agents are currently busy.")
        state["running"] = True
        state["last_error"] = None

        def _worker() -> None:
            try:
                director = get_director()
                jobs = director.produce_selected_pitches(
                    batch_id=batch_id,
                    pitch_ids=req.pitch_ids,
                    dry_run=req.dry_run,
                    privacy_status=req.privacy_status,
                )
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
        }

    @app.post("/api/config")
    def update_config(req: ConfigUpdateRequest) -> dict[str, Any]:
        cfg = load_channel_config()
        if req.channel_name is not None:
            cfg.channel_name = req.channel_name.strip() or cfg.channel_name
        if req.channel_handle is not None:
            cfg.channel_handle = req.channel_handle.strip() or cfg.channel_handle
        if req.niche is not None:
            cfg.niche = req.niche.strip() or cfg.niche
        if req.target_audience is not None:
            cfg.target_audience = req.target_audience.strip() or cfg.target_audience
        if req.tone is not None:
            cfg.tone = req.tone.strip() or cfg.tone
        if req.cta_style is not None:
            cfg.cta_style = req.cta_style.strip() or cfg.cta_style
        if req.timezone is not None:
            cfg.schedule.timezone = req.timezone.strip() or cfg.schedule.timezone
        if req.shorts_per_day is not None:
            cfg.schedule.shorts_per_day = max(1, min(6, int(req.shorts_per_day)))
        if req.morning_pitch_time is not None and ":" in req.morning_pitch_time:
            cfg.schedule.morning_pitch_time = req.morning_pitch_time.strip()[:5]
        if req.pitches_per_morning is not None:
            cfg.schedule.pitches_per_morning = max(2, min(8, int(req.pitches_per_morning)))
        if req.auto_morning_meeting is not None:
            cfg.schedule.auto_morning_meeting = bool(req.auto_morning_meeting)
        save_channel_config(cfg)
        return {"ok": True, "config": get_config()}

    @app.get("/api/ideas")
    def ideas(count: int = 5) -> dict[str, Any]:
        director = get_director()
        items = director.brainstorm(count=max(1, min(10, count)))
        return {"ideas": [vars(i) for i in items]}

    @app.post("/api/run")
    def trigger_run(req: CreateShortRequest) -> dict[str, Any]:
        if not lock.acquire(blocking=False):
            raise HTTPException(status_code=409, detail="Agent group is already running.")
        state["running"] = True
        state["last_error"] = None

        def _worker() -> None:
            try:
                director = get_director()
                job = director.create_short(
                    topic=req.topic,
                    dry_run=req.dry_run,
                    privacy_status=req.privacy_status,
                )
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
    def get_job(job_id: str) -> dict[str, Any]:
        director = get_director()
        data = director.store.get_job(job_id)
        if not data:
            raise HTTPException(status_code=404, detail="Job not found")
        return data

    @app.post("/api/jobs/{job_id}/status/{new_status}")
    def set_job_status(job_id: str, new_status: str) -> dict[str, Any]:
        if new_status not in ("approved", "rejected", "awaiting_approval"):
            raise HTTPException(status_code=400, detail="Unsupported status")
        director = get_director()
        updated = director.store.update_job_status(job_id, new_status)
        if not updated:
            raise HTTPException(status_code=404, detail="Job not found")
        return {"ok": True, "status": new_status}

    @app.get("/api/media/{job_id}/{filename}")
    def get_media(job_id: str, filename: str) -> FileResponse:
        allowed = {"short.mp4", "thumbnail.png", "captions.srt", "metadata.json", "post_checklist.md"}
        if filename not in allowed:
            raise HTTPException(status_code=400, detail="File not allowed")
        director = get_director()
        data = director.store.get_job(job_id)
        if not data:
            raise HTTPException(status_code=404, detail="Job not found")
        path = Path(data["output_dir"]) / filename
        if not path.exists():
            raise HTTPException(status_code=404, detail="Asset not found")
        return FileResponse(str(path))

    @app.get("/", response_class=HTMLResponse)
    def index() -> HTMLResponse:
        return HTMLResponse(OFFICE_HTML)

    return app
