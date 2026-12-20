import unittest
from types import SimpleNamespace
from unittest.mock import patch

from backend.app import system_status, main
from fastapi.testclient import TestClient


class SystemStatusTests(unittest.TestCase):
    @patch.object(system_status, "_gpu_status", return_value=None)
    @patch.object(system_status.shutil, "disk_usage", return_value=SimpleNamespace(total=100 * 1024**3, used=40 * 1024**3, free=60 * 1024**3))
    @patch.object(system_status.psutil, "virtual_memory", return_value=SimpleNamespace(total=16 * 1024**3, available=8 * 1024**3, percent=50.0))
    @patch.object(system_status.psutil, "cpu_percent", return_value=12.5)
    @patch.object(system_status.psutil, "cpu_count", return_value=12)
    def test_returns_local_metrics_without_gpu(self, _cpu_count, _cpu_percent, _memory, _disk, _gpu):
        result = system_status.get_system_status()
        self.assertEqual(result["cpu_percent"], 12.5)
        self.assertEqual(result["logical_cpus"], 12)
        self.assertEqual(result["memory"]["total_gb"], 16.0)
        self.assertEqual(result["disk"]["percent"], 40.0)
        self.assertIsNone(result["gpu"])

    def test_system_endpoint_is_disabled_until_skill_is_enabled(self):
        with patch.object(main, "is_skill_enabled", return_value=False):
            with TestClient(main.app) as client:
                response = client.get("/api/system/status")
        self.assertEqual(response.status_code, 403)

    def test_system_endpoint_returns_metrics_when_enabled(self):
        with patch.object(main, "is_skill_enabled", return_value=True), patch.object(main, "get_system_status", return_value={"cpu_percent": 5.0}):
            with TestClient(main.app) as client:
                response = client.get("/api/system/status")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["cpu_percent"], 5.0)

    @patch.object(system_status.subprocess, "run")
    def test_nvidia_query_uses_fixed_read_only_arguments(self, run):
        run.return_value = SimpleNamespace(stdout="NVIDIA GeForce RTX 4060, 22, 4096, 8192\n")
        result = system_status._gpu_status()
        self.assertEqual(result["name"], "NVIDIA GeForce RTX 4060")
        self.assertEqual(result["memory_total_mb"], 8192)
        self.assertEqual(run.call_args.args[0][0], "nvidia-smi")

    @patch.object(system_status.subprocess, "run", side_effect=FileNotFoundError)
    def test_missing_nvidia_driver_tool_is_non_fatal(self, _run):
        self.assertIsNone(system_status._gpu_status())


if __name__ == "__main__":
    unittest.main()
