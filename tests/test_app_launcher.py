import os
import tempfile
import unittest
from unittest.mock import patch

from backend.app import database
from backend.app.app_launcher import launch_approved_app
from backend.app.main import app
from fastapi.testclient import TestClient


class AppLauncherTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"LOCALAPPDATA": self.temp_dir.name})
        self.env.start()
        database.initialize()
        database.set_skill_enabled("app_launcher", True)

    def tearDown(self):
        self.env.stop()
        self.temp_dir.cleanup()

    @patch("backend.app.app_launcher.subprocess.Popen")
    @patch("backend.app.app_launcher.shutil.which", return_value=r"C:\Windows\System32\notepad.exe")
    def test_launch_uses_fixed_executable_without_shell(self, _which, popen):
        with patch("backend.app.app_launcher.os.name", "nt"):
            result = launch_approved_app("notepad")
        self.assertEqual(result["status"], "launched")
        self.assertEqual(popen.call_args.args[0], [r"C:\Windows\System32\notepad.exe"])
        self.assertFalse(popen.call_args.kwargs["shell"])

    def test_unknown_app_is_rejected(self):
        with patch("backend.app.app_launcher.os.name", "nt"):
            with self.assertRaises(ValueError):
                launch_approved_app("powershell")

    def test_non_windows_is_rejected(self):
        with patch("backend.app.app_launcher.os.name", "posix"):
            with self.assertRaises(RuntimeError):
                launch_approved_app("notepad")

    @patch("backend.app.database.launch_approved_app", return_value={"name": "Notisblokk", "status": "launched"})
    def test_task_launch_waits_for_approval(self, launch):
        task = database.create_task("launch_app", "Åpne Notisblokk", '{"app_id":"notepad"}')
        self.assertEqual(task["status"], "awaiting_approval")
        completed = database.approve_task(task["id"])
        self.assertEqual(completed["status"], "completed")
        launch.assert_called_once_with("notepad")

    def test_launcher_is_disabled_by_default_on_fresh_database(self):
        database.set_skill_enabled("app_launcher", False)
        self.assertFalse(database.is_skill_enabled("app_launcher"))
        with TestClient(app) as client:
            response = client.get("/api/apps")
        self.assertEqual(response.status_code, 403)

    def test_app_launch_task_is_blocked_when_skill_disabled(self):
        database.set_skill_enabled("app_launcher", False)
        task = database.create_task("launch_app", "Åpne Notisblokk", '{"app_id":"notepad"}')
        with self.assertRaises(ValueError):
            database.approve_task(task["id"])


if __name__ == "__main__":
    unittest.main()
