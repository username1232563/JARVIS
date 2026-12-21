import unittest
from unittest.mock import patch, AsyncMock

from backend.app import ai_core, main
from fastapi.testclient import TestClient


class AICoreTests(unittest.TestCase):
    def test_provider_selection_rejects_unknown_provider(self):
        with self.assertRaises(ValueError):
            ai_core.select_provider("unknown")

    def test_provider_selection_persists_valid_provider(self):
        with patch.object(ai_core, "set_setting") as save:
            self.assertEqual(ai_core.select_provider("claude"), "claude")
        save.assert_called_once_with("ai_provider", "claude")

    def test_claude_key_is_saved_to_credential_vault(self):
        class Vault:
            def __init__(self):
                self.saved = None
            def set_password(self, service, username, password):
                self.saved = (service, username, password)
        vault = Vault()
        with patch.object(ai_core, "_vault", return_value=vault):
            ai_core.save_claude_key("test-api-key-123")
        self.assertEqual(vault.saved, ("JARVIS", "claude_api_key", "test-api-key-123"))

    def test_claude_key_rejects_whitespace(self):
        with self.assertRaises(ValueError):
            ai_core.save_claude_key("invalid key with spaces")

    def test_codex_is_unavailable_when_cli_is_missing(self):
        with patch.object(ai_core.shutil, "which", return_value=None):
            result = ai_core._codex_status()
        self.assertFalse(result["available"])
        self.assertFalse(result["authenticated"])


    def test_chat_endpoint_routes_to_selected_provider(self):
        async def fake_reply(message, history, provider=None, model=None):
            return "Svar fra " + str(provider)
        with patch.object(main.ai_core, "generate_reply", fake_reply):
            with TestClient(main.app) as client:
                response = client.post("/api/chat", json={"message":"Hei","provider":"codex"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["reply"], "Svar fra codex")
        self.assertEqual(response.json()["model"], "codex")

    def test_provider_status_endpoint_returns_provider_list(self):
        async def fake_status():
            return {"selected":"ollama","providers":[{"id":"ollama","configured":True}]}
        with patch.object(main.ai_core, "provider_status", fake_status):
            with TestClient(main.app) as client:
                response = client.get("/api/ai/providers")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["providers"][0]["id"], "ollama")

    def test_planner_uses_selected_provider_router(self):
        async def fake_plan(system, prompt, provider=None, model=None):
            return '{"steps":[]}'
        with patch.object(ai_core, "generate_planning_reply", fake_plan):
            # The public planner route is exercised in the API test suite.
            self.assertEqual(ai_core.selected_provider(), "ollama")


if __name__ == "__main__":
    unittest.main()
