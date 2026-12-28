from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

DEFAULT_REPO = "lh-unkown/agent"
DEFAULT_WORKFLOW = "render-video.yml"
DEFAULT_REF = "main"


def is_github_render_configured() -> bool:
    return bool((os.getenv("GITHUB_RENDER_TOKEN") or os.getenv("GITHUB_TOKEN") or "").strip())


def trigger_github_render(
    topic: str,
    batch_id: str = "",
    case_id: str = "",
    voice: str = "en-US-AndrewMultilingualNeural",
) -> dict[str, Any]:
    """Dispatch the GitHub Actions render-video.yml workflow automatically for the given topic."""
    token = (os.getenv("GITHUB_RENDER_TOKEN") or os.getenv("GITHUB_TOKEN") or "").strip()
    repo = os.getenv("GITHUB_RENDER_REPO", DEFAULT_REPO).strip() or DEFAULT_REPO
    workflow = os.getenv("GITHUB_RENDER_WORKFLOW", DEFAULT_WORKFLOW).strip() or DEFAULT_WORKFLOW
    ref = os.getenv("GITHUB_RENDER_REF", DEFAULT_REF).strip() or DEFAULT_REF
    actions_url = f"https://github.com/{repo}/actions/workflows/{workflow}"

    if not token:
        return {
            "ok": False,
            "mode": "manual_link",
            "actions_url": actions_url,
            "message": (
                "Automatic trigger is ready — add GITHUB_RENDER_TOKEN to Cloud Run to launch renders automatically. "
                "For now, open the GitHub Actions link and tap Run workflow."
            ),
        }

    url = f"https://api.github.com/repos/{repo}/actions/workflows/{workflow}/dispatches"
    payload = {
        "ref": ref,
        "inputs": {
            "topic": topic[:200],
            "voice": voice,
            "batch_id": batch_id[:80],
            "case_id": case_id[:80],
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "ZoomedSecrets-HQ/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return {
                "ok": resp.status in (200, 201, 204),
                "mode": "dispatched",
                "actions_url": actions_url,
                "topic": topic,
                "message": f"Triggered automatic 1080×1920 MP4 render for '{topic}' on GitHub Actions!",
            }
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")[:240]
        return {
            "ok": False,
            "mode": "error",
            "actions_url": actions_url,
            "message": f"GitHub Actions dispatch failed (HTTP {exc.code}): {detail}",
        }
    except Exception as exc:
        return {
            "ok": False,
            "mode": "error",
            "actions_url": actions_url,
            "message": f"GitHub Actions dispatch failed: {exc}",
        }
