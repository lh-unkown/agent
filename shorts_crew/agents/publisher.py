from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..models import PublishResult, ShortJob
from .base import AgentContext, BaseAgent


class PublisherAgent(BaseAgent):
    name = "PublisherAgent"
    role = "YouTube Publisher & Analyst"
    stage = "publishing"

    def run(self, job: ShortJob, ctx: AgentContext) -> tuple[str, dict[str, Any]]:
        if not job.render or not job.seo:
            raise ValueError("PublisherAgent requires job.render and job.seo.")

        out_dir = Path(job.output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        metadata_path = out_dir / "metadata.json"
        checklist_path = out_dir / "post_checklist.md"

        from ..gdrive_export import build_job_bundle_zip, get_drive_folder_url

        drive_folder_id = ctx.env.gdrive_folder_id or ctx.config.publishing.gdrive_folder_id
        drive_folder_url = get_drive_folder_url(drive_folder_id)

        metadata = {
            "job_id": job.job_id,
            "channel_name": job.channel_name,
            "title": job.seo.primary_title,
            "alternate_titles": job.seo.alternate_titles,
            "hook_variants": job.seo.hook_variants,
            "description": job.seo.description,
            "tags": job.seo.tags,
            "hashtags": job.seo.hashtags,
            "pinned_comment": job.seo.pinned_comment,
            "category_id": ctx.config.publishing.category_id,
            "made_for_kids": ctx.config.publishing.made_for_kids,
            "privacy_status": ctx.privacy_status,
            "recommended_publish_at": ctx.scheduled_publish_at or job.seo.recommended_publish_at,
            "best_posting_window_local": job.seo.best_posting_window_local,
            "video_path": job.render.video_path,
            "thumbnail_path": job.render.thumbnail_path,
            "captions_srt_path": job.render.captions_srt_path,
            "gdrive_folder_id": drive_folder_id,
            "gdrive_folder_url": drive_folder_url,
            "qa_score": job.qa.total_score if job.qa else None,
            "qa_passed": job.qa.passed if job.qa else None,
        }
        metadata_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        checklist_path.write_text(_build_checklist_md(job, metadata), encoding="utf-8")
        try:
            build_job_bundle_zip(out_dir)
        except Exception:
            pass

        # QA gate enforcement
        if ctx.config.publishing.require_qa_pass and job.qa and not job.qa.passed:
            job.publish = PublishResult(
                status="skipped_qa_failed",
                privacy_status=ctx.privacy_status,
                output_dir=str(out_dir),
                checklist_path=str(checklist_path),
                metadata_path=str(metadata_path),
                message=f"Upload blocked by QA gate (score {job.qa.total_score} < {ctx.config.publishing.min_qa_score}).",
            )
            return job.publish.message, {"status": job.publish.status}

        # Safe review/export mode (waits for mobile approval before Drive/YouTube export)
        if ctx.dry_run:
            job.publish = PublishResult(
                status="exported_ready_for_upload",
                privacy_status=ctx.privacy_status,
                output_dir=str(out_dir),
                checklist_path=str(checklist_path),
                metadata_path=str(metadata_path),
                scheduled_publish_at=metadata["recommended_publish_at"],
                message="Ready for mobile review before exporting to Google Drive (ZoomedSecrets Exports).",
            )
            return job.publish.message, {
                "status": job.publish.status,
                "output_dir": str(out_dir),
                "gdrive_folder_url": drive_folder_url,
            }

        # Attempt real YouTube Data API v3 upload
        return self._upload_to_youtube(job, ctx, metadata, metadata_path, checklist_path)

    def _upload_to_youtube(
        self,
        job: ShortJob,
        ctx: AgentContext,
        metadata: dict[str, Any],
        metadata_path: Path,
        checklist_path: Path,
    ) -> tuple[str, dict[str, Any]]:
        out_dir = Path(job.output_dir)
        secrets_path = Path(ctx.env.youtube_client_secrets)
        token_path = Path(ctx.env.youtube_token_path)

        if not secrets_path.exists() and not token_path.exists():
            msg = (
                f"YouTube OAuth credentials not found at '{secrets_path}'. "
                "Exported ready-to-post bundle locally instead. Add OAuth JSON to enable direct uploads."
            )
            job.publish = PublishResult(
                status="exported_ready_for_upload",
                privacy_status=ctx.privacy_status,
                output_dir=str(out_dir),
                checklist_path=str(checklist_path),
                metadata_path=str(metadata_path),
                message=msg,
            )
            return msg, {"status": job.publish.status, "reason": "missing_oauth_credentials"}

        try:
            service = _get_youtube_service(secrets_path, token_path)
            from googleapiclient.http import MediaFileUpload  # type: ignore

            body: dict[str, Any] = {
                "snippet": {
                    "title": metadata["title"][:100],
                    "description": metadata["description"],
                    "tags": metadata["tags"],
                    "categoryId": str(metadata["category_id"]),
                },
                "status": {
                    "privacyStatus": ctx.privacy_status,
                    "selfDeclaredMadeForKids": bool(metadata["made_for_kids"]),
                },
            }
            if ctx.scheduled_publish_at and ctx.privacy_status == "private":
                body["status"]["publishAt"] = ctx.scheduled_publish_at

            media = MediaFileUpload(metadata["video_path"], mimetype="video/mp4", resumable=True)
            req = service.videos().insert(part="snippet,status", body=body, media_body=media)
            response = req.execute()
            video_id = response["id"]
            video_url = f"https://www.youtube.com/shorts/{video_id}"
            status = "scheduled" if ctx.scheduled_publish_at else f"uploaded_{ctx.privacy_status}"

            job.publish = PublishResult(
                status=status,
                privacy_status=ctx.privacy_status,
                output_dir=str(out_dir),
                checklist_path=str(checklist_path),
                metadata_path=str(metadata_path),
                video_id=video_id,
                video_url=video_url,
                scheduled_publish_at=ctx.scheduled_publish_at,
                message=f"Uploaded Short to YouTube ({status}): {video_url}",
            )
            return job.publish.message, {"status": status, "video_id": video_id, "video_url": video_url}
        except ImportError:
            msg = (
                "google-api-python-client / google-auth-oauthlib not installed. "
                "Run `pip install google-api-python-client google-auth-oauthlib google-auth-httplib2` "
                "to enable direct uploads. Local bundle exported."
            )
            job.publish = PublishResult(
                status="exported_ready_for_upload",
                privacy_status=ctx.privacy_status,
                output_dir=str(out_dir),
                checklist_path=str(checklist_path),
                metadata_path=str(metadata_path),
                message=msg,
            )
            return msg, {"status": job.publish.status, "reason": "missing_google_api_libs"}
        except Exception as exc:
            msg = f"YouTube upload failed: {exc}. Local bundle preserved at {out_dir}."
            job.publish = PublishResult(
                status="failed",
                privacy_status=ctx.privacy_status,
                output_dir=str(out_dir),
                checklist_path=str(checklist_path),
                metadata_path=str(metadata_path),
                message=msg,
            )
            return msg, {"status": "failed", "error": str(exc)}

    def fetch_channel_analytics(self, ctx: AgentContext, max_videos: int = 10) -> list[dict[str, Any]]:
        """Pull latest video stats from YouTube Data API v3 into SQLite if OAuth is configured."""
        secrets_path = Path(ctx.env.youtube_client_secrets)
        token_path = Path(ctx.env.youtube_token_path)
        if not token_path.exists() and not secrets_path.exists():
            return []
        try:
            service = _get_youtube_service(secrets_path, token_path)
            ch_resp = service.channels().list(part="contentDetails", mine=True).execute()
            items = ch_resp.get("items", [])
            if not items:
                return []
            uploads_id = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
            pl_resp = service.playlistItems().list(
                part="contentDetails", playlistId=uploads_id, maxResults=max_videos
            ).execute()
            video_ids = [i["contentDetails"]["videoId"] for i in pl_resp.get("items", [])]
            if not video_ids:
                return []
            v_resp = service.videos().list(part="snippet,statistics", id=",".join(video_ids)).execute()
            snapshots: list[dict[str, Any]] = []
            for v in v_resp.get("items", []):
                stats = v.get("statistics", {})
                snap = {
                    "video_id": v["id"],
                    "title": v["snippet"].get("title", ""),
                    "views": int(stats.get("viewCount", 0)),
                    "likes": int(stats.get("likeCount", 0)),
                    "comments": int(stats.get("commentCount", 0)),
                }
                ctx.store.save_analytics_snapshot(**snap)
                snapshots.append(snap)
            return snapshots
        except Exception:
            return []


def _get_youtube_service(secrets_path: Path, token_path: Path) -> Any:
    from google.auth.transport.requests import Request  # type: ignore
    from google.oauth2.credentials import Credentials  # type: ignore
    from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore
    from googleapiclient.discovery import build  # type: ignore

    scopes = [
        "https://www.googleapis.com/auth/youtube.upload",
        "https://www.googleapis.com/auth/youtube.readonly",
    ]
    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), scopes)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(secrets_path), scopes)
            creds = flow.run_local_server(port=0)
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds)


