# Shorts Crew — Multi-Agent YouTube Shorts AI Group

A modular **8-agent AI crew** (coordinated by `AgentGroupDirector`) built to ideate, script, optimize for SEO/growth, narrate, design visuals, edit vertical 9:16 videos with animated captions, QA-check, and publish YouTube Shorts.

Works **immediately out of the box** in local export/dry-run mode (FFmpeg + Pillow + `espeak-ng`), and cleanly upgrades when you plug in **Gemini / OpenAI / Ollama**, **edge-tts**, **Pexels stock media**, and **YouTube Data API v3**.

---

## Your Agent Group

| # | Agent | Role | Output |
|---|---|---|---|
| 1 | `TrendScoutAgent` | Trend & Idea Researcher | Viral-scored unique topic idea (Google Trends RSS + LLM ideation + SQLite dedup) |
| 2 | `ScriptwriterAgent` | Hook & Script Writer | 30–55s high-retention script, 0–3s hook, scene beats, loopable CTA |
| 3 | `GrowthSEOAgent` | SEO & Growth Strategist | Click-worthy title, A/B titles & hooks, tags, `#shorts` hashtags, pinned comment, optimal posting window |
| 4 | `VoiceoverAgent` | Narration & Timing Producer | Audio narration (`edge-tts` → OpenAI TTS → `espeak-ng` → fallback WAV) + word timings |
| 5 | `VisualProducerAgent` | Visual & B-Roll Designer | 1080×1920 vertical scene visuals (optional Pexels stock + branded overlay cards) |
| 6 | `VideoEditorAgent` | Editor & Caption Specialist | FFmpeg MP4 compositor with Ken Burns zoom, burned word-highlight ASS captions, SRT, thumbnail |
| 7 | `QualityReviewAgent` | QA & Policy Gatekeeper | 100-point pre-publish scorecard (duration, 9:16 format, audio, captions, hook, SEO) |
| 8 | `PublisherAgent` | YouTube Publisher & Analyst | Safe export bundle or YouTube Data API v3 upload (`private`/`unlisted`/`public`/scheduled) + analytics sync |

---

## Quick Start

```bash
# 1. Check agent roster & environment readiness
python3 -m shorts_crew.cli agents
python3 -m shorts_crew.cli status

# 2. Brainstorm fresh YouTube Shorts ideas
python3 -m shorts_crew.cli ideas --count 5

# 3. Run the full 8-agent crew (creates real 1080x1920 MP4 + thumbnail + SRT + metadata)
python3 -m shorts_crew.cli run

# Or provide your own topic
python3 -m shorts_crew.cli run --topic "3 free AI shortcuts that save 5 hours a week"

# 4. Launch the Web Studio Dashboard
python3 -m shorts_crew.cli dashboard --port 8080
```

Each run saves a ready-to-upload bundle in `output/<job_id>/`:
- `short.mp4` — 1080×1920 30fps vertical video with Ken Burns motion & burned word-highlight captions
- `thumbnail.png` — Cover frame
- `captions.srt` / `captions.ass` — Timed subtitles
- `metadata.json` — Title, A/B variants, description, tags, hashtags, pinned comment, posting time
- `post_checklist.md` — Human-friendly upload & QA checklist

---

## Configuration

1. **Channel Profile**: Edit `config/channel.json` (channel name, handle, niche, audience, tone, CTA, posting timezone like `Asia/Colombo`, visual colors, daily schedule).
2. **Optional API Keys**: Copy `.env.example` to `.env` and fill in only what you want:
   - `GEMINI_API_KEY` or `OPENAI_API_KEY` (or local `OLLAMA_HOST`) for AI trend scouting, scripts & SEO.
   - `pip install edge-tts` for natural neural voiceover voices.
   - `PEXELS_API_KEY` for portrait stock photos behind branded overlays.
   - `BG_MUSIC_PATH` to mix subtle ducked background music.
3. **YouTube Auto-Publishing**:
   - Install YouTube SDK: `pip install google-api-python-client google-auth-oauthlib google-auth-httplib2`
   - Create an **OAuth 2.0 Desktop App** client in Google Cloud Console with **YouTube Data API v3** enabled.
   - Save the downloaded JSON to `secrets/client_secret.json`.
   - Run with `--publish --privacy private` (review first before switching to `public` or `--schedule-at`).

---

## Common Commands

```bash
python3 -m shorts_crew.cli batch --count 3          # Create 3 Shorts in a row
python3 -m shorts_crew.cli list                     # View job queue & QA scores
python3 -m shorts_crew.cli inspect <job_id>         # Full JSON trace
python3 -m shorts_crew.cli approve <job_id>         # Approve for publishing
python3 -m shorts_crew.cli analytics                # Pull YouTube stats into SQLite
python3 -m shorts_crew.cli schedule                 # Auto-generate at configured hours
```

## Run Tests

```bash
python3 -m unittest discover -s tests -v
```
