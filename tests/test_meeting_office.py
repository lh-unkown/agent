from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from shorts_crew.config import RuntimeEnv, load_channel_config
from shorts_crew.office import OfficeStateHub
from shorts_crew.orchestrator import AgentGroupDirector


class TestMorningMeetingAndOffice(unittest.TestCase):
    def test_morning_roundtable_submit_select_and_produce(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cfg = load_channel_config()
            cfg.output_dir = tmp_path / "output"
            cfg.db_path = tmp_path / "state" / "office_test.db"
            cfg.video.width = 540
            cfg.video.height = 960
            cfg.video.fps = 12
            cfg.video.use_ken_burns = False

            office = OfficeStateHub()
            env = RuntimeEnv(llm_provider="template", voice_provider="auto")
            director = AgentGroupDirector(config=cfg, env=env, office=office)

            # 1. Run 07:30 AM Roundtable Discussion
            batch = director.hold_morning_meeting(count=3, step_delay=0.0)
            self.assertEqual(batch["status"], "awaiting_selection")
            self.assertEqual(len(batch["pitches"]), 3)
            self.assertGreaterEqual(len(batch["discussion"]), 10)

            # Verify office hub shifted to awaiting_boss with TrendScout at Boss Desk
            snap = office.snapshot()
            self.assertEqual(snap["mode"], "awaiting_boss")
            self.assertEqual(snap["pending_batches_count"], 1)
            scout = next(a for a in snap["agents"] if a["id"] == "TrendScoutAgent")
            self.assertEqual(scout["location"], "boss_desk")

            # 2. User selects top pitch -> agents move to production!
            chosen_id = batch["pitches"][0]["pitch_id"]
            jobs = director.produce_selected_pitches(
                batch_id=batch["batch_id"],
                pitch_ids=[chosen_id],
                dry_run=True,
                privacy_status="private",
            )
            self.assertEqual(len(jobs), 1)
            job = jobs[0]
            self.assertTrue((Path(job.output_dir) / "short.mp4").exists())
            self.assertTrue(job.qa and job.qa.passed)

            # Batch marked completed & Boss Desk cleared
            updated_batch = director.store.get_pitch_batch(batch["batch_id"])
            assert updated_batch is not None
            self.assertEqual(updated_batch["status"], "completed")
            self.assertEqual(updated_batch["selected_ids"], [chosen_id])
            self.assertEqual(updated_batch["job_ids"], [job.job_id])
            self.assertEqual(office.snapshot()["pending_batches_count"], 0)
            self.assertGreaterEqual(len(office.snapshot()["handoffs"]), 5)


if __name__ == "__main__":
    unittest.main()
