import unittest

from backend.app.voice_commands import parse_local_action


class VoiceCommandTests(unittest.TestCase):
    def test_norwegian_app_intents(self):
        self.assertEqual(parse_local_action("Kan du åpne kalkulator?")["payload"]["app_id"], "calculator")
        self.assertEqual(parse_local_action("Åpne Notisblokk")["payload"]["app_id"], "notepad")
        self.assertEqual(parse_local_action("Hei JARVIS, start Paint!")["payload"]["app_id"], "paint")

    def test_english_and_folder_intents(self):
        self.assertEqual(parse_local_action("Open file explorer")["payload"]["app_id"], "explorer")
        self.assertEqual(parse_local_action("Åpne Nedlastinger")["payload"]["folder_id"], "downloads")
        self.assertEqual(parse_local_action("Open Documents")["payload"]["folder_id"], "documents")

    def test_unknown_or_dangerous_intents_are_not_actions(self):
        self.assertIsNone(parse_local_action("delete all my files"))
        self.assertIsNone(parse_local_action("open powershell"))
        self.assertIsNone(parse_local_action("send a message to everyone"))
        self.assertIsNone(parse_local_action("what is a calculator?"))


if __name__ == "__main__":
    unittest.main()
