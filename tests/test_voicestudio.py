import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from backend.app import main


class VoiceStudioApiTests(unittest.TestCase):
    def test_status_reports_local_service_state(self):
        with patch.object(main.voicestudio, "status", return_value={
            "available": True, "url": "http://127.0.0.1:3900",
            "profile_id": "profile-1", "enabled": True, "models": 1
        }):
            with TestClient(main.app) as client:
                response = client.get("/api/voice/voicestudio/status")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["available"])
        self.assertEqual(response.json()["profile_id"], "profile-1")

    def test_settings_save_profile_and_enabled_state(self):
        with patch.object(main.voicestudio, "save_profile_id") as save_profile, patch.object(main.voicestudio, "set_enabled") as enable:
            with TestClient(main.app) as client:
                response = client.post("/api/voice/voicestudio/settings", json={
                    "profile_id": "profile-abc", "enabled": True
                })
        self.assertEqual(response.status_code, 200)
        save_profile.assert_called_once_with("profile-abc")
        enable.assert_called_once_with(True)

    def test_speak_returns_audio_from_local_voice_studio(self):
        with patch.object(main.voicestudio, "is_enabled", return_value=True), patch.object(main.voicestudio, "synthesize", return_value=b"RIFFfake"):
            with TestClient(main.app) as client:
                response = client.post("/api/voice/voicestudio/speak", json={"text": "Hei JARVIS"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "audio/wav")
        self.assertEqual(response.content, b"RIFFfake")

    def test_speak_requires_voice_studio_to_be_enabled(self):
        with patch.object(main.voicestudio, "is_enabled", return_value=False), patch.object(main.voicestudio, "synthesize") as synthesize:
            with TestClient(main.app) as client:
                response = client.post("/api/voice/voicestudio/speak", json={"text": "Hei"})
        self.assertEqual(response.status_code, 409)
        synthesize.assert_not_called()


if __name__ == "__main__":
    unittest.main()
