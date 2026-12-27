import os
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


AGENT_LINKS = [".claude/agents/reader.md", ".config/opencode/agents/reader.md", ".codex/agents/reader.toml"]
COMMAND_LINKS = [".claude/commands/merge.md", ".config/opencode/commands/merge.md", ".codex/prompts/merge.md"]
GENERATED_LINKS = AGENT_LINKS + COMMAND_LINKS
LONG_AGO = 946684800  # 2000-01-01, older than anything in the repo


class LinksTest(unittest.TestCase):
    """Runs make in a small copy of the repo, with a temporary home folder."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name).resolve()
        self.copy = root / "dotfiles"
        self.home = root / "home"
        self.elsewhere = root / "elsewhere"
        for path in (self.copy, self.home, self.elsewhere):
            path.mkdir()
        self.copy_link_sources()

    def copy_link_sources(self):
        files = [
            "Makefile", "allowed_signers", "curlrc", "gitconfig", "gitconfig.linux", "gitconfig.macos",
            "starship.toml", "vim/vimrc", "zsh/zshrc", "mise/config.toml", "agents/instructions.md",
            "agents/scripts/generate-definition.py", "agents/agent-definitions/reader.md",
            "agents/command-definitions/merge.md",
        ]
        for file in files:
            (self.copy / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO / file, self.copy / file)
        for folder in ("ghostty", "helix", "zed", "nono/profiles", "agents/skills/verify"):
            shutil.copytree(REPO / folder, self.copy / folder)

    def make(self, *arguments):
        environment = {
            name: value for name, value in os.environ.items()
            if name not in ("MAKELEVEL", "MAKEFLAGS", "MFLAGS")
        }
        environment["HOME"] = str(self.home)
        result = subprocess.run(
            ["make", *arguments, f"HOME={self.home}"],
            cwd=self.copy, env=environment, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def write_old_file(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("mine\n")
        os.utime(path, (LONG_AGO, LONG_AGO))

    def link(self, name, target):
        path = self.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(target)
        return path

    def assert_links_to_generated_file(self, name):
        path = self.home / name
        self.assertTrue(path.is_symlink(), f"{name} is not a link")
        target = Path(os.readlink(path))
        self.assertEqual(target.parent.parent, self.copy / "agents/build")
        self.assertEqual(target.name, path.name)
        self.assertTrue(target.exists(), f"{target} does not exist")

    def test_install_keeps_your_own_agent_and_command_files(self):
        for name in GENERATED_LINKS:
            self.write_old_file(self.home / name)

        self.make("install")

        for name in GENERATED_LINKS:
            with self.subTest(name=name):
                self.assertFalse((self.home / name).is_symlink(), "replaced by a link")
                self.assertEqual((self.home / name).read_text(), "mine\n")

    def test_install_keeps_your_own_agent_and_command_links(self):
        mine = self.elsewhere / "mine.md"
        self.write_old_file(mine)
        for name in GENERATED_LINKS:
            self.link(name, mine)

        self.make("install")

        for name in GENERATED_LINKS:
            with self.subTest(name=name):
                self.assertEqual(os.readlink(self.home / name), str(mine))

    def test_install_links_missing_agents_and_commands(self):
        self.make("install")

        for name in GENERATED_LINKS:
            with self.subTest(name=name):
                self.assert_links_to_generated_file(name)

    def test_install_replaces_broken_agent_and_command_links(self):
        for name in GENERATED_LINKS:
            self.link(name, self.elsewhere / "missing.md")

        self.make("install")

        for name in GENERATED_LINKS:
            with self.subTest(name=name):
                self.assert_links_to_generated_file(name)

    def test_install_corrects_our_own_agent_and_command_links(self):
        old_target = self.copy / "agents/old-layout.md"
        self.write_old_file(old_target)
        for name in GENERATED_LINKS:
            self.link(name, old_target)

        self.make("install")

        for name in GENERATED_LINKS:
            with self.subTest(name=name):
                self.assert_links_to_generated_file(name)

    def test_install_updates_edited_agents_and_commands(self):
        self.make("install")
        for definition in ("agents/agent-definitions/reader.md", "agents/command-definitions/merge.md"):
            path = self.copy / definition
            path.write_text(path.read_text() + "\nNEWLY ADDED\n")
            later = path.stat().st_mtime + 60
            os.utime(path, (later, later))

        self.make("install")

        for name in GENERATED_LINKS:
            with self.subTest(name=name):
                self.assertIn("NEWLY ADDED", (self.home / name).read_text())

    def test_install_names_what_it_could_not_link(self):
        self.write_old_file(self.home / ".curlrc")
        mine = self.elsewhere / "vimrc"
        self.write_old_file(mine)
        self.link(".vimrc", mine)

        lines = self.make("install").splitlines()

        self.assertEqual(lines[-3:], [
            f"Not linked: {self.home}/.curlrc (exists but is not a symlink)",
            f"Not linked: {self.home}/.vimrc (links to {mine})",
            "Done, but 2 not linked.",
        ])

    def test_install_ends_with_done_when_everything_is_linked(self):
        self.assertEqual(self.make("install").splitlines()[-1], "Done.")


if __name__ == "__main__":
    unittest.main()
