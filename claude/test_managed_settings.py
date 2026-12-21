import json
import unittest
from pathlib import Path

from secret_cases import SECRET_COMMANDS, SECRET_FILES

SETTINGS = Path(__file__).with_name("managed-settings.json")


class ManagedSettingsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.settings = json.loads(SETTINGS.read_text())

    def test_denies_exactly_the_listed_secrets(self):
        expected = [f"Read({rule})" for rule, _ in SECRET_FILES]
        expected += [f"Bash({rule})" for rule, _ in SECRET_COMMANDS]
        self.assertCountEqual(self.settings["permissions"]["deny"], expected)

    def test_runs_the_installed_hook_and_blocks_if_it_fails(self):
        (entry,) = self.settings["hooks"]["PreToolUse"]
        self.assertEqual(entry["matcher"], "Bash|Monitor|Read|Edit|Write|Grep")
        self.assertEqual(
            entry["hooks"],
            [
                {
                    "type": "command",
                    "command": "/usr/bin/python3",
                    "args": ["-I", "/etc/claude-code/claude-secret-guard"],
                    "timeout": 10,
                    "onFailure": "block",
                }
            ],
        )


if __name__ == "__main__":
    unittest.main()
