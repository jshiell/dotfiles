import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from secret_cases import HARMLESS_FILES, SECRET_FILES

HOOK = Path(__file__).with_name("secret_guard.py")


class HookTestCase(unittest.TestCase):
    """Runs the hook the way it is installed: one file, system Python, isolated."""

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.installed = shutil.copy(HOOK, folder.name)

    def run_hook(self, tool_name, **tool_input):
        call = {"tool_name": tool_name, "tool_input": tool_input}
        return subprocess.run(
            ["/usr/bin/python3", "-I", self.installed],
            input=json.dumps(call),
            capture_output=True,
            text=True,
            timeout=30,
        )

    def assert_allowed(self, tool_name, **tool_input):
        result = self.run_hook(tool_name, **tool_input)
        self.assertEqual((result.returncode, result.stdout), (0, ""), result.stderr)

    def assert_refused(self, tool_name, **tool_input):
        result = self.run_hook(tool_name, **tool_input)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout, "allowed")
        decision = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(decision["permissionDecision"], "deny")
        return decision["permissionDecisionReason"]


class SecretFileTest(HookTestCase):
    def test_file_tools_are_refused(self):
        for rule, example in SECRET_FILES:
            path = os.path.expanduser(example)
            for tool, field in (("Read", "file_path"), ("Edit", "file_path"), ("Write", "file_path"), ("Grep", "path")):
                with self.subTest(rule=rule, tool=tool):
                    self.assert_refused(tool, **{field: path})

    def test_other_spellings_of_a_secret_path_are_refused(self):
        home = os.path.expanduser("~")
        for tool_input in (
            {"file_path": "/work/.ENV"},
            {"file_path": "/work/app/../.env"},
            {"file_path": home + "/.aws/../.netrc"},
        ):
            with self.subTest(**tool_input):
                self.assert_refused("Read", **tool_input)

    def test_searching_a_secret_folder_is_refused(self):
        for folder in ("~/.aws", "~/.kube/", "~/.config/op"):
            with self.subTest(folder=folder):
                self.assert_refused("Grep", pattern="x", path=os.path.expanduser(folder))

    def test_harmless_files_are_allowed(self):
        for example in HARMLESS_FILES:
            with self.subTest(path=example):
                self.assert_allowed("Read", file_path=os.path.expanduser(example))

    def test_grep_glob_that_picks_up_secrets_is_refused(self):
        for glob in (".env", ".env*", "**/.env.local", "*.key", "*.{key,crt}"):
            with self.subTest(glob=glob):
                self.assert_refused("Grep", pattern="x", glob=glob)

    def test_ordinary_grep_glob_is_allowed(self):
        for glob in ("*.py", "*.{ts,tsx}", "**/*.md", "*.pem", "*"):
            with self.subTest(glob=glob):
                self.assert_allowed("Grep", pattern="x", glob=glob)


class AllowTest(HookTestCase):
    def test_harmless_read_is_allowed(self):
        self.assert_allowed("Read", file_path="/work/README.md")


if __name__ == "__main__":
    unittest.main()
