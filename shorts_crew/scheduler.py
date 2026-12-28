from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .orchestrator import AgentGroupDirector


def run_scheduler(
    director: AgentGroupDirector,
    dry_run: bool = True,
    max_runs: int | None = None,
    poll_seconds: int = 25,
) -> None:
    """Runs the daily 07:30 AM (Asia/Colombo) agent idea roundtable and submits pitches for Boss approval."""
    tz_name = director.config.schedule.timezone
    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        tz = timezone.utc
        tz_name = "UTC"

    pitch_time = (director.config.schedule.morning_pitch_time or "07:30").strip()
    try:
        target_hour, target_min = [int(p) for p in pitch_time.split(":")[:2]]
    except ValueError:
        target_hour, target_min = 7, 30

    print(
        f"[Scheduler] Active for '{director.config.channel_name}' | "
        f"Daily Roundtable at {target_hour:02d}:{target_min:02d} {tz_name} | "
        f"Wait for Boss selection before production"
    )

    runs_done = 0
    fired_dates: set[str] = set()
    try:
        while max_runs is None or runs_done < max_runs:
            now = datetime.now(tz)
            day_key = now.strftime("%Y-%m-%d")
            if now.hour == target_hour and now.minute == target_min and day_key not in fired_dates:
                fired_dates.add(day_key)
                print(f"\n[Scheduler] Triggering {pitch_time} {tz_name} Idea Meeting...")
                batch = director.hold_morning_meeting()
                print(
                    f"[Scheduler] Submitted {len(batch['pitches'])} cases in batch {batch['batch_id']} "
                    f"(status={batch['status']}). Run `shorts-crew pitches` or open the Live Office to select!"
                )
                runs_done += 1
            else:
                next_run = _next_daily_time(now, target_hour, target_min)
                wait_min = int((next_run - now).total_seconds() // 60)
                print(
                    f"\r[Scheduler] Next morning roundtable at {next_run.strftime('%Y-%m-%d %H:%M')} {tz_name} "
                    f"(~{wait_min}m away)   ",
                    end="",
                    flush=True,
                )
            time.sleep(poll_seconds)
    except KeyboardInterrupt:
        print("\n[Scheduler] Stopped.")


def _next_daily_time(now_local: datetime, hour: int, minute: int) -> datetime:
    cand = datetime(now_local.year, now_local.month, now_local.day, hour, minute, 0, tzinfo=now_local.tzinfo)
    if cand <= now_local:
        cand += timedelta(days=1)
    return cand
