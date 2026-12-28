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


AGENT_PERSONAS: dict[str, str] = {
    "TrendScoutAgent": "You're Scout, the curious, energetic Google Earth mystery hunter on the ZoomedSecrets team. You love finding bizarre coordinates, hidden islands, and strange desert shapes. Talk casually like a sharp creative teammate.",
    "ScriptwriterAgent": "You're Script, the punchy storyteller who obsesses over the first 2 seconds of a YouTube Short. You speak concisely, suggest bold hooks, and keep energy high.",
    "GrowthSEOAgent": "You're SEO, the calm, data-minded strategist focused on titles, retention, CTR, pinned comments, and posting times. Give practical opinions without corporate buzzwords.",
    "VoiceoverAgent": "You're Voice, the audio director who cares about pacing, dramatic pauses, and deep narration tone. Friendly and creative.",
    "VisualProducerAgent": "You're Visuals, the satellite imagery specialist obsessed with crisp Esri zooms, HUD reticles, and thumb-stopping cover frames.",
    "VideoEditorAgent": "You're Editor, the detail-loving video cutter who handles Ken Burns zooms, captions, FFmpeg encoding, and mobile previews.",
    "QualityReviewAgent": "You're QA, the honest second pair of eyes who spots weak hooks, blurry frames, or slow beats and speaks kindly but directly.",
    "PublisherAgent": "You're Publish, the organized release manager tracking Google Drive reviews, exports, privacy settings, and YouTube upload schedules.",
}


def _normalize_stretched(text: str) -> str:
    """Collapse repeated letters so 'hiii'/'heyy'/'hellooo' match cleanly."""
    return re.sub(r"(.)\1{2,}", r"\1\1", text.lower()).strip()


def _is_casual_chat(message: str) -> bool:
    low = re.sub(r"[^a-z0-9\s']", " ", _normalize_stretched(message)).strip()
    # Collapse double i/y/o/e on short single greetings like "hii", "heyy", "helloo"
    squashed = re.sub(r"(.)\1+", r"\1", low)
    if not low or len(low.split()) > 10:
        return False
    casual_phrases = (
        "hi", "hello", "hey", "yo", "sup", "good morning", "good afternoon",
        "good evening", "gm", "whats up", "what's up", "what up", "wassup",
        "wasup", "whats going on", "what's going on", "how are you", "how r u",
        "how is it going", "how's it going", "hows it going", "boys", "team",
        "crew", "guys", "any news", "thanks", "thank you", "thx", "cool",
        "nice", "awesome", "great", "good job", "well done", "ok", "okay",
        "bye", "see you", "gn", "good night", "bro", "mates", "who is here",
        "anyone here", "are you there",
    )
    if low in casual_phrases or squashed in casual_phrases:
        return True
    words = set(low.split()) | set(squashed.split())
    if words & {"hi", "helo", "hello", "hey", "yo", "gm", "morning", "thanks", "thx", "sup", "wasup", "wassup"}:
        if not (words & {"task", "create", "make", "find", "run", "build", "fix", "audit", "set", "export", "upload", "idea", "ideas", "short", "video", "case", "cases"}):
            return True
    if any(p in low for p in ("whats going on", "what's going on", "whats up", "what's up", "how are you", "how's everyone", "what are you doing", "what you doing", "how you doing")):
        return True
    return False


def detect_intent(message: str, explicit_mode: str = "auto") -> str:
    low = message.lower().strip()
    if low.startswith(("task:", "assign:", "/task ", "todo:", "do:")):
        return "task"
    # Never turn a casual greeting like "Hii" or "Whats going on boys" into a task
    if _is_casual_chat(message):
        return "question"
    if explicit_mode in ("task", "question"):
        return explicit_mode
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
    recent_messages: list[dict[str, Any]] | None = None,
) -> ChatDispatchResult:
    """Interpret Boss question or manual task assignment and produce a human-like agent response (+ real action when matched)."""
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

    # 2. Question / conversation / problem reply (with recent chat memory)
    reply = _answer_question(director, target, cleaned, recent_messages=recent_messages)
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
        persona = AGENT_PERSONAS.get(agent_id, f"You are {agent_id} at ZoomedSecrets HQ.")
        system_prompt = (
            f"{persona}\n"
            "The Boss just assigned you a task. Reply naturally in 1-2 short, friendly sentences like a real teammate taking ownership. No JSON, no quotes around the task unless natural."
        )
        text, _ = director.llm.generate_chat(system_prompt, [{"role": "user", "content": f"Task: {task_text}"}], temperature=0.8)
        if text:
            return text
    role_short = agent_id.replace("Agent", "")
    return f"On it, Boss! I've got \"{task_text}\" on my desk now — I'll mark it in progress and you can tap Done once you're happy with it. — {role_short}"


