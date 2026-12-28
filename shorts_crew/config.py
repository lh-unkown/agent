from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parent.parent


def load_dotenv(env_path: Path | None = None) -> None:
    """Minimal .env loader that populates os.environ without overriding existing vars."""
    path = env_path or (REPO_ROOT / ".env")
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass
class VideoConfig:
    width: int = 1080
    height: int = 1920
    fps: int = 30
    theme_primary: str = "#0F172A"
    theme_secondary: str = "#1E1B4B"
    accent_color: str = "#38BDF8"
    accent_secondary: str = "#F43F5E"
    text_color: str = "#F8FAFC"
    caption_highlight: str = "#FACC15"
    use_ken_burns: bool = True
    bg_music_volume: float = 0.10


@dataclass
class ScheduleConfig:
    timezone: str = "Asia/Colombo"
    preferred_hours_local: list[int] = field(default_factory=lambda: [12, 18, 21])
    shorts_per_day: int = 1
    morning_pitch_time: str = "07:30"
    pitches_per_morning: int = 4
    auto_morning_meeting: bool = True


@dataclass
class PublishingConfig:
    default_privacy: str = "private"
    require_qa_pass: bool = True
    min_qa_score: int = 70
    category_id: str = "28"
    made_for_kids: bool = False
    default_tags: list[str] = field(default_factory=lambda: ["shorts", "ai", "tech"])
    gdrive_folder_id: str = "1fW6vNvT1ENm8lplc4fPU_yrQzYKKkO-E"
    gdrive_auto_export: bool = False


@dataclass
class ChannelConfig:
    channel_name: str = "Daily AI & Tech Sparks"
    channel_handle: str = "@YourChannelHandle"
    niche: str = "AI tools, productivity hacks, and surprising tech facts"
    target_audience: str = "Creators, developers, and curious learners"
    language: str = "en"
    tone: str = "energetic, concise, curious, zero-fluff"
    cta_style: str = "Follow for one sharp tech insight every day."
    content_pillars: list[str] = field(default_factory=list)
    min_duration: int = 22
    ideal_duration: int = 38
    max_duration: int = 58
    video: VideoConfig = field(default_factory=VideoConfig)
    schedule: ScheduleConfig = field(default_factory=ScheduleConfig)
    publishing: PublishingConfig = field(default_factory=PublishingConfig)
    seed_topics: list[str] = field(default_factory=list)
    output_dir: Path = field(default_factory=lambda: REPO_ROOT / "output")
    db_path: Path = field(default_factory=lambda: REPO_ROOT / "state" / "shorts_crew.db")


@dataclass
class RuntimeEnv:
    llm_provider: str = "auto"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    voice_provider: str = "auto"
    edge_tts_voice: str = "en-US-AndrewMultilingualNeural"
    openai_tts_voice: str = "alloy"
    pexels_api_key: str = ""
    bg_music_path: str = ""
    youtube_client_secrets: str = "secrets/client_secret.json"
    youtube_token_path: str = "secrets/youtube_token.json"
    youtube_default_privacy: str = "private"
    youtube_category_id: str = "28"
    gdrive_token_path: str = "secrets/gdrive_token.json"
    gdrive_token_json: str = ""
    gdrive_folder_id: str = ""


def load_runtime_env() -> RuntimeEnv:
    load_dotenv()
    return RuntimeEnv(
        llm_provider=os.getenv("LLM_PROVIDER", "auto").strip().lower(),
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip(),
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        openai_base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip().rstrip("/"),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip(),
        ollama_host=os.getenv("OLLAMA_HOST", "http://localhost:11434").strip().rstrip("/"),
        ollama_model=os.getenv("OLLAMA_MODEL", "llama3.1:8b").strip(),
        voice_provider=os.getenv("VOICE_PROVIDER", "auto").strip().lower(),
        edge_tts_voice=os.getenv("EDGE_TTS_VOICE", "en-US-AndrewMultilingualNeural").strip(),
        openai_tts_voice=os.getenv("OPENAI_TTS_VOICE", "alloy").strip(),
        pexels_api_key=os.getenv("PEXELS_API_KEY", "").strip(),
        bg_music_path=os.getenv("BG_MUSIC_PATH", "").strip(),
        youtube_client_secrets=os.getenv("YOUTUBE_CLIENT_SECRETS", "secrets/client_secret.json").strip(),
        youtube_token_path=os.getenv("YOUTUBE_TOKEN_PATH", "secrets/youtube_token.json").strip(),
        youtube_default_privacy=os.getenv("YOUTUBE_DEFAULT_PRIVACY", "private").strip().lower(),
        youtube_category_id=os.getenv("YOUTUBE_CATEGORY_ID", "28").strip(),
        gdrive_token_path=os.getenv("GDRIVE_TOKEN_PATH", "secrets/gdrive_token.json").strip(),
        gdrive_token_json=os.getenv("GOOGLE_DRIVE_TOKEN_JSON", "").strip(),
        gdrive_folder_id=os.getenv("GOOGLE_DRIVE_FOLDER_ID", "").strip(),
    )


