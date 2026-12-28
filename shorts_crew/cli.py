from __future__ import annotations

import argparse
import json
import sys

from .models import AgentEvent
from .orchestrator import AgentGroupDirector
from .scheduler import run_scheduler


def _print_event(event: AgentEvent) -> None:
    icon = {"started": "…", "completed": "✓", "warning": "!", "failed": "✕", "skipped": "-"}.get(event.status, "•")
    if event.status == "started":
        print(f"  [{icon}] {event.agent_name} ({event.stage})…")
    else:
        print(f"  [{icon}] {event.agent_name} [{event.duration_ms}ms]: {event.summary}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="shorts-crew",
        description="Multi-agent AI system with daily 07:30 AM pitch meetings and a live Virtual Office for YouTube Shorts.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("agents", help="Show the specialized agent group roster.")
    sub.add_parser("status", help="Show system readiness, active providers, and channel stats.")

    p_ideas = sub.add_parser("ideas", help="Run TrendScoutAgent to brainstorm fresh Shorts ideas.")
    p_ideas.add_argument("--count", type=int, default=5)

    p_meeting = sub.add_parser("meeting", help="Run the 07:30 AM multi-agent idea roundtable and submit pitches.")
    p_meeting.add_argument("--count", type=int, default=None, help="Number of cases to pitch.")

    p_pitches = sub.add_parser("pitches", help="List morning pitch batches waiting for your selection.")
    p_pitches.add_argument("--limit", type=int, default=10)

    p_select = sub.add_parser("select", help="Select approved case(s) from a pitch batch and launch production.")
    p_select.add_argument("batch_id")
    p_select.add_argument("pitch_ids", nargs="+", help="One or more pitch IDs (e.g. case_01 case_02).")
    p_select.add_argument("--publish", action="store_true", help="Attempt real YouTube upload.")
    p_select.add_argument("--privacy", choices=["private", "unlisted", "public"], default=None)

    p_run = sub.add_parser("run", help="Run the full 8-agent crew directly to produce one YouTube Short.")
    p_run.add_argument("--topic", type=str, default=None, help="Optional topic override.")
    p_run.add_argument("--publish", action="store_true", help="Attempt real YouTube upload instead of dry-run export.")
    p_run.add_argument("--privacy", choices=["private", "unlisted", "public"], default=None)
    p_run.add_argument("--schedule-at", type=str, default=None, help="UTC ISO timestamp for scheduled upload.")

    p_batch = sub.add_parser("batch", help="Produce multiple Shorts in one batch run.")
    p_batch.add_argument("--count", type=int, default=3)
    p_batch.add_argument("--publish", action="store_true")

    p_list = sub.add_parser("list", help="List recent generated Shorts jobs.")
    p_list.add_argument("--limit", type=int, default=20)

    p_inspect = sub.add_parser("inspect", help="Show full JSON details of a job.")
    p_inspect.add_argument("job_id")

    p_approve = sub.add_parser("approve", help="Approve a Short for publishing.")
    p_approve.add_argument("job_id")

    p_drive = sub.add_parser("export-drive", help="Package and export an approved Short to Google Drive.")
    p_drive.add_argument("job_id")
    p_drive.add_argument("--folder-id", default="", help="Override Google Drive target folder ID.")

    p_reject = sub.add_parser("reject", help="Reject a Short.")
    p_reject.add_argument("job_id")

    p_analytics = sub.add_parser("analytics", help="Sync YouTube channel stats (requires OAuth).")
    p_analytics.add_argument("--max-videos", type=int, default=10)

    p_sched = sub.add_parser("schedule", help="Run daily 07:30 AM roundtable scheduler.")
    p_sched.add_argument("--publish", action="store_true")

    for cmd_name in ("dashboard", "office"):
        p_dash = sub.add_parser(cmd_name, help="Launch the real-time Virtual AI Agents Office web UI.")
        p_dash.add_argument("--host", default="127.0.0.1")
        p_dash.add_argument("--port", type=int, default=8080)

    args = parser.parse_args(argv)
    director = AgentGroupDirector()

    if args.command == "agents":
        print(f"Shorts Crew — {len(director.roster())} Specialized Agents\n")
        for idx, agent in enumerate(director.roster(), start=1):
            print(f"{idx}. {agent['name']} ({agent['role']})")
            print(f"   Stage: {agent['stage']} | {agent['description']}\n")
        return 0

    if args.command == "status":
        print(json.dumps(director.health_summary(), indent=2))
        return 0

    if args.command == "ideas":
        ideas = director.brainstorm(count=args.count)
        for idx, idea in enumerate(ideas, start=1):
            print(f"{idx}. [{idea.viral_score:.0f}/100] {idea.title}")
            print(f"   Pillar: {idea.pillar} | Source: {idea.source}")
            print(f"   Hook: {idea.hook_idea}\n")
        return 0

    if args.command == "meeting":
        batch = director.hold_morning_meeting(count=args.count)
        print(f"=== Roundtable Complete: {batch['batch_id']} ({batch['scheduled_for']}) ===\n")
        for m in batch["discussion"]:
            print(f"  [{m['agent_id']}] {m['message']}")
        print("\n=== Submitted Cases (Awaiting Your Selection) ===")
        for p in batch["pitches"]:
            rec = " ★ RECOMMENDED" if p["recommended"] else ""
            coords = p.get("metadata", {}).get("coordinates_label", "")
            print(f"  {p['pitch_id']} | Consensus {p['consensus_score']}/100{rec} | {p['title']}" + (f" ({coords})" if coords else ""))
        print(f"\nSelect case(s) to produce:\n  python3 -m shorts_crew.cli select {batch['batch_id']} case_01")
        return 0

    if args.command == "pitches":
        batches = director.store.list_pitch_batches(limit=args.limit)
        if not batches:
            print("No morning pitch batches yet. Run `python3 -m shorts_crew.cli meeting`.")
            return 0
        for b in batches:
            print(f"{b['batch_id']} | {b['scheduled_for']} | status={b['status']} | {len(b['pitches'])} cases")
            for p in b["pitches"]:
                print(f"   - {p['pitch_id']} ({p['consensus_score']}/100): {p['title']}")
        return 0

    if args.command == "select":
        jobs = director.produce_selected_pitches(
            batch_id=args.batch_id,
            pitch_ids=args.pitch_ids,
            dry_run=not args.publish,
            privacy_status=args.privacy,
            event_callback=_print_event,
        )
        print(f"\n=== Produced {len(jobs)} Selected Short(s) ===")
        for j in jobs:
            print(f"  {j.job_id} | QA={j.qa.total_score if j.qa else 'N/A'}/100 | {j.output_dir}")
        return 0

    if args.command == "run":
        print(f"Starting Shorts Crew for '{director.config.channel_name}'…")
        job = director.create_short(
            topic=args.topic,
            dry_run=not args.publish,
            privacy_status=args.privacy,
            scheduled_publish_at=args.schedule_at,
            event_callback=_print_event,
        )
        print("\n=== DONE ===")
        print(f"Job ID:    {job.job_id}")
        print(f"Status:    {job.status}")
        print(f"Title:     {job.seo.primary_title if job.seo else 'N/A'}")
        print(f"QA Score:  {job.qa.total_score if job.qa else 'N/A'}/100")
        print(f"Output:    {job.output_dir}")
        if job.publish and job.publish.video_url:
            print(f"YouTube:   {job.publish.video_url}")
        return 0

    if args.command == "batch":
        for i in range(1, max(1, args.count) + 1):
            print(f"\n--- Batch {i}/{args.count} ---")
            job = director.create_short(dry_run=not args.publish, event_callback=_print_event)
            print(f"Completed {job.job_id} | QA={job.qa.total_score if job.qa else 'N/A'} | {job.output_dir}")
        return 0

    if args.command == "list":
        jobs = director.store.list_jobs(limit=args.limit)
        if not jobs:
            print("No Shorts jobs yet. Run `python3 -m shorts_crew.cli run` to create one.")
            return 0
        for j in jobs:
            print(
                f"{j['job_id']} | {j['status']:18s} | QA={str(j['qa_score'] or '-'):>3s} | "
                f"{j['primary_title'] or j['topic_title'] or 'Untitled'}"
            )
        return 0

    if args.command == "inspect":
        data = director.store.get_job(args.job_id)
        if not data:
            print(f"Job not found: {args.job_id}", file=sys.stderr)
            return 1
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0

    if args.command == "approve":
        updated = director.store.update_job_status(args.job_id, "approved")
        print("Approved." if updated else f"Job not found: {args.job_id}")
        return 0 if updated else 1

    if args.command == "export-drive":
        from .gdrive_export import export_job_to_drive

        data = director.store.get_job(args.job_id)
        if not data:
            print(f"Job not found: {args.job_id}", file=sys.stderr)
            return 1
        title = ((data.get("seo") or {}).get("primary_title") or (data.get("topic") or {}).get("title") or args.job_id)
        folder_id = args.folder_id or director.env.gdrive_folder_id or director.config.publishing.gdrive_folder_id
        res = export_job_to_drive(
            out_dir=Path(data["output_dir"]),
            job_id=args.job_id,
            title=str(title),
            folder_id=folder_id,
            env=director.env,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res.get("ok") else 1

    if args.command == "reject":
        updated = director.store.update_job_status(args.job_id, "rejected")
        print("Rejected." if updated else f"Job not found: {args.job_id}")
        return 0 if updated else 1

    if args.command == "analytics":
        snaps = director.sync_analytics(max_videos=args.max_videos)
        if not snaps:
            print("No analytics synced (configure YouTube OAuth in secrets/client_secret.json to pull live stats).")
            return 0
        for s in snaps:
            print(f"{s['video_id']} | views={s['views']} likes={s['likes']} comments={s['comments']} | {s['title']}")
        return 0

    if args.command == "schedule":
        run_scheduler(director, dry_run=not args.publish)
        return 0

    if args.command in ("dashboard", "office"):
        import uvicorn  # type: ignore

        from .dashboard import create_app

        print(f"Starting ZoomedSecrets Live AI Agents Office on http://{args.host}:{args.port}")
        uvicorn.run(create_app(), host=args.host, port=args.port)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
