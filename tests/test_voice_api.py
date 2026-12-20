import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from backend.app import main


class VoiceApiTests(unittest.TestCase):
    def test_lists_local_voices_and_saved_selection(self):
        with patch.object(main, "list_voices", return_value=[{"id": "voice-1", "name": "Norwegian"}]), patch.object(main, "get_setting", return_value="voice-1"):
            with TestClient(main.app) as client:
                response = client.get("/api/voice/voices")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["selected_voice"], "voice-1")
        self.assertEqual(response.json()["voices"][0]["name"], "Norwegian")

    def test_voice_selection_is_validated_by_local_adapter(self):
        with patch.object(main, "set_voice") as save:
            with TestClient(main.app) as client:
                response = client.post("/api/voice/selection", json={"voice_id": "voice-1"})
        self.assertEqual(response.status_code, 200)
        save.assert_called_once_with("voice-1")

    def test_speak_passes_selected_voice_to_local_engine(self):
        with patch.object(main, "speak_text") as speak:
            with TestClient(main.app) as client:
                response = client.post("/api/voice/speak", json={"text": "Hei", "voice_id": "voice-1"})
        self.assertEqual(response.status_code, 200)
        speak.assert_called_once_with("Hei", "voice-1")


if __name__ == "__main__":
    unittest.main()
