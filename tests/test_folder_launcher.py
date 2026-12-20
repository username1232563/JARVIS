import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.app import database
from backend.app.app_launcher import open_approved_folder, list_approved_folders
from backend.app.main import app
from fastapi.testclient import TestClient


class FolderLauncherTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"LOCALAPPDATA": self.temp_dir.name})
        self.env.start()
        self.home = Path(self.temp_dir.name) / "home"
        (self.home / "Downloads").mkdir(parents=True)
        database.initialize()

    def tearDown(self):
        self.env.stop()
        self.temp_dir.cleanup()

    @patch("backend.app.app_launcher.subprocess.Popen")
    def test_folder_launch_uses_fixed_explorer_arguments(self, popen):
        with patch("backend.app.app_launcher.os.name", "nt"), patch("backend.app.app_launcher.Path.home", return_value=self.home):
            result = open_approved_folder("downloads")
        self.assertEqual(result["status"], "opened")
        self.assertEqual(popen.call_args.args[0], ["explorer.exe", str(self.home / "Downloads")])
        self.assertFalse(popen.call_args.kwargs["shell"])

    def test_unknown_folder_is_rejected(self):
        with patch("backend.app.app_launcher.os.name", "nt"), patch("backend.app.app_launcher.Path.home", return_value=self.home):
            with self.assertRaises(ValueError):
                open_approved_folder("system32")

    def test_folder_list_only_exposes_predefined_locations(self):
        with patch("backend.app.app_launcher.Path.home", return_value=self.home):
            folders = list_approved_folders()
        self.assertEqual([item["id"] for item in folders], ["desktop", "documents", "downloads"])
        self.assertTrue(folders[2]["available"])

    def test_folder_api_creates_approval_task_without_arbitrary_path(self):
        database.set_skill_enabled("app_launcher", True)
        with TestClient(app) as client:
            response = client.post("/api/tasks", json={"task_type": "open_folder", "folder_id": "downloads"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["task"]["status"], "awaiting_approval")
        self.assertIn('"folder_id": "downloads"', response.json()["task"]["payload"])

    @patch("backend.app.database.open_approved_folder", return_value={"name": "Nedlastinger", "status": "opened"})
    def test_folder_task_requires_approval(self, open_folder):
        database.set_skill_enabled("app_launcher", True)
        task = database.create_task("open_folder", "Åpne Nedlastinger", '{"folder_id":"downloads"}')
        self.assertEqual(task["status"], "awaiting_approval")
        completed = database.approve_task(task["id"])
        self.assertEqual(completed["status"], "completed")
        open_folder.assert_called_once_with("downloads")


if __name__ == "__main__":
    unittest.main()
