from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from shorts_crew.config import ChannelConfig, RuntimeEnv, load_channel_config
from shorts_crew.orchestrator import AgentGroupDirector


class TestShortsCrewPipeline(unittest.TestCase):
    def test_end_to_end_pipeline_builds_valid_short_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cfg = load_channel_config()
            cfg.output_dir = tmp_path / "output"
            cfg.db_path = tmp_path / "state" / "test.db"
            # Speed up test render slightly while keeping true 9:16 vertical ratio
            cfg.video.width = 540
            cfg.video.height = 960
            cfg.video.fps = 15
            cfg.video.use_ken_burns = False

            env = RuntimeEnv(llm_provider="template", voice_provider="auto")
            director = AgentGroupDirector(config=cfg, env=env)

            # Verify full 8-agent roster
            self.assertEqual(len(director.roster()), 8)

            # Run pipeline end-to-end
            job = director.create_short(
                topic="3 free AI tools that save 5 hours every week",
                dry_run=True,
                privacy_status="private",
            )

            self.assertEqual(job.status, "awaiting_approval")
            self.assertIsNotNone(job.topic)
            self.assertIsNotNone(job.script)
            self.assertIsNotNone(job.seo)
            self.assertIsNotNone(job.voice)
            self.assertIsNotNone(job.render)
            self.assertIsNotNone(job.qa)
            self.assertIsNotNone(job.publish)

            # Check all 8 agents logged completed events
            completed_agents = {e.agent_name for e in job.events if e.status == "completed"}
            self.assertEqual(len(completed_agents), 8)

            # Check rendered artifacts on disk
            out_dir = Path(job.output_dir)
            self.assertTrue((out_dir / "short.mp4").exists())
            self.assertGreater((out_dir / "short.mp4").stat().st_size, 10_000)
            self.assertTrue((out_dir / "thumbnail.png").exists())
            self.assertTrue((out_dir / "captions.srt").exists())
            self.assertTrue((out_dir / "captions.ass").exists())
            self.assertTrue((out_dir / "metadata.json").exists())
            self.assertTrue((out_dir / "post_checklist.md").exists())

            # Validate vertical aspect ratio & audio
            assert job.render is not None
            self.assertEqual(job.render.width, 540)
            self.assertEqual(job.render.height, 960)
            self.assertTrue(job.render.has_audio)
            self.assertGreater(job.render.duration_seconds, 10.0)

            # Validate QA gate passed
            assert job.qa is not None
            self.assertTrue(job.qa.passed)
            self.assertGreaterEqual(job.qa.total_score, cfg.publishing.min_qa_score)

            # Validate metadata JSON schema
            meta = json.loads((out_dir / "metadata.json").read_text(encoding="utf-8"))
            self.assertIn("#shorts", " ".join(meta["hashtags"]).lower())
            self.assertEqual(meta["privacy_status"], "private")

            # Validate SQLite persistence & topic deduplication
            stored = director.store.get_job(job.job_id)
            self.assertIsNotNone(stored)
            self.assertIn("3 free AI tools that save 5 hours every week", director.store.get_used_topics())

            # Validate brainstorm deduplicates previously used topics
            ideas = director.brainstorm(count=4)
            self.assertGreaterEqual(len(ideas), 3)
            self.assertTrue(all(i.title.lower() != job.topic.title.lower() for i in ideas))


if __name__ == "__main__":
    unittest.main()
