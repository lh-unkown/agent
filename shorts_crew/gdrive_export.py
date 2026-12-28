from __future__ import annotations

import json
import mimetypes
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from pathlib import Path
from typing import Any

from .config import RuntimeEnv

DEFAULT_GDRIVE_FOLDER_ID = "1fW6vNvT1ENm8lplc4fPU_yrQzYKKkO-E"

REVIEW_ASSET_FILENAMES = (
    "output.mp4",
    "short.mp4",
    "preview.gif",
    "thumbnail.png",
    "voiceover.mp3",
    "voiceover.wav",
    "captions.srt",
    "captions.ass",
    "metadata.json",
    "post_checklist.md",
    "bundle.zip",
)
SCENE_FILE_RE = re.compile(r"^scene_0[1-9]\.png$")


def get_drive_folder_url(folder_id: str) -> str:
    fid = (folder_id or DEFAULT_GDRIVE_FOLDER_ID).strip()
    return f"https://drive.google.com/drive/folders/{fid}" if fid else "https://drive.google.com/drive/my-drive"


def is_allowed_media_filename(filename: str) -> bool:
    if not filename or "/" in filename or "\\" in filename or ".." in filename:
        return False
    return filename in REVIEW_ASSET_FILENAMES or bool(SCENE_FILE_RE.match(filename))


def collect_job_review_assets(out_dir: Path) -> dict[str, Any]:
    """Inspect a job output folder and return available mobile-review assets."""
    result: dict[str, Any] = {
        "has_video": False,
        "video_file": "",
        "has_preview_gif": False,
        "has_thumbnail": False,
        "audio_file": "",
        "has_bundle_zip": False,
        "frames": [],
        "files": [],
    }
    if not out_dir.exists():
        return result
    if (out_dir / "output.mp4").exists():
        result["has_video"] = True
        result["video_file"] = "output.mp4"
    elif (out_dir / "short.mp4").exists():
        result["has_video"] = True
        result["video_file"] = "short.mp4"
    if (out_dir / "preview.gif").exists():
        result["has_preview_gif"] = True
    if (out_dir / "thumbnail.png").exists():
        result["has_thumbnail"] = True
    if (out_dir / "voiceover.mp3").exists():
        result["audio_file"] = "voiceover.mp3"
    elif (out_dir / "voiceover.wav").exists():
        result["audio_file"] = "voiceover.wav"
    if (out_dir / "bundle.zip").exists():
        result["has_bundle_zip"] = True

    frames: list[str] = []
    for p in sorted(out_dir.glob("scene_*.png")):
        if SCENE_FILE_RE.match(p.name):
            frames.append(p.name)
    # VisualProducer may save frames under out_dir/frames/scene_XX.png; support both
    frames_sub = out_dir / "frames"
    if not frames and frames_sub.exists():
        for p in sorted(frames_sub.glob("scene_*.png")):
            if SCENE_FILE_RE.match(p.name):
                frames.append(p.name)
    result["frames"] = frames

    files: list[str] = []
    for name in REVIEW_ASSET_FILENAMES:
        if (out_dir / name).exists():
            files.append(name)
    result["files"] = files
    return result


def resolve_job_media_path(out_dir: Path, filename: str) -> Path | None:
    """Resolve an allowlisted review asset inside out_dir (checking frames/ fallback for scenes)."""
    if not is_allowed_media_filename(filename):
        return None
    direct = (out_dir / filename).resolve()
    try:
        direct.relative_to(out_dir.resolve())
    except ValueError:
        return None
    if direct.exists():
        return direct
    if SCENE_FILE_RE.match(filename):
        sub = (out_dir / "frames" / filename).resolve()
        try:
            sub.relative_to(out_dir.resolve())
        except ValueError:
            return None
        if sub.exists():
            return sub
    return None


