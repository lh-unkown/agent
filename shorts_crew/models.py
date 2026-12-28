from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@dataclass
class TopicIdea:
    title: str
    angle: str
    pillar: str
    hook_idea: str
    viral_score: float = 0.0
    source: str = "template"
    keywords: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class SceneBeat:
    index: int
    label: str
    narration: str
    on_screen_text: str
    visual_query: str
    duration_hint: float = 6.0


@dataclass
class ShortScript:
    topic: str
    hook: str
    scenes: list[SceneBeat]
    loop_cta: str
    full_narration: str
    estimated_seconds: float
    word_count: int
    provider: str = "template"


@dataclass
class SEOPackage:
    primary_title: str
    alternate_titles: list[str]
    hook_variants: list[str]
    description: str
    tags: list[str]
    hashtags: list[str]
    pinned_comment: str
    recommended_publish_at: str
    best_posting_window_local: str
    provider: str = "template"


@dataclass
class WordTiming:
    word: str
    start: float
    end: float


@dataclass
class VoiceAsset:
    audio_path: str
    duration_seconds: float
    provider: str
    voice_name: str
    word_timings: list[WordTiming] = field(default_factory=list)


@dataclass
class VisualAsset:
    scene_index: int
    image_path: str
    source: str
    width: int
    height: int
    query: str
    duration_seconds: float = 6.0


@dataclass
class RenderArtifact:
    video_path: str
    thumbnail_path: str
    captions_srt_path: str
    captions_ass_path: str
    duration_seconds: float
    width: int
    height: int
    fps: int
    has_audio: bool
    file_size_bytes: int
    burned_captions: bool


@dataclass
class QACheck:
    name: str
    passed: bool
    score: int
    max_score: int
    note: str


@dataclass
class QAReport:
    total_score: int
    passed: bool
    checks: list[QACheck]
    summary: str
    recommendations: list[str] = field(default_factory=list)


@dataclass
class PublishResult:
    status: str  # exported_ready_for_upload | uploaded_private | uploaded_unlisted | uploaded_public | scheduled | skipped_qa_failed | failed
    privacy_status: str
    output_dir: str
    checklist_path: str
    metadata_path: str
    video_id: str | None = None
    video_url: str | None = None
    scheduled_publish_at: str | None = None
    message: str = ""


@dataclass
class AgentEvent:
    agent_name: str
    stage: str
    status: str  # started | completed | warning | failed | skipped
    duration_ms: int
    summary: str
    details: dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=utc_now_iso)


@dataclass
class ShortJob:
    job_id: str
    status: str  # running | ready | awaiting_approval | approved | rejected | published | failed
    created_at: str
    updated_at: str
    output_dir: str
    channel_name: str
    niche: str
    requested_topic: str | None = None
    topic: TopicIdea | None = None
    script: ShortScript | None = None
    seo: SEOPackage | None = None
    voice: VoiceAsset | None = None
    visuals: list[VisualAsset] = field(default_factory=list)
    render: RenderArtifact | None = None
    qa: QAReport | None = None
    publish: PublishResult | None = None
    events: list[AgentEvent] = field(default_factory=list)
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
