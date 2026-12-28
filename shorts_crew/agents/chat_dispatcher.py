from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from typing import Any

from ..config import save_channel_config
from ..orchestrator import AgentGroupDirector


AGENT_ALIASES: dict[str, str] = {
    "scout": "TrendScoutAgent",
    "trend": "TrendScoutAgent",
    "trendscout": "TrendScoutAgent",
    "ideas": "TrendScoutAgent",
    "script": "ScriptwriterAgent",
    "writer": "ScriptwriterAgent",
    "scriptwriter": "ScriptwriterAgent",
    "hook": "ScriptwriterAgent",
    "seo": "GrowthSEOAgent",
    "growth": "GrowthSEOAgent",
    "growthseo": "GrowthSEOAgent",
    "title": "GrowthSEOAgent",
    "voice": "VoiceoverAgent",
    "voiceover": "VoiceoverAgent",
    "audio": "VoiceoverAgent",
    "tts": "VoiceoverAgent",
    "visual": "VisualProducerAgent",
    "visuals": "VisualProducerAgent",
    "satellite": "VisualProducerAgent",
    "map": "VisualProducerAgent",
    "editor": "VideoEditorAgent",
    "video": "VideoEditorAgent",
    "captions": "VideoEditorAgent",
    "ffmpeg": "VideoEditorAgent",
    "qa": "QualityReviewAgent",
    "review": "QualityReviewAgent",
    "quality": "QualityReviewAgent",
    "publish": "PublisherAgent",
    "publisher": "PublisherAgent",
    "youtube": "PublisherAgent",
    "upload": "PublisherAgent",
}


@dataclass
class ChatDispatchResult:
    target_agent: str
    intent: str  # question | task
    reply_text: str
    verdict: str
    action: str | None = None  # None | start_meeting | create_short | brainstorm | update_time
    action_payload: dict[str, Any] | None = None
    task: dict[str, Any] | None = None


def resolve_target_agent(message: str, explicit_target: str = "auto") -> str:
    """Resolve which specialist agent should handle the Boss message."""
    if explicit_target and explicit_target.lower() not in ("auto", "all", ""):
        clean = explicit_target.strip()
        if clean.endswith("Agent"):
            return clean
        return AGENT_ALIASES.get(clean.lower(), "TrendScoutAgent")

    # Check @mention anywhere in the message
    mention = re.search(r"@([a-zA-Z]+)", message)
    if mention:
        mapped = AGENT_ALIASES.get(mention.group(1).lower())
        if mapped:
            return mapped

    low = message.lower()
    if any(k in low for k in ("hook", "script", "story", "narration line", "opening", "rewrite")):
        return "ScriptwriterAgent"
    if any(k in low for k in ("seo", "title", "tag", "hashtag", "views", "growth", "ctr", "algorithm", "comment", "retention", "schedule", "time")):
        return "GrowthSEOAgent"
    if any(k in low for k in ("voice", "tts", "audio", "edge-tts", "narrator", "sound", "speak")):
        return "VoiceoverAgent"
    if any(k in low for k in ("satellite", "image", "visual", "photo", "pexels", "hud", "coordinate", "map", "zoom")):
        return "VisualProducerAgent"
    if any(k in low for k in ("ffmpeg", "mp4", "render", "caption", "subtitle", "edit", "video")):
        return "VideoEditorAgent"
    if any(k in low for k in ("qa", "quality", "score", "policy", "check", "error", "problem", "bug", "fail")):
        return "QualityReviewAgent"
    if any(k in low for k in ("upload", "publish", "youtube", "oauth", "private", "public", "analytics", "post")):
        return "PublisherAgent"
    return "TrendScoutAgent"


def detect_intent(message: str, explicit_mode: str = "auto") -> str:
    if explicit_mode in ("task", "question"):
        return explicit_mode
    low = message.lower().strip()
    if low.startswith(("task:", "assign:", "/task ", "todo:", "do:")):
        return "task"
    if "?" in low or low.startswith(("why ", "how ", "what ", "which ", "can you explain", "help")):
        return "question"
    action_verbs = (
        "make a short", "create a short", "create short", "produce ", "generate ",
        "run meeting", "start meeting", "start roundtable", "brainstorm", "find new",
        "find 3", "find 4", "find 5", "set meeting time", "change meeting time",
        "update meeting time", "change time", "set time", "prepare ", "draft ",
    )
    if any(v in low for v in action_verbs):
        return "task"
    return "question"


