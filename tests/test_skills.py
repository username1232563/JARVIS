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

    def test_skill_toggle_persists(self):
        updated = database.set_skill_enabled("workspace_files", False)
        self.assertFalse(updated["enabled"])
        self.assertFalse(next(item for item in database.list_skills() if item["id"] == "workspace_files")["enabled"])
        self.assertIsNone(database.set_skill_enabled("unknown_skill", True))

    def test_disabled_skill_cannot_execute_queued_task(self):
        task = database.create_task("create_workspace_file", "Opprett fil", '{"filename":"blocked.txt","content":"test"}')
        database.set_skill_enabled("workspace_files", False)
        with self.assertRaises(ValueError):
            database.approve_task(task["id"])
        self.assertEqual(task["status"], "awaiting_approval")
        self.assertEqual(database.list_tasks()[0]["status"], "awaiting_approval")


if __name__ == "__main__":
    unittest.main()