def build_job_bundle_zip(out_dir: Path, zip_path: Path | None = None) -> Path:
    """Package video/preview, audio, captions, frames, metadata, and checklist into a single zip."""
    target = zip_path or (out_dir / "bundle.zip")
    out_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in REVIEW_ASSET_FILENAMES:
            if name == "bundle.zip":
                continue
            p = out_dir / name
            if p.exists() and p.is_file():
                zf.write(p, arcname=name)
        for p in sorted(out_dir.glob("scene_*.png")):
            if SCENE_FILE_RE.match(p.name):
                zf.write(p, arcname=f"frames/{p.name}")
        frames_sub = out_dir / "frames"
        if frames_sub.exists():
            for p in sorted(frames_sub.glob("scene_*.png")):
                if SCENE_FILE_RE.match(p.name) and f"frames/{p.name}" not in zf.namelist():
                    zf.write(p, arcname=f"frames/{p.name}")
    return target


def _load_drive_token_payload(env: RuntimeEnv) -> dict[str, Any] | None:
    """Load OAuth token JSON from env var or secrets/gdrive_token.json (never reads VM plugin tokens)."""
    if env.gdrive_token_json:
        try:
            data = json.loads(env.gdrive_token_json)
            if isinstance(data, dict):
                return data
        except Exception:
            return None
    token_path = Path(env.gdrive_token_path)
    if token_path.exists():
        try:
            data = json.loads(token_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            return None
    return None


def is_drive_upload_configured(env: RuntimeEnv) -> bool:
    payload = _load_drive_token_payload(env)
    if not payload:
        return False
    return bool(payload.get("access_token") or (payload.get("refresh_token") and payload.get("client_id") and payload.get("client_secret")))


def _get_access_token(payload: dict[str, Any]) -> str:
    """Return a valid Drive OAuth access token, refreshing via refresh_token if provided."""
    if payload.get("refresh_token") and payload.get("client_id") and payload.get("client_secret"):
        form = urllib.parse.urlencode(
            {
                "client_id": payload["client_id"],
                "client_secret": payload["client_secret"],
                "refresh_token": payload["refresh_token"],
                "grant_type": "refresh_token",
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://oauth2.googleapis.com/token",
            data=form,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            refreshed = json.loads(resp.read().decode("utf-8"))
        token = str(refreshed.get("access_token", "")).strip()
        if token:
            return token
    token = str(payload.get("access_token", "")).strip()
    if not token:
        raise RuntimeError("No valid Google Drive access_token found in credentials.")
    return token


def _drive_create_folder(access_token: str, name: str, parent_id: str) -> dict[str, Any]:
    meta: dict[str, Any] = {
        "name": name,
        "mimeType": "application/vnd.google-apps.folder",
    }
    if parent_id:
        meta["parents"] = [parent_id]
    req = urllib.request.Request(
        "https://www.googleapis.com/drive/v3/files?fields=id,name,webViewLink",
        data=json.dumps(meta).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _drive_upload_file(access_token: str, file_path: Path, parent_id: str, mime_type: str | None = None) -> dict[str, Any]:
    guessed, _ = mimetypes.guess_type(str(file_path))
    ctype = mime_type or guessed or "application/octet-stream"
    boundary = f"zs_boundary_{uuid.uuid4().hex}"
    meta: dict[str, Any] = {"name": file_path.name}
    if parent_id:
        meta["parents"] = [parent_id]
    file_bytes = file_path.read_bytes()

    body = b"".join(
        [
            f"--{boundary}\r\n".encode("utf-8"),
            b"Content-Type: application/json; charset=UTF-8\r\n\r\n",
            json.dumps(meta).encode("utf-8"),
            b"\r\n",
            f"--{boundary}\r\n".encode("utf-8"),
            f"Content-Type: {ctype}\r\n\r\n".encode("utf-8"),
            file_bytes,
            b"\r\n",
            f"--{boundary}--\r\n".encode("utf-8"),
        ]
    )
    req = urllib.request.Request(
        "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&fields=id,name,webViewLink",
        data=body,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": f"multipart/related; boundary={boundary}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _safe_folder_name(title: str, job_id: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9 _-]+", "", title or "").strip()[:48].strip()
    return f"{slug} ({job_id})" if slug else job_id


def export_job_to_drive(
    out_dir: Path,
    job_id: str,
    title: str,
    folder_id: str,
    env: RuntimeEnv,
) -> dict[str, Any]:
    """Package and export an approved Short bundle into Google Drive.

    If server-side OAuth credentials are configured (`GOOGLE_DRIVE_TOKEN_JSON` or `secrets/gdrive_token.json`),
    uploads a subfolder directly to Google Drive. Otherwise prepares `bundle.zip` and returns a
    `manual_ready` payload with the linked `ZoomedSecrets Exports` folder URL.
    """
    target_folder_id = (env.gdrive_folder_id or folder_id or DEFAULT_GDRIVE_FOLDER_ID).strip()
    folder_url = get_drive_folder_url(target_folder_id)

    bundle_path = build_job_bundle_zip(out_dir)
    upload_candidates = [
        out_dir / "output.mp4",
        out_dir / "short.mp4",
        out_dir / "preview.gif",
        out_dir / "thumbnail.png",
        out_dir / "captions.srt",
        out_dir / "metadata.json",
        out_dir / "post_checklist.md",
        bundle_path,
    ]
    existing_files = [p for p in upload_candidates if p.exists() and p.is_file()]

    payload = _load_drive_token_payload(env)
    if not payload or not is_drive_upload_configured(env):
        return {
            "ok": True,
            "mode": "manual_ready",
            "drive_configured": False,
            "status": "approved_ready_for_drive",
            "folder_id": target_folder_id,
            "folder_url": folder_url,
            "bundle_file": bundle_path.name,
            "file_count": len(existing_files),
            "message": (
                "Approved & packaged for Google Drive! Download the review bundle (.zip) or video below and save it to "
                "ZoomedSecrets Exports — or add GOOGLE_DRIVE_TOKEN_JSON / secrets/gdrive_token.json for automatic one-tap uploads."
            ),
        }

    try:
        access_token = _get_access_token(payload)
        subfolder_name = _safe_folder_name(title, job_id)
        subfolder = _drive_create_folder(access_token, subfolder_name, target_folder_id)
        subfolder_id = str(subfolder.get("id", ""))
        subfolder_url = str(subfolder.get("webViewLink") or get_drive_folder_url(subfolder_id))

        uploaded: list[dict[str, str]] = []
        primary_url = subfolder_url
        for fpath in existing_files:
            info = _drive_upload_file(access_token, fpath, subfolder_id)
            link = str(info.get("webViewLink") or subfolder_url)
            uploaded.append({"name": fpath.name, "id": str(info.get("id", "")), "url": link})
            if fpath.name == "short.mp4":
                primary_url = link

        return {
            "ok": True,
            "mode": "uploaded",
            "drive_configured": True,
            "status": "exported_to_drive",
            "folder_id": subfolder_id or target_folder_id,
            "folder_url": subfolder_url,
            "primary_url": primary_url,
            "uploaded_files": uploaded,
            "bundle_file": bundle_path.name,
            "message": f"Exported {len(uploaded)} file(s) to Google Drive folder '{subfolder_name}'.",
        }
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")[:300]
        return {
            "ok": False,
            "mode": "error",
            "drive_configured": True,
            "status": "drive_upload_failed",
            "folder_id": target_folder_id,
            "folder_url": folder_url,
            "bundle_file": bundle_path.name,
            "message": f"Google Drive upload failed (HTTP {exc.code}): {detail}",
        }
    except Exception as exc:
        return {
            "ok": False,
            "mode": "error",
            "drive_configured": True,
            "status": "drive_upload_failed",
            "folder_id": target_folder_id,
            "folder_url": folder_url,
            "bundle_file": bundle_path.name,
            "message": f"Google Drive upload failed: {exc}",
        }
