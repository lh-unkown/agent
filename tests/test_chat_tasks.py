from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

from shorts_crew import dashboard
from shorts_crew.agents.chat_dispatcher import (
    detect_intent,
    handle_boss_message,
    resolve_target_agent,
)
from shorts_crew.config import RuntimeEnv, load_channel_config
from shorts_crew.office import OfficeStateHub
from shorts_crew.orchestrator import AgentGroupDirector
from shorts_crew.store import StateStore


class TestBossChatAndManualTasks(unittest.TestCase):
    def _make_director(self, tmp_path: Path) -> AgentGroupDirector:
        cfg = load_channel_config()
        cfg.output_dir = tmp_path / "output"
        cfg.db_path = tmp_path / "state" / "chat_test.db"
        office = OfficeStateHub()
        env = RuntimeEnv(llm_provider="template", voice_provider="auto")
        return AgentGroupDirector(config=cfg, env=env, office=office)

    def test_routing_and_intent_detection(self) -> None:
        self.assertEqual(resolve_target_agent("@SEO why are views low?"), "GrowthSEOAgent")
        self.assertEqual(resolve_target_agent("Fix the FFmpeg captions issue"), "VideoEditorAgent")
        self.assertEqual(resolve_target_agent("Need better opening hook"), "ScriptwriterAgent")
        self.assertEqual(resolve_target_agent("anything", explicit_target="qa"), "QualityReviewAgent")

        self.assertEqual(detect_intent("Why is retention dropping?"), "question")
        self.assertEqual(detect_intent("task: find 3 new cases"), "task")
        self.assertEqual(detect_intent("create short about Great Blue Hole"), "task")
        self.assertEqual(detect_intent("check audio loudness", explicit_mode="task"), "task")

    def test_store_chat_and_task_crud_sqlite_and_json_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            for label in ("sqlite", "json"):
                db_path = tmp_path / f"{label}.db"
                store = StateStore(db_path)
                if label == "json":
                    store._json_mode = True
                    store._json_path = db_path.with_suffix(".json")
                    store._mem = store._load_json_mem()

                saved_msg = store.save_chat_message(
                    {
                        "msg_id": "msg_1",
                        "agent_id": "Boss",
                        "sender_role": "boss",
                        "message": "Hello team",
                        "verdict": "boss",
                        "timestamp": "2026-12-28T07:00:00+00:00",
                    }
                )
                self.assertEqual(saved_msg["msg_id"], "msg_1")
                msgs = store.list_chat_messages(limit=10)
                self.assertEqual(len(msgs), 1)
                self.assertEqual(msgs[0]["message"], "Hello team")

                task = store.save_manual_task(
                    task_id="task_1",
                    assigned_agent="GrowthSEOAgent",
                    instruction="Audit last 3 titles",
                    status="in_progress",
                    result_summary="Started",
                )
                self.assertEqual(task["status"], "in_progress")
                self.assertEqual(store.get_manual_task("task_1")["assigned_agent"], "GrowthSEOAgent")

                updated = store.save_manual_task(
                    task_id="task_1",
                    assigned_agent="GrowthSEOAgent",
                    instruction="Audit last 3 titles",
                    status="done",
                    result_summary="Done",
                    created_at=task["created_at"],
                )
                self.assertEqual(updated["status"], "done")
                self.assertEqual(len(store.list_manual_tasks(limit=10)), 1)

    def test_dispatcher_questions_and_manual_tasks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            director = self._make_director(Path(tmp))

            # Question reply
            q = handle_boss_message(director, "@SEO why are views low?", explicit_mode="question")
            self.assertEqual(q.intent, "question")
            self.assertEqual(q.target_agent, "GrowthSEOAgent")
            self.assertIn("coordinates", q.reply_text.lower())
            self.assertIsNone(q.task)

            # Brainstorm action
            b = handle_boss_message(director, "task: find 3 new Google Earth cases", explicit_mode="task")
            self.assertEqual(b.intent, "task")
            self.assertEqual(b.target_agent, "TrendScoutAgent")
            self.assertEqual(b.verdict, "task_done")
            self.assertIsNotNone(b.task)
            self.assertIn("1.", b.reply_text)

            # Run meeting action
            m = handle_boss_message(director, "run meeting now")
            self.assertEqual(m.action, "start_meeting")
            self.assertIsNotNone(m.task)

            # Create short action
            c = handle_boss_message(director, "create short about Great Blue Hole")
            self.assertEqual(c.action, "create_short")
            self.assertEqual(c.action_payload, {"topic": "Great Blue Hole"})
            self.assertIsNotNone(c.task)

            # Update morning meeting time (mock config save so repo config stays untouched)
            with patch("shorts_crew.agents.chat_dispatcher.save_channel_config") as mock_save:
                t = handle_boss_message(director, "set meeting time to 08:15")
                self.assertEqual(t.action, "update_time")
                self.assertEqual(t.action_payload, {"morning_pitch_time": "08:15"})
                self.assertEqual(director.config.schedule.morning_pitch_time, "08:15")
                mock_save.assert_called_once()

            # Generic custom manual task
            custom = handle_boss_message(director, "assign: @Editor tighten captions for next upload")
            self.assertEqual(custom.intent, "task")
            self.assertEqual(custom.target_agent, "VideoEditorAgent")
            self.assertEqual(custom.verdict, "task_assigned")
            self.assertIsNotNone(custom.task)

            # Casual greetings / banter never get accidentally turned into tasks even if Task toggle was left on
            hi = handle_boss_message(director, "Hii", explicit_mode="question")
            self.assertEqual(hi.intent, "question")
            self.assertIsNone(hi.task)
            self.assertTrue(any(w in hi.reply_text.lower() for w in ("hey", "yo", "sup", "boss")))

            # Asking "What new ideas" returns real Google Earth cases (not generic fallback!)
            ideas_q = handle_boss_message(director, "What new ideas", explicit_mode="question")
            self.assertEqual(ideas_q.intent, "question")
            self.assertIn("1.", ideas_q.reply_text)
            self.assertIn("2.", ideas_q.reply_text)

            boys = handle_boss_message(director, "Whats going on boys", explicit_mode="task")
            self.assertEqual(boys.intent, "question")
            self.assertIsNone(boys.task)
            self.assertTrue(len(boys.reply_text) > 20)

    def test_dashboard_chat_and_task_endpoints(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cfg = load_channel_config()
            cfg.output_dir = tmp_path / "output"
            cfg.db_path = tmp_path / "state" / "api_test.db"

            office = OfficeStateHub()
            env = RuntimeEnv(llm_provider="template", voice_provider="auto")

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

                chat_send = routes[("/api/chat/send", ("POST",))]
                office_feed = routes[("/api/office/feed", ("GET",))]
                list_tasks = routes[("/api/tasks", ("GET",))]
                update_task_status = routes[("/api/tasks/{task_id}/status/{new_status}", ("POST",))]

                # Send question
                d1 = chat_send(
                    dashboard.ChatMessageRequest(
                        message="@Script how do I fix retention drop-off?",
                        target_agent="auto",
                        mode="question",
                    ),
                    user=owner,
                )
                self.assertEqual(d1["target_agent"], "ScriptwriterAgent")
                self.assertEqual(d1["intent"], "question")

                # Assign manual task
                d2 = chat_send(
                    dashboard.ChatMessageRequest(
                        message="audit thumbnail contrast for next video",
                        target_agent="visuals",
                        mode="task",
                    ),
                    user=owner,
                )
                self.assertEqual(d2["target_agent"], "VisualProducerAgent")
                self.assertIsNotNone(d2["task"])
                task_id = d2["task"]["task_id"]

                # Feed includes messages and tasks
                feed_data = office_feed(user=owner)
                self.assertGreaterEqual(len(feed_data["meeting_feed"]), 4)
                self.assertEqual(len(feed_data["tasks"]), 1)

                # Mark task done
                done_res = update_task_status(task_id=task_id, new_status="done", user=owner)
                self.assertTrue(done_res["ok"])
                self.assertEqual(done_res["task"]["status"], "done")

                # List tasks confirms done status
                tasks_res = list_tasks(limit=30, user=owner)
                self.assertEqual(tasks_res["tasks"][0]["status"], "done")

                # Reject invalid status / empty message
                with self.assertRaises(HTTPException) as ctx1:
                    update_task_status(task_id=task_id, new_status="bogus", user=owner)
                self.assertEqual(ctx1.exception.status_code, 400)

                with self.assertRaises(HTTPException) as ctx2:
                    chat_send(dashboard.ChatMessageRequest(message="   "), user=owner)
                self.assertEqual(ctx2.exception.status_code, 400)


if __name__ == "__main__":
    unittest.main()
