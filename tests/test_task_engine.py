import os
import tempfile
import unittest
from unittest.mock import patch

from backend.app import database


class TaskEngineTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"LOCALAPPDATA": self.temp_dir.name})
        self.env.start()
        database.initialize()

    def tearDown(self):
        self.env.stop()
        self.temp_dir.cleanup()

    def test_new_task_waits_for_approval(self):
        task = database.create_task("save_memory_note", "Lagre notat", '{"content":"Hei"}')
        self.assertEqual(task["status"], "awaiting_approval")
        self.assertEqual(database.list_tasks()[0]["id"], task["id"])
        self.assertEqual(database.list_memory_notes(), [])

    def test_approval_executes_allowlisted_action_once(self):
        task = database.create_task("save_memory_note", "Lagre notat", '{"content":"Svar på norsk"}')
        completed = database.approve_task(task["id"])
        self.assertEqual(completed["status"], "completed")
        self.assertEqual(database.list_memory_notes()[0]["content"], "Svar på norsk")
        with self.assertRaises(ValueError):
            database.approve_task(task["id"])
        self.assertEqual(len(database.list_memory_notes()), 1)

    def test_cancelled_task_cannot_be_approved(self):
        task = database.create_task("save_memory_note", "Lagre notat", '{"content":"Hei"}')
        cancelled = database.cancel_task(task["id"])
        self.assertEqual(cancelled["status"], "cancelled")
        with self.assertRaises(ValueError):
            database.approve_task(task["id"])
        self.assertEqual(database.list_memory_notes(), [])


    def test_workspace_file_is_created_only_after_approval(self):
        task = database.create_task(
            "create_workspace_file",
            "Opprett tekstfil: hei.txt",
            '{"filename":"hei.txt","content":"Hei fra JARVIS"}',
        )
        self.assertEqual(task["status"], "awaiting_approval")
        from backend.app.workspace import list_text_files, read_text_file
        self.assertEqual(list_text_files(), [])
        completed = database.approve_task(task["id"])
        self.assertEqual(completed["status"], "completed")
        self.assertEqual(read_text_file("hei.txt")["content"], "Hei fra JARVIS")
        with self.assertRaises(ValueError):
            database.approve_task(task["id"])

    def test_unsupported_task_type_is_not_executed(self):
        task = database.create_task("run_shell", "Kjør kommando", '{}')
        with self.assertRaises(ValueError):
            database.approve_task(task["id"])

    def test_missing_task_returns_none(self):
        self.assertIsNone(database.approve_task(999))
        self.assertIsNone(database.cancel_task(999))


if __name__ == "__main__":
    unittest.main()
