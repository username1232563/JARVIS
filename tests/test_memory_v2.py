import os
import tempfile
import unittest
from unittest.mock import patch

from backend.app import database
from backend.app.memory_v2 import list_notes, search_notes, update_metadata


class MemoryV2Tests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"LOCALAPPDATA": self.temp_dir.name})
        self.env.start()
        database.initialize()

    def tearDown(self):
        self.env.stop()
        self.temp_dir.cleanup()

    def test_search_and_metadata_are_persistent(self):
        note = database.add_memory_note("Brukeren bygger JARVIS")
        updated = update_metadata(note["id"], ["Prosjekt", "AI"], True)
        self.assertTrue(updated["pinned"])
        self.assertEqual(updated["tags"], ["Prosjekt", "AI"])
        self.assertEqual(search_notes("prosjekt")[0]["id"], note["id"])
        self.assertEqual(list_notes()[0]["id"], note["id"])

    def test_metadata_rejects_non_text_tags(self):
        note = database.add_memory_note("Et notat")
        with self.assertRaises(ValueError):
            update_metadata(note["id"], ["gyldig", 123], False)

    def test_missing_note_returns_none(self):
        self.assertIsNone(update_metadata(9999, [], False))

    def test_search_requires_a_bounded_query(self):
        for query in ("", " ", "x" * 101):
            with self.subTest(query=query):
                with self.assertRaises(ValueError):
                    search_notes(query)


if __name__ == "__main__":
    unittest.main()
