from .base import AgentContext, BaseAgent
from .growth_seo import GrowthSEOAgent
from .publisher import PublisherAgent
from .quality_reviewer import QualityReviewAgent
from .scriptwriter import ScriptwriterAgent
from .trend_scout import TrendScoutAgent
from .video_editor import VideoEditorAgent
from .visual_producer import VisualProducerAgent
from .voiceover import VoiceoverAgent

AGENT_ROSTER = [
    {
        "id": "trend_scout",
        "name": "TrendScoutAgent",
        "role": "Trend & Idea Researcher",
        "stage": "ideation",
        "description": "Scans niche trends (Google Trends RSS + LLM ideation), scores viral potential, and avoids duplicate topics.",
    },
    {
        "id": "scriptwriter",
        "name": "ScriptwriterAgent",
        "role": "Hook & Script Writer",
        "stage": "scripting",
        "description": "Writes high-retention 25-55s Shorts scripts with a 0-3s hook, visual scene beats, and loopable CTA.",
    },
    {
        "id": "growth_seo",
        "name": "GrowthSEOAgent",
        "role": "SEO & Growth Strategist",
        "stage": "growth_seo",
        "description": "Crafts click-worthy titles, A/B hooks, tags, hashtags, pinned comment prompt, and optimal posting window.",
    },
    {
        "id": "voiceover",
        "name": "VoiceoverAgent",
        "role": "Narration & Timing Producer",
        "stage": "voiceover",
        "description": "Generates voiceover audio (edge-tts, OpenAI TTS, espeak-ng, or fallback WAV) with caption word timings.",
    },
    {
        "id": "visual_producer",
        "name": "VisualProducerAgent",
        "role": "Visual & B-Roll Designer",
        "stage": "visuals",
        "description": "Fetches vertical 9:16 Pexels media or designs branded 1080x1920 motion-ready scene cards.",
    },
    {
        "id": "video_editor",
        "name": "VideoEditorAgent",
        "role": "Editor & Caption Specialist",
        "stage": "editing",
        "description": "Composites vertical 1080x1920 MP4 with Ken Burns zoom, bold ASS burned captions, audio mix, and cover frame.",
    },
    {
        "id": "quality_reviewer",
        "name": "QualityReviewAgent",
        "role": "QA & Policy Gatekeeper",
        "stage": "qa_review",
        "description": "Scores duration, aspect ratio, audio, hook punch, caption coverage, and uniqueness before publishing.",
    },
    {
        "id": "publisher",
        "name": "PublisherAgent",
        "role": "YouTube Publisher & Analyst",
        "stage": "publishing",
        "description": "Uploads via YouTube Data API v3 (private/unlisted/scheduled) or exports a ready-to-post package + analytics.",
    },
]

__all__ = [
    "AGENT_ROSTER",
    "AgentContext",
    "BaseAgent",
    "TrendScoutAgent",
    "ScriptwriterAgent",
    "GrowthSEOAgent",
    "VoiceoverAgent",
    "VisualProducerAgent",
    "VideoEditorAgent",
    "QualityReviewAgent",
    "PublisherAgent",
]
