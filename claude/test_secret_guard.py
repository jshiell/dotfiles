import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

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


class AllowTest(HookTestCase):
    def test_harmless_read_is_allowed(self):
        self.assert_allowed("Read", file_path="/work/README.md")


if __name__ == "__main__":
    unittest.main()
