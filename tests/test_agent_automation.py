import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient

from backend.app import main, agent_engine, scheduler, social_drafts


class AgentAutomationTests(unittest.TestCase):
    def test_planner_rejects_javascript_urls(self):
        with self.assertRaises(ValueError):
            agent_engine._validate({"type":"browser_open_url","url":"javascript:alert(1)"})

    def test_planner_rejects_unapproved_action_types(self):
        with self.assertRaises(ValueError):
            agent_engine._validate({"type":"run_shell","command":"whoami"})

    def test_planner_only_accepts_allowlisted_hotkeys(self):
        with self.assertRaises(ValueError):
            agent_engine._validate({"type":"pc_hotkey","keys":["ctrl","alt","delete"]})

    def test_planner_endpoint_returns_approval_queue_result(self):
        async def fake_plan(goal):
            return {"goal":goal,"tasks":[{"id":4,"title":"Open page","status":"awaiting_approval"}],"skipped":0}
        with patch.object(main.agent_engine,"create_plan",fake_plan):
            with TestClient(main.app) as client:
                response=client.post("/api/agent/plan",json={"goal":"Open the website"})
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["tasks"][0]["status"],"awaiting_approval")

    def test_screen_capture_requires_permission(self):
        with patch.object(main,"is_granted",return_value=False):
            with TestClient(main.app) as client:
                response=client.get("/api/screen/capture")
        self.assertEqual(response.status_code,403)

    def test_schedule_rejects_unsupported_action(self):
        with self.assertRaises(ValueError):
            scheduler.create_schedule("Bad","run_shell",{}, "2030-01-01T00:00:00+00:00","none")

    def test_social_draft_rejects_unknown_platform(self):
        with patch.object(social_drafts,"initialize_social"):
            with self.assertRaises(ValueError):
                social_drafts.create_draft("unknown","C:/video.mp4","caption","")


if __name__ == "__main__":
    unittest.main()
