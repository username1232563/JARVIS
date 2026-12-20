import os
import tempfile
import unittest
from unittest.mock import patch

from backend.app import workspace


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"LOCALAPPDATA": self.temp_dir.name})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.temp_dir.cleanup()

    def test_create_list_and_read_text_file(self):
        created = workspace.create_text_file("notater.txt", "Hei JARVIS")
        self.assertEqual(created["name"], "notater.txt")
        self.assertEqual(workspace.list_text_files(), [{"name": "notater.txt", "size": 10}])
        self.assertEqual(workspace.read_text_file("notater.txt")["content"], "Hei JARVIS")

    def test_existing_file_is_never_overwritten(self):
        workspace.create_text_file("notater.txt", "Original")
        with self.assertRaises(FileExistsError):
            workspace.create_text_file("notater.txt", "Ny tekst")
        self.assertEqual(workspace.read_text_file("notater.txt")["content"], "Original")

    def test_rejects_traversal_and_non_text_names(self):
        for name in ("../hemmelig.txt", "sub/mappe.txt", "bilde.png", "..txt"):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    workspace.create_text_file(name, "innhold")

    def test_rejects_empty_and_oversized_content(self):
        with self.assertRaises(ValueError):
            workspace.create_text_file("tom.txt", "   ")
        with self.assertRaises(ValueError):
            workspace.create_text_file("stor.txt", "x" * (workspace.MAX_FILE_BYTES + 1))

    def test_search_finds_case_insensitive_matches_with_line_numbers(self):
        workspace.create_text_file("plan.txt", "Første linje\nJARVIS skal søke\nSiste linje")
        self.assertEqual(workspace.search_text_files("jarvis"), [{"name": "plan.txt", "line": 2, "snippet": "JARVIS skal søke"}])

    def test_search_rejects_empty_and_overlong_query(self):
        for query in ("", " " , "x" * 101):
            with self.subTest(query=query):
                with self.assertRaises(ValueError):
                    workspace.search_text_files(query)

    def test_missing_file_is_reported(self):
        with self.assertRaises(FileNotFoundError):
            workspace.read_text_file("mangler.txt")


if __name__ == "__main__":
    unittest.main()
