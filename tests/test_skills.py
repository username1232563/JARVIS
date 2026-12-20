import os
import tempfile
import unittest
from unittest.mock import patch

from backend.app import database


class SkillRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"LOCALAPPDATA": self.temp_dir.name})
        self.env.start()
        database.initialize()

    def tearDown(self):
        self.env.stop()
        self.temp_dir.cleanup()

    def test_builtin_skills_are_registered_and_enabled(self):
        skills = {item["id"]: item for item in database.list_skills()}
        self.assertTrue(skills["memory_notes"]["enabled"])
        self.assertTrue(skills["workspace_files"]["enabled"])
        self.assertTrue(skills["workspace_files"]["built_in"])
        self.assertIn("workspace.create", skills["workspace_files"]["permissions"])

    def test_pc_status_is_opt_in_and_can_be_enabled(self):
        skills = {item["id"]: item for item in database.list_skills()}
        self.assertFalse(skills["pc_status"]["enabled"])
        updated = database.set_skill_enabled("pc_status", True)
        self.assertTrue(updated["enabled"])

    def test_skill_toggle_persists(self):
        updated = database.set_skill_enabled("workspace_files", False)
        self.assertFalse(updated["enabled"])
        self.assertFalse(next(item for item in database.list_skills() if item["id"] == "workspace_files")["enabled"])
        self.assertIsNone(database.set_skill_enabled("unknown_skill", True))


    def test_skill_changes_and_task_actions_are_audited(self):
        database.set_skill_enabled("memory_notes", False)
        database.set_skill_enabled("memory_notes", True)
        task = database.create_task("save_memory_note", "Lagre notat", '{"content":"test"}')
        database.approve_task(task["id"])
        events = database.list_audit_events()
        event_types = [event["event_type"] for event in events]
        self.assertIn("skill.disabled", event_types)
        self.assertIn("skill.enabled", event_types)
        self.assertIn("task.completed", event_types)
        self.assertEqual(events[0]["target"], str(task["id"]))

    def test_cancelled_tasks_are_audited(self):
        task = database.create_task("save_memory_note", "Lagre notat", '{"content":"test"}')
        database.cancel_task(task["id"])
        events = database.list_audit_events()
        self.assertEqual(events[0]["event_type"], "task.cancelled")
        self.assertEqual(events[0]["target"], str(task["id"]))

    def test_disabled_skill_cannot_execute_queued_task(self):
        task = database.create_task("create_workspace_file", "Opprett fil", '{"filename":"blocked.txt","content":"test"}')
        database.set_skill_enabled("workspace_files", False)
        with self.assertRaises(ValueError):
            database.approve_task(task["id"])
        self.assertEqual(task["status"], "awaiting_approval")
        self.assertEqual(database.list_tasks()[0]["status"], "awaiting_approval")


if __name__ == "__main__":
    unittest.main()