def handle_boss_message(
    director: AgentGroupDirector,
    message: str,
    explicit_target: str = "auto",
    explicit_mode: str = "auto",
) -> ChatDispatchResult:
    """Interpret Boss question or manual task assignment and produce an agent response (+ real action when matched)."""
    cleaned = message.strip()
    target = resolve_target_agent(cleaned, explicit_target)
    intent = detect_intent(cleaned, explicit_mode)
    low = cleaned.lower()

    # Strip leading task:/assign: prefix for cleaner task titles
    task_text = re.sub(r"^(?:task|assign|todo|do)\s*:\s*", "", cleaned, flags=re.IGNORECASE).strip()
    task_text = re.sub(r"^/task\s+", "", task_text, flags=re.IGNORECASE).strip()

    # 1. Check actionable commands first when intent == task
    if intent == "task":
        # A. Start morning roundtable meeting
        if any(k in low for k in ("run meeting", "start meeting", "roundtable", "morning pitch", "pitch meeting")):
            task = _record_task(director, "TrendScoutAgent", task_text or "Start 07:30 AM Roundtable", "in_progress", "Gathering agents in Meeting Room.")
            return ChatDispatchResult(
                target_agent="TrendScoutAgent",
                intent="task",
                reply_text="On it, Boss! Calling the team into the Meeting Room now to debate and submit fresh cases.",
                verdict="task_started",
                action="start_meeting",
                action_payload={"step_delay": 0.65},
                task=task,
            )

        # B. Update daily morning meeting time (e.g. "set meeting time to 08:00")
        time_match = re.search(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", cleaned)
        if time_match and any(k in low for k in ("time", "schedule", "meeting", "morning", "daily", "am", "pm")):
            new_time = f"{int(time_match.group(1)):02d}:{time_match.group(2)}"
            director.config.schedule.morning_pitch_time = new_time
            save_channel_config(director.config)
            task = _record_task(
                director,
                "GrowthSEOAgent",
                task_text,
                "done",
                f"Updated daily roundtable schedule to {new_time} {director.config.schedule.timezone}.",
            )
            return ChatDispatchResult(
                target_agent="GrowthSEOAgent",
                intent="task",
                reply_text=f"Done! Daily morning roundtable time updated to {new_time} ({director.config.schedule.timezone}).",
                verdict="task_done",
                action="update_time",
                action_payload={"morning_pitch_time": new_time},
                task=task,
            )

        # C. Brainstorm fresh Earth secret ideas immediately
        if any(k in low for k in ("find ", "brainstorm", "suggest ", "new idea", "new case", "more coordinate")):
            ideas = director.brainstorm(count=3)
            bullet_lines = []
            for idx, idea in enumerate(ideas, start=1):
                coords = idea.metadata.get("coordinates_label", "") if isinstance(idea.metadata, dict) else ""
                bullet_lines.append(
                    f"{idx}. {idea.title}" + (f" ({coords})" if coords else "") + f" — {idea.viral_score:.0f}/100"
                )
            summary = "Found 3 fresh cases:\n" + "\n".join(bullet_lines)
            task = _record_task(director, "TrendScoutAgent", task_text, "done", f"Returned {len(ideas)} fresh Earth mystery cases.")
            return ChatDispatchResult(
                target_agent="TrendScoutAgent",
                intent="task",
                reply_text=summary + "\nReply 'create short: <title>' to assign production!",
                verdict="task_done",
                task=task,
            )

        # D. Create/produce a Short about a requested topic
        create_match = re.search(
            r"(?:create|make|produce|generate|build)\s+(?:a\s+)?(?:youtube\s+)?short(?:\s+(?:about|on|for|:))?\s+(.+)",
            task_text,
            flags=re.IGNORECASE,
        )
        if create_match:
            topic = create_match.group(1).strip().strip('"').strip("'")
            if topic:
                task = _record_task(director, "ScriptwriterAgent", f"Create Short: {topic}", "in_progress", f"Dispatched 8-agent crew for '{topic}'.")
                return ChatDispatchResult(
                    target_agent="ScriptwriterAgent",
                    intent="task",
                    reply_text=f"Task accepted! Sending all 8 workers to Office Area to build '{topic}'. I'll update the Queue when finished.",
                    verdict="task_started",
                    action="create_short",
                    action_payload={"topic": topic},
                    task=task,
                )

        # E. Generic custom manual task assigned to the specialist agent
        task = _record_task(director, target, task_text, "in_progress", f"Assigned to {target}.")
        reply = _llm_or_template_task_ack(director, target, task_text)
        return ChatDispatchResult(
            target_agent=target,
            intent="task",
            reply_text=reply,
            verdict="task_assigned",
            task=task,
        )

    # 2. Question / Problem troubleshooting reply
    reply = _answer_question(director, target, cleaned)
    return ChatDispatchResult(
        target_agent=target,
        intent="question",
        reply_text=reply,
        verdict="reply",
    )


def _record_task(
    director: AgentGroupDirector,
    agent_id: str,
    instruction: str,
    status: str,
    result_summary: str,
) -> dict[str, Any]:
    task_id = f"task_{uuid.uuid4().hex[:8]}"
    task = director.store.save_manual_task(
        task_id=task_id,
        assigned_agent=agent_id,
        instruction=instruction[:280],
        status=status,
        result_summary=result_summary[:400],
    )
    director.office.assign_task_animation(
        agent_id,
        f"Task: {instruction[:38]}",
        status="done" if status == "done" else "working",
    )
    return task


def _llm_or_template_task_ack(director: AgentGroupDirector, agent_id: str, task_text: str) -> str:
    if director.llm.is_live():
        system_prompt = (
            f"You are {agent_id} at ZoomedSecrets HQ (a Google Earth mystery YouTube Shorts team). "
            "The Boss just assigned you a manual task. Return JSON with key 'reply' (1-2 short action-focused sentences confirming what you will do)."
        )
        data, _ = director.llm.generate_json(system_prompt, f"Task: {task_text}", temperature=0.6)
        if data and data.get("reply"):
            return str(data["reply"]).strip()
    role_short = agent_id.replace("Agent", "")
    return f"Got it, Boss! Logged this task under {role_short}: \"{task_text}\". Moving it to active work on the floor — mark it Done once reviewed."


def _answer_question(director: AgentGroupDirector, agent_id: str, question: str) -> str:
    stats = director.store.get_summary_stats()
    if director.llm.is_live():
        system_prompt = (
            f"You are {agent_id} on the ZoomedSecrets YouTube Shorts team (@ZoomedSecrets, mysterious Google Earth places). "
            "Answer the Boss's question or problem directly in 2-4 crisp, practical sentences. Return JSON only with key 'reply'."
        )
        user_prompt = (
            f"Channel: {director.config.channel_name} ({director.config.channel_handle})\n"
            f"Morning pitch time: {director.config.schedule.morning_pitch_time} {director.config.schedule.timezone}\n"
            f"Stats: {stats}\n"
            f"Question/problem: {question}"
        )
        data, _ = director.llm.generate_json(system_prompt, user_prompt, temperature=0.65)
        if data and data.get("reply"):
            return str(data["reply"]).strip()

    low = question.lower()
    if any(k in low for k in ("retention", "watch time", "drop", "hook")):
        return (
            "To fix early drop-off: start frame 1 directly on the zoomed satellite anomaly with a bold <=12-word hook "
            "(no intro greeting), add the GPS coordinates badge immediately, and keep each scene beat under 6 seconds."
        )
    if any(k in low for k in ("view", "grow", "viral", "algorithm", "comment", "ctr")):
        return (
            "Best growth lever for ZoomedSecrets: post Shorts consistently with curiosity titles under 55 chars, "
            "put the exact Google Earth coordinates in the pinned comment so viewers replay & comment, "
            "and test 2 hook variants on your top-scoring mystery cases."
        )
    if any(k in low for k in ("ffmpeg", "mp4", "render", "video")):
        return (
            "On the free cloud sandbox, FFmpeg isn't bundled so the cloud generates scripts, GPS satellite frames, "
            "captions (SRT/ASS), SEO, and QA checks. To encode final 1080x1920 MP4s with burned captions, "
            "run `python -m shorts_crew.cli select <batch_id> <case_id>` on your Windows PC where FFmpeg 9.1 is installed."
        )
    if any(k in low for k in ("voice", "tts", "audio", "sound")):
        return (
            "For cinematic human narration on ZoomedSecrets, install `edge-tts` (`pip install edge-tts`) "
            "and set `EDGE_TTS_VOICE=en-US-AndrewMultilingualNeural` in `.env` — it gives deep mystery-style delivery for free."
        )
    if any(k in low for k in ("drive", "export", "review", "bundle", "download")):
        from ..gdrive_export import get_drive_folder_url
        url = get_drive_folder_url(director.config.publishing.gdrive_folder_id)
        return (
            "Your videos wait in the Queue tab for mobile review before exporting. "
            "Open any Short to watch the animated preview + listen to narration audio, then tap "
            "'Approve & Export to Drive' to package or save it to ZoomedSecrets Exports "
            f"({url})."
        )
    if any(k in low for k in ("upload", "youtube", "oauth", "publish")):
        return (
            "To enable direct YouTube uploads, place your Google Cloud OAuth Desktop JSON at `secrets/client_secret.json`, "
            "install `google-api-python-client google-auth-oauthlib google-auth-httplib2`, and keep default privacy on `private` to review first."
        )
    if any(k in low for k in ("satellite", "coordinate", "map", "image")):
        return (
            "Satellite visuals pull live Esri World Imagery mosaics automatically when a case includes `lat/lon/zoom` metadata. "
            "If you want extra variety, add a free `PEXELS_API_KEY` in `.env` or add new coordinates inside `shorts_crew/secrets_catalog.py`."
        )
    if any(k in low for k in ("status", "error", "problem", "fail")):
        return (
            f"Current HQ snapshot: {stats['total_jobs']} job(s) built, {stats['pending_pitch_batches']} pitch batch(es) waiting at Boss Cabin, "
            f"LLM provider='{director.llm.active_provider}', next meeting={director.config.schedule.morning_pitch_time} {director.config.schedule.timezone}. "
            "Paste the exact error message here and I'll pinpoint the fix!"
        )
    role_short = agent_id.replace("Agent", "")
    return (
        f"[{role_short}] Received your message: \"{question}\". "
        "Tip: try tagging @Scout (ideas), @Script (hooks), @SEO (growth), @Editor (FFmpeg/captions), "
        "or start with 'task:' to assign me a manual task right away!"
    )
