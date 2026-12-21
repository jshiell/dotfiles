import json
import unittest
from pathlib import Path

PROFILES = Path(__file__).parent.parent / "nono" / "profiles"
SECRET_VARIABLES = ["*_TOKEN", "*_API_KEY", "*_ACCESS_KEY*", "*SECRET*", "*PASSWORD*", "*_PAT"]


def load(name):
    return json.loads((PROFILES / f"{name}.json").read_text())


class CommandsAndVariablesTest(unittest.TestCase):
    PROFILE_NAMES = ("claude-code-local", "claude-code-sandbox")

    def test_op_is_denied_on_macos(self):
        commands = load("claude-code-local")["command_policies"]["commands"]
        self.assertEqual(commands["op"], {"from": {"session": "deny"}})

    def test_no_command_policies_apply_on_linux(self):
        # Any command policy on Linux stops programs outside PATH running, git's helpers included.
        self.assertNotIn("command_policies", load("claude-code-sandbox"))

    def test_secret_variables_are_stripped_whatever_their_case(self):
        for name in self.PROFILE_NAMES:
            with self.subTest(name):
                environment = load(name)["environment"]
                self.assertEqual(environment["deny_vars"], SECRET_VARIABLES)
                self.assertIs(environment["case_insensitive_vars"], True)


class ManagedSettingsAccessTest(unittest.TestCase):
    def test_linux_sandbox_can_read_the_settings_and_hook(self):
        # nono allows only named files in /etc on Linux.
        self.assertIn("/etc/claude-code", load("claude-code-sandbox")["filesystem"]["read"])


class SecretFilesTest(unittest.TestCase):
    def setUp(self):
        self.profile = load("claude-code-local")

    def test_secret_files_are_denied_on_macos(self):
        env_files = (
            ".env",
            ".envrc",
            ".env.local",
            ".env.*.local",
            ".env.development",
            ".env.dev",
            ".env.test",
            ".env.staging",
            ".env.production",
            ".env.prod",
        )
        self.assertCountEqual(
            self.profile["platform_overrides"]["macos"]["filesystem"]["deny"],
            [f"$WORKDIR/**/{name}" for name in env_files]
            + [
                "$HOME/.gradle/gradle.properties",
                "$HOME/.m2/settings.xml",
                "$HOME/.m2/settings-security.xml",
                "$HOME/.pypirc",
            ],
        )

    def test_no_file_denies_apply_on_linux(self):
        # Landlock cannot deny a file inside an allowed folder, and nono would not start.
        self.assertNotIn("deny", self.profile["filesystem"])
        self.assertNotIn("linux", self.profile["platform_overrides"])


if __name__ == "__main__":
    unittest.main()