def load_channel_config(config_path: Path | str | None = None) -> ChannelConfig:
    path = Path(config_path) if config_path else (REPO_ROOT / "config" / "channel.json")
    raw: dict[str, Any] = {}
    if path.exists():
        raw = json.loads(path.read_text(encoding="utf-8"))

    dur = raw.get("target_duration_seconds", {})
    vid = raw.get("video", {})
    sch = raw.get("schedule", {})
    pub = raw.get("publishing", {})

    return ChannelConfig(
        channel_name=raw.get("channel_name", "Daily AI & Tech Sparks"),
        channel_handle=raw.get("channel_handle", "@YourChannelHandle"),
        niche=raw.get("niche", "AI tools, productivity hacks, and surprising tech facts"),
        target_audience=raw.get("target_audience", "Creators, developers, and curious learners"),
        language=raw.get("language", "en"),
        tone=raw.get("tone", "energetic, concise, curious, zero-fluff"),
        cta_style=raw.get("cta_style", "Follow for one sharp tech insight every day."),
        content_pillars=list(raw.get("content_pillars", [])),
        min_duration=int(dur.get("min", 22)),
        ideal_duration=int(dur.get("ideal", 38)),
        max_duration=int(dur.get("max", 58)),
        video=VideoConfig(
            width=int(vid.get("width", 1080)),
            height=int(vid.get("height", 1920)),
            fps=int(vid.get("fps", 30)),
            theme_primary=vid.get("theme_primary", "#0F172A"),
            theme_secondary=vid.get("theme_secondary", "#1E1B4B"),
            accent_color=vid.get("accent_color", "#38BDF8"),
            accent_secondary=vid.get("accent_secondary", "#F43F5E"),
            text_color=vid.get("text_color", "#F8FAFC"),
            caption_highlight=vid.get("caption_highlight", "#FACC15"),
            use_ken_burns=bool(vid.get("use_ken_burns", True)),
            bg_music_volume=float(vid.get("bg_music_volume", 0.10)),
        ),
        schedule=ScheduleConfig(
            timezone=sch.get("timezone", "Asia/Colombo"),
            preferred_hours_local=[int(h) for h in sch.get("preferred_hours_local", [12, 18, 21])],
            shorts_per_day=int(sch.get("shorts_per_day", 1)),
            morning_pitch_time=str(sch.get("morning_pitch_time", "07:30")),
            pitches_per_morning=int(sch.get("pitches_per_morning", 4)),
            auto_morning_meeting=bool(sch.get("auto_morning_meeting", True)),
        ),
        publishing=PublishingConfig(
            default_privacy=pub.get("default_privacy", "private"),
            require_qa_pass=bool(pub.get("require_qa_pass", True)),
            min_qa_score=int(pub.get("min_qa_score", 70)),
            category_id=str(pub.get("category_id", "28")),
            made_for_kids=bool(pub.get("made_for_kids", False)),
            default_tags=list(pub.get("default_tags", ["shorts", "ai", "tech"])),
            gdrive_folder_id=str(pub.get("gdrive_folder_id", "1fW6vNvT1ENm8lplc4fPU_yrQzYKKkO-E")).strip(),
            gdrive_auto_export=bool(pub.get("gdrive_auto_export", False)),
        ),
        seed_topics=list(raw.get("seed_topics", [])),
    )


def save_channel_config(cfg: ChannelConfig, config_path: Path | str | None = None) -> Path:
    path = Path(config_path) if config_path else (REPO_ROOT / "config" / "channel.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "channel_name": cfg.channel_name,
        "channel_handle": cfg.channel_handle,
        "niche": cfg.niche,
        "target_audience": cfg.target_audience,
        "language": cfg.language,
        "tone": cfg.tone,
        "cta_style": cfg.cta_style,
        "content_pillars": cfg.content_pillars,
        "target_duration_seconds": {
            "min": cfg.min_duration,
            "ideal": cfg.ideal_duration,
            "max": cfg.max_duration,
        },
        "video": {
            "width": cfg.video.width,
            "height": cfg.video.height,
            "fps": cfg.video.fps,
            "theme_primary": cfg.video.theme_primary,
            "theme_secondary": cfg.video.theme_secondary,
            "accent_color": cfg.video.accent_color,
            "accent_secondary": cfg.video.accent_secondary,
            "text_color": cfg.video.text_color,
            "caption_highlight": cfg.video.caption_highlight,
            "use_ken_burns": cfg.video.use_ken_burns,
            "bg_music_volume": cfg.video.bg_music_volume,
        },
        "schedule": {
            "timezone": cfg.schedule.timezone,
            "preferred_hours_local": cfg.schedule.preferred_hours_local,
            "shorts_per_day": cfg.schedule.shorts_per_day,
            "morning_pitch_time": cfg.schedule.morning_pitch_time,
            "pitches_per_morning": cfg.schedule.pitches_per_morning,
            "auto_morning_meeting": cfg.schedule.auto_morning_meeting,
        },
        "publishing": {
            "default_privacy": cfg.publishing.default_privacy,
            "require_qa_pass": cfg.publishing.require_qa_pass,
            "min_qa_score": cfg.publishing.min_qa_score,
            "category_id": cfg.publishing.category_id,
            "made_for_kids": cfg.publishing.made_for_kids,
            "default_tags": cfg.publishing.default_tags,
            "gdrive_folder_id": cfg.publishing.gdrive_folder_id,
            "gdrive_auto_export": cfg.publishing.gdrive_auto_export,
        },
        "seed_topics": cfg.seed_topics,
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path
