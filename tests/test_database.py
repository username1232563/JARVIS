import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.app import database


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"LOCALAPPDATA": self.temp_dir.name})
        self.env.start()
        database.initialize()

    def tearDown(self):
        self.env.stop()
        self.temp_dir.cleanup()

    def test_settings_are_persisted(self):
        database.set_setting("active_model", "llama3.2:3b")
        self.assertEqual(database.get_setting("active_model", "fallback"), "llama3.2:3b")

    def test_memory_note_can_be_added_listed_and_deleted(self):
        note = database.add_memory_note("Svar på norsk")
        self.assertEqual(note["content"], "Svar på norsk")
        self.assertEqual(database.list_memory_notes()[0]["id"], note["id"])
        self.assertTrue(database.delete_memory_note(note["id"]))
        self.assertEqual(database.list_memory_notes(), [])

    def test_unknown_setting_uses_default(self):
        self.assertEqual(database.get_setting("missing", "default"), "default")


if __name__ == "__main__":
    unittest.main()