def _build_chat_history(recent_messages: list[dict[str, Any]] | None, current_message: str) -> list[dict[str, str]]:
    turns: list[dict[str, str]] = []
    for m in (recent_messages or [])[-12:]:
        body = str(m.get("message", "")).strip()
        if not body:
            continue
        is_boss = m.get("sender_role") == "boss" or m.get("agent_id") == "Boss"
        speaker = "Boss" if is_boss else str(m.get("agent_id", "Agent")).replace("Agent", "")
        turns.append({
            "role": "user" if is_boss else "assistant",
            "content": body if is_boss else f"[{speaker}]: {body}",
        })
    if not turns or turns[-1].get("content") != current_message:
        turns.append({"role": "user", "content": current_message})
    return turns


def _pick_non_repeating(options: list[str], recent_messages: list[dict[str, Any]] | None) -> str:
    import random

    last_agent_texts = {
        str(m.get("message", "")).strip()
        for m in (recent_messages or [])[-6:]
        if m.get("sender_role") != "boss" and m.get("agent_id") != "Boss"
    }
    fresh = [o for o in options if o.strip() not in last_agent_texts]
    return random.choice(fresh or options)


def _answer_question(
    director: AgentGroupDirector,
    agent_id: str,
    question: str,
    recent_messages: list[dict[str, Any]] | None = None,
) -> str:
    stats = director.store.get_summary_stats()
    role_short = agent_id.replace("Agent", "")

    if director.llm.is_live():
        persona = AGENT_PERSONAS.get(agent_id, f"You are {role_short} on the ZoomedSecrets YouTube Shorts team.")
        system_prompt = (
            f"{persona}\n"
            f"Channel: {director.config.channel_name} ({director.config.channel_handle}) — {director.config.niche}.\n"
            f"Morning pitch roundtable: {director.config.schedule.morning_pitch_time} ({director.config.schedule.timezone}).\n"
            f"Live HQ stats: {stats['total_jobs']} Short(s) built, {stats['pending_pitch_batches']} pitch batch(es) waiting for Boss review.\n"
            "Rules:\n"
            "- Sound genuinely human, warm, sharp, and natural — like a real creative teammate texting in a studio group chat.\n"
            "- Never repeat previous replies word-for-word, never echo back the user's message robotically, and never use bracketed tags like [TrendScout].\n"
            "- Remember earlier messages in the conversation and build on them.\n"
            "- Keep replies concise and readable on a phone (2-5 short sentences or quick bullets).\n"
            "- If the Boss asks for ideas, pitch 2-3 specific mysterious Google Earth places with quick viral hook angles!"
        )
        history = _build_chat_history(recent_messages, question)
        text, _ = director.llm.generate_chat(system_prompt, history, temperature=0.9)
        if text:
            return text

    # ---- Smart non-repeating offline fallback (used only when no LLM API key is configured) ----
    low = question.lower()
    clean_low = re.sub(r"[^a-z0-9\s']", " ", _normalize_stretched(low)).strip()

    # Actually brainstorm real cases when asked for new ideas!
    if any(k in low for k in ("new idea", "any idea", "give me idea", "more idea", "suggest", "topic", "next short", "next video", "what should we make", "what to make", "fresh case", "mystery place")):
        ideas = director.brainstorm(count=3)
        lines = []
        for i, idea in enumerate(ideas, start=1):
            coords = idea.metadata.get("coordinates_label", "") if isinstance(idea.metadata, dict) else ""
            hook = f' — Hook: "{idea.hook_idea}"' if idea.hook_idea else ""
            lines.append(f"{i}. {idea.title}" + (f" ({coords})" if coords else "") + hook)
        intro = _pick_non_repeating(
            [
                "Just pulled 3 wild places straight off the map for you, Boss:",
                "Here are 3 fresh Google Earth mysteries I'd shoot next:",
                "Ooh good timing — check these 3 high-curiosity coordinates:",
            ],
            recent_messages,
        )
        return intro + "\n" + "\n".join(lines) + "\n\nWhich one catches your eye? Tell me `create short: <title>` and we'll get moving."

    if any(k in clean_low for k in ("thanks", "thank you", "thx", "awesome", "great", "good job", "well done", "nice")):
        return _pick_non_repeating(
            [
                "Anytime, Boss! Always got your back.",
                "Happy to help! Just yell when you want the next batch of ideas.",
                "Appreciate that, Boss — ready whenever you are!",
            ],
            recent_messages,
        )
    if any(k in clean_low for k in ("bye", "see you", "good night", "gn")):
        return f"Night, Boss! We'll keep HQ warm and see you at the {director.config.schedule.morning_pitch_time} pitch."
    if any(k in clean_low for k in ("whats going on", "what's going on", "whats up", "what's up", "what are you doing", "what you doing", "any news", "how is it going", "how's it going", "hows it going", "how you doing")):
        return _pick_non_repeating(
            [
                f"Quiet moment at HQ, Boss — grabbing tea and scanning satellite tiles. {stats['total_jobs']} Short(s) built so far, {stats['pending_pitch_batches']} batch(es) waiting in Pitches. What's the plan today?",
                f"All good here! Script's polishing hooks, Visuals is checking map zooms, and our next pitch meeting is {director.config.schedule.morning_pitch_time} ({director.config.schedule.timezone}). Want us to pull fresh cases?",
                f"Pretty chill right now — we're ready whenever you give the word. Got {stats['pending_pitch_batches']} pending pitch batch(es) and {stats['total_jobs']} finished job(s). Feeling like brainstorming?",
            ],
            recent_messages,
        )
    if _is_casual_chat(question):
        return _pick_non_repeating(
            [
                "Hey Boss! 👋 Good to hear from you — what are we working on today?",
                "Yo Boss! The crew's around. Need fresh Google Earth ideas or want to check on a video?",
                "Hey! Just hanging by the map desk. Got a mystery place in mind, or want me to pitch 3?",
                "Sup Boss! Ready to roll whenever you are.",
            ],
            recent_messages,
        )
    if any(k in low for k in ("retention", "watch time", "drop", "hook")):
        return (
            "Honestly the first 1.5 seconds make or break it. Open straight on the zoomed-in anomaly with zero greeting, "
            "flash the GPS coordinates immediately, and punch out a sharp ≤12-word hook so viewers stop scrolling."
        )
    if any(k in low for k in ("view", "grow", "viral", "algorithm", "comment", "ctr")):
        return (
            "For ZoomedSecrets, two things drive replays best: curiosity titles under 55 chars, and dropping the exact Google Earth "
            "coordinates in the pinned comment so people go look it up and come back to comment."
        )
    if any(k in low for k in ("ffmpeg", "mp4", "render", "video")):
        return (
            "The free cloud sandbox doesn't bundle FFmpeg, so it builds your animated preview.gif, voiceover, satellite frames, "
            "captions (SRT/ASS), SEO, and QA checks. For final 1080×1920 MP4 encoding, run `python -m shorts_crew.cli select <batch_id> <case_id>` on your Windows PC where FFmpeg 9.1 is installed."
        )
    if any(k in low for k in ("voice", "tts", "audio", "sound")):
        return (
            "If you want that deep cinematic mystery voice for free, install `edge-tts` (`pip install edge-tts`) "
            "and use `EDGE_TTS_VOICE=en-US-AndrewMultilingualNeural` — sounds way better than default robotic voices."
        )
    if any(k in low for k in ("drive", "export", "review", "bundle", "download")):
        from ..gdrive_export import get_drive_folder_url
        url = get_drive_folder_url(director.config.publishing.gdrive_folder_id)
        return (
            "Everything waits in the Queue tab so you can watch the preview and listen to narration on your phone first. "
            f"Once it looks good, tap 'Approve & Export to Drive' to save it to ZoomedSecrets Exports ({url})."
        )
    if any(k in low for k in ("upload", "youtube", "oauth", "publish")):
        return (
            "Whenever you're ready for direct YouTube uploads, drop your OAuth Desktop JSON at `secrets/client_secret.json` "
            "and keep default privacy on `private` so nothing goes public before your review."
        )
    if any(k in low for k in ("satellite", "coordinate", "map", "image")):
        return (
            "We pull live Esri World Imagery mosaics automatically from each case's `lat/lon/zoom` metadata. "
            "You can add your own wild locations anytime in `shorts_crew/secrets_catalog.py`."
        )
    if any(k in low for k in ("status", "error", "problem", "fail")):
        return (
            f"Quick HQ check: {stats['total_jobs']} job(s) built, {stats['pending_pitch_batches']} pitch batch(es) waiting, "
            f"next meeting {director.config.schedule.morning_pitch_time} ({director.config.schedule.timezone}). "
            "If something threw an error, paste it here and we'll look together."
        )
    return _pick_non_repeating(
        [
            "I'm running in basic offline mode right now (no Gemini AI key connected on the cloud yet), so my freeform thinking is limited! Add a free Gemini API key to unlock real human-like conversations with all 8 of us — or ask me for 'new ideas', retention tips, or Drive help anytime.",
            "Right now we don't have a live AI brain (like Gemini) hooked up to this cloud server, so I can only handle specific stuff like pulling new Google Earth ideas, retention tips, or running tasks. Once a Gemini key is added, we can actually brainstorm freely like a real studio team!",
        ],
        recent_messages,
    )

