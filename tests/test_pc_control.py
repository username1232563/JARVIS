import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient

from backend.app import main, pc_control


class PCControlPermissionTests(unittest.TestCase):
    def test_pc_action_requires_permission(self):
        with patch.object(main, "is_granted", return_value=False):
            with TestClient(main.app) as client:
                response = client.post("/api/pc-control/tasks", json={"kind":"click","x":20,"y":30})
        self.assertEqual(response.status_code, 403)

    def test_pc_action_is_queued_not_executed_immediately(self):
        with patch.object(main, "is_granted", return_value=True):
            with patch.object(main.pc_control, "status", return_value={"stopped":False}):
                with patch.object(main, "create_task", return_value={"id":12,"status":"awaiting_approval"}) as create:
                    with TestClient(main.app) as client:
                        response = client.post("/api/pc-control/tasks", json={"kind":"type","text":"Hei"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["task"]["status"], "awaiting_approval")
        create.assert_called_once()

    def test_execution_requires_explicit_permission(self):
        with patch.object(pc_control, "is_granted", return_value=False):
            with patch.object(pc_control, "get_setting", return_value="0"):
                with self.assertRaises(PermissionError):
                    pc_control.execute({"kind":"type","text":"Hei"})

    def test_execution_is_blocked_when_emergency_stop_is_active(self):
        with patch.object(pc_control, "is_granted", return_value=True):
            with patch.object(pc_control, "get_setting", return_value="1"):
                with self.assertRaises(PermissionError):
                    pc_control.execute({"kind":"type","text":"Hei"})


if __name__ == "__main__":
    unittest.main()