def _build_checklist_md(job: ShortJob, metadata: dict[str, Any]) -> str:
    qa_lines = ""
    if job.qa:
        qa_lines = "\n".join(
            f"- [{'x' if c.passed else ' '}] **{c.name}** ({c.score}/{c.max_score}): {c.note}"
            for c in job.qa.checks
        )
    alt_titles = "\n".join(f"- {t}" for t in metadata["alternate_titles"])
    hooks = "\n".join(f"- {h}" for h in metadata["hook_variants"])
    return (
        f"# YouTube Short Upload Package — {job.job_id}\n\n"
        f"**Primary Title:** {metadata['title']}\n\n"
        f"**Recommended Slot:** {metadata['best_posting_window_local']} (`{metadata['recommended_publish_at']}`)\n\n"
        f"**Privacy:** `{metadata['privacy_status']}`\n\n"
        f"## Files\n"
        f"- Video: `{metadata['video_path']}`\n"
        f"- Thumbnail: `{metadata['thumbnail_path']}`\n"
        f"- Captions (SRT): `{metadata['captions_srt_path']}`\n"
        f"- Metadata JSON: `metadata.json`\n"
        f"- Review Bundle: `bundle.zip`\n"
        f"- Google Drive Folder: {metadata.get('gdrive_folder_url', '')}\n\n"
        f"## Description\n```\n{metadata['description']}\n```\n\n"
        f"## Tags\n`{', '.join(metadata['tags'])}`\n\n"
        f"## Pinned Comment\n> {metadata['pinned_comment']}\n\n"
        f"## A/B Alternate Titles\n{alt_titles}\n\n"
        f"## A/B Hook Variants\n{hooks}\n\n"
        f"## QA Scorecard ({job.qa.total_score if job.qa else 'N/A'}/100)\n{qa_lines}\n"
    )
