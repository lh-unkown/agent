from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

from shorts_crew import dashboard
from shorts_crew.config import RuntimeEnv, load_channel_config
from shorts_crew.gdrive_export import (
    build_job_bundle_zip,
    collect_job_review_assets,
    export_job_to_drive,
    is_allowed_media_filename,
    resolve_job_media_path,
)
from shorts_crew.office import OfficeStateHub
from shorts_crew.orchestrator import AgentGroupDirector


class TestGoogleDriveExportAndMobileReview(unittest.TestCase):
    def test_media_allowlist_and_path_traversal_guard(self) -> None:
        self.assertTrue(is_allowed_media_filename("short.mp4"))
        self.assertTrue(is_allowed_media_filename("preview.gif"))
        self.assertTrue(is_allowed_media_filename("voiceover.mp3"))
        self.assertTrue(is_allowed_media_filename("bundle.zip"))
        self.assertTrue(is_allowed_media_filename("scene_01.png"))

        self.assertFalse(is_allowed_media_filename("../secrets/client_secret.json"))
        self.assertFalse(is_allowed_media_filename("subdir/file.png"))
        self.assertFalse(is_allowed_media_filename(".env"))
        self.assertFalse(is_allowed_media_filename("random.exe"))

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            frames = out_dir / "frames"
            frames.mkdir()
            (frames / "scene_02.png").write_bytes(b"png")
            resolved = resolve_job_media_path(out_dir, "scene_02.png")
            self.assertIsNotNone(resolved)
            self.assertEqual(resolved.name, "scene_02.png")
            self.assertIsNone(resolve_job_media_path(out_dir, "../escape.png"))

    def test_pipeline_creates_mobile_preview_gif_and_bundle_zip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cfg = load_channel_config()
            cfg.output_dir = tmp_path / "output"
            cfg.db_path = tmp_path / "state" / "drive_test.db"
            cfg.video.width = 540
            cfg.video.height = 960
            cfg.video.fps = 12
            cfg.video.use_ken_burns = False

            env = RuntimeEnv(llm_provider="template", voice_provider="auto")
            director = AgentGroupDirector(config=cfg, env=env, office=OfficeStateHub())
            job = director.create_short(topic="Point Nemo: The Loneliest Spot on Planet Earth", dry_run=True)

            out_dir = Path(job.output_dir)
            self.assertTrue((out_dir / "preview.gif").exists())
            self.assertGreater((out_dir / "preview.gif").stat().st_size, 1000)
            self.assertTrue((out_dir / "bundle.zip").exists())

            with zipfile.ZipFile(out_dir / "bundle.zip") as zf:
                names = set(zf.namelist())
                self.assertIn("preview.gif", names)
                self.assertIn("thumbnail.png", names)
                self.assertIn("captions.srt", names)
                self.assertIn("metadata.json", names)
                self.assertIn("post_checklist.md", names)

            meta = json.loads((out_dir / "metadata.json").read_text(encoding="utf-8"))
            self.assertIn("gdrive_folder_id", meta)
            self.assertIn("gdrive_folder_url", meta)

            assets = collect_job_review_assets(out_dir)
            self.assertTrue(assets["has_preview_gif"])
            self.assertTrue(assets["has_thumbnail"])
            self.assertTrue(assets["has_bundle_zip"])
            self.assertTrue(bool(assets["audio_file"]))

            # Without server-side Drive OAuth credentials, returns manual_ready with folder URL
            res = export_job_to_drive(
                out_dir=out_dir,
                job_id=job.job_id,
                title="Point Nemo",
                folder_id=cfg.publishing.gdrive_folder_id,
                env=env,
            )
            self.assertTrue(res["ok"])
            self.assertEqual(res["mode"], "manual_ready")
            self.assertIn("1fW6vNvT1ENm8lplc4fPU_yrQzYKKkO-E", res["folder_url"])

    def test_export_drive_endpoint_and_cloud_media_token_auth(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cfg = load_channel_config()
            cfg.output_dir = tmp_path / "output"
            cfg.db_path = tmp_path / "state" / "api_drive.db"
            cfg.video.width = 540
            cfg.video.height = 960
            cfg.video.fps = 12
            cfg.video.use_ken_burns = False

            office = OfficeStateHub()
            env = RuntimeEnv(llm_provider="template", voice_provider="auto")
            director = AgentGroupDirector(config=cfg, env=env, office=office)
            job = director.create_short(topic="The Great Blue Hole", dry_run=True)

            with (
                patch.object(dashboard, "GLOBAL_OFFICE_HUB", office),
                patch.object(dashboard, "load_channel_config", return_value=cfg),
                patch.object(dashboard, "is_cloud_auth_enforced", return_value=False),
                patch.object(dashboard, "get_firestore_admin_client", return_value=None),
                patch.object(dashboard, "AgentGroupDirector", side_effect=lambda config, office: AgentGroupDirector(config=config, env=env, office=office)),
            ):
                app = dashboard.create_app()
                routes = {
                    (r.path, tuple(sorted(r.methods or []))): r.endpoint
                    for r in app.routes
                    if hasattr(r, "methods")
                }
                owner = {"uid": "owner_1", "email": "lasithhipg@gmail.com"}

                get_job = routes[("/api/jobs/{job_id}", ("GET",))]
                export_drive = routes[("/api/jobs/{job_id}/export-drive", ("POST",))]
                get_media = routes[("/api/media/{job_id}/{filename}", ("GET",))]

                j = get_job(job_id=job.job_id, user=owner)
                self.assertTrue(j["assets"]["has_preview_gif"])
                self.assertIn("drive.google.com/drive/folders/", j["gdrive_folder_url"])

                # Mock direct server Drive upload path
                with (
                    patch("shorts_crew.gdrive_export._load_drive_token_payload", return_value={"access_token": "tok_test"}),
                    patch("shorts_crew.gdrive_export._drive_create_folder", return_value={"id": "sub_1", "webViewLink": "https://drive.google.com/drive/folders/sub_1"}),
                    patch("shorts_crew.gdrive_export._drive_upload_file", return_value={"id": "f_1", "webViewLink": "https://drive.google.com/file/d/f_1/view"}),
                ):
                    exp = export_drive(job_id=job.job_id, user=owner)
                self.assertTrue(exp["ok"])
                self.assertEqual(exp["mode"], "uploaded")
                self.assertEqual(exp["status"], "exported_to_drive")
                self.assertEqual(exp["job_status"], "approved")

                # Media endpoint blocks unauth when cloud auth is enforced
                class _DummyReq:
                    headers = {}

                with (
                    patch.object(dashboard, "is_cloud_auth_enforced", return_value=True),
                    patch.object(dashboard, "_token_is_owner", return_value=False),
                ):
                    with self.assertRaises(HTTPException) as ctx:
                        get_media(job_id=job.job_id, filename="preview.gif", request=_DummyReq(), token="")
                    self.assertEqual(ctx.exception.status_code, 401)

                # Verify directly by staging the preview in the cloud output dir temporarily
                cloud_job_dir = Path("/tmp/zoomedsecrets/output") / job.job_id
                cloud_job_dir.mkdir(parents=True, exist_ok=True)
                (cloud_job_dir / "preview.gif").write_bytes((Path(job.output_dir) / "preview.gif").read_bytes())
                try:
                    with (
                        patch.object(dashboard, "is_cloud_auth_enforced", return_value=True),
                        patch.object(dashboard, "_token_is_owner", return_value=True),
                    ):
                        resp = get_media(job_id=job.job_id, filename="preview.gif", request=_DummyReq(), token="valid_tok")
                        self.assertTrue(Path(resp.path).exists())
                finally:
                    import shutil
                    shutil.rmtree(cloud_job_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
