import unittest
from unittest.mock import AsyncMock, patch

from backend.app import ai_core


class FakeResponse:
    def raise_for_status(self):
        return None


class FakeClient:
    def __init__(self):
        self.post = AsyncMock(return_value=FakeResponse())


class JarvisModelTests(unittest.IsolatedAsyncioTestCase):
    async def test_build_creates_named_model_from_active_base_and_selects_it(self):
        client = FakeClient()
        with patch.object(ai_core, "get_active_model", return_value="gpt-oss:20b"), \
             patch.object(ai_core, "get_http_client", return_value=client), \
             patch.object(ai_core, "set_active_model") as set_active:
            result = await ai_core.create_jarvis_model()

        self.assertEqual(result["name"], "jarvis-assistant:latest")
        self.assertEqual(result["base_model"], "gpt-oss:20b")
        set_active.assert_called_once_with("jarvis-assistant:latest")
        payload = client.post.await_args.kwargs["json"]
        self.assertEqual(payload["from"], "gpt-oss:20b")
        self.assertEqual(payload["model"], "jarvis-assistant:latest")
        self.assertIn("godkjenning", payload["system"].lower())

    async def test_build_rejects_jarvis_as_its_own_base(self):
        with patch.object(ai_core, "get_active_model", return_value="jarvis-assistant:latest"):
            with self.assertRaises(ValueError):
                await ai_core.create_jarvis_model()


if __name__ == "__main__":
    unittest.main()
