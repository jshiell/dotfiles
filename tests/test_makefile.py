import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


class GeneratorTest(unittest.TestCase):
    def test_modules_beside_the_generator_are_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder).resolve()
            shutil.copy(REPO / "Makefile", copy)
            shutil.copytree(REPO / "agents", copy / "agents", ignore=shutil.ignore_patterns("build", "__pycache__"))
            marker = copy / "planted-module-ran"
            (copy / "agents/scripts/argparse.py").write_text(f"open({str(marker)!r}, 'w').close()\n")
            commands = [f"agents/build/{tool}-commands/merge.md" for tool in ("claude", "opencode", "codex")]
            agents = [
                "agents/build/claude-agents/implementation.md",
                "agents/build/opencode-agents/implementation.md",
                "agents/build/codex-agents/implementation.toml",
            ]

            for target in commands + agents:
                with self.subTest(target=target):
                    marker.unlink(missing_ok=True)
                    result = subprocess.run(
                        ["make", str(copy / target)], cwd=copy, capture_output=True, text=True,
                    )
                    self.assertFalse(marker.exists(), "the planted module ran")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertTrue((copy / target).exists())


if __name__ == "__main__":
    unittest.main()
