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
SKILL_LINKS = [".claude/skills/verify", ".agents/skills/verify", ".codex/skills/verify"]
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

    def install_then_delete_sources(self):
        self.make("install")
        (self.copy / "agents/agent-definitions/reader.md").unlink()
        (self.copy / "agents/command-definitions/merge.md").unlink()
        shutil.rmtree(self.copy / "agents/skills/verify")
        (self.copy / "nono/profiles/opencode-sandbox.json").unlink()
        return GENERATED_LINKS + SKILL_LINKS + [".config/nono/profiles/opencode-sandbox.json"]

    def add_things_that_are_not_ours(self):
        """Fills the skill folder with things that only look like links of ours to deleted files."""
        skills = ".claude/skills"
        (self.home / skills / "my-own").mkdir(parents=True)
        similar_folder = self.copy.with_name(self.copy.name + "-old") / "agents/skills/similar"
        similar_folder.mkdir(parents=True)
        self.link(f"{skills}/similar", similar_folder)
        self.link(f"{skills}/relative", "../../../dotfiles/agents/skills/relative")
        self.link(f"{skills}/dotted", f"{self.copy}/../elsewhere/dotted")
        self.link(f"{skills}/my-alias", self.copy / "agents/skills/verify")
        (self.copy / "private/unmanaged").mkdir(parents=True)
        self.link(f"{skills}/unmanaged", self.copy / "private/unmanaged")
        return [f"{skills}/{name}" for name in ("my-own", "similar", "relative", "dotted", "my-alias", "unmanaged")]

    def test_install_removes_links_to_deleted_files(self):
        stale = self.install_then_delete_sources()

        lines = self.make("install").splitlines()

        for name in stale:
            with self.subTest(name=name):
                self.assertFalse(os.path.lexists(self.home / name), "still there")
                self.assertIn(f"Removing {self.home / name} (no longer in this repo)", lines)

    def test_install_keeps_things_that_are_not_ours(self):
        kept = self.add_things_that_are_not_ours()

        self.make("install")

        for name in kept:
            with self.subTest(name=name):
                self.assertTrue(os.path.lexists(self.home / name), "removed")

    def test_dry_run_changes_nothing(self):
        self.install_then_delete_sources()
        shutil.copy2(REPO / "agents/command-definitions/next.md", self.copy / "agents/command-definitions")
        root = self.copy.parent
        before = sorted(root.rglob("*"))

        self.make("-n", "install")

        self.assertEqual(sorted(root.rglob("*")), before)

    def test_uninstall_leaves_links_to_somewhere_else(self):
        mine = self.elsewhere / "vimrc"
        self.write_old_file(mine)
        missing = self.elsewhere / "missing"
        self.link(".vimrc", mine)
        self.link(".zshrc", missing)

        lines = self.make("uninstall").splitlines()

        self.assertIn(f"Leaving {self.home}/.vimrc (links to {mine})", lines)
        self.assertIn(f"Leaving {self.home}/.zshrc (links to {missing})", lines)
        self.assertTrue((self.home / ".vimrc").is_symlink(), "working link removed")
        self.assertTrue((self.home / ".zshrc").is_symlink(), "broken link removed")

    def test_uninstall_removes_our_links_and_leaves_real_files(self):
        self.write_old_file(self.home / ".curlrc")
        self.make("install")
        (self.copy / "starship.toml").unlink()

        self.make("uninstall")

        left = [path for path in self.home.rglob("*") if path.is_symlink() or path.is_file()]
        self.assertEqual(left, [self.home / ".curlrc"])

    def test_uninstall_removes_links_to_deleted_files(self):
        stale = self.install_then_delete_sources()

        lines = self.make("uninstall").splitlines()

        for name in stale:
            with self.subTest(name=name):
                self.assertFalse(os.path.lexists(self.home / name), "still there")
                self.assertIn(f"Removing {self.home / name} (no longer in this repo)", lines)

    def test_status_shows_links_to_somewhere_else(self):
        mine = self.elsewhere / "vimrc"
        self.write_old_file(mine)
        missing = self.elsewhere / "missing"
        self.link(".vimrc", mine)
        self.link(".zshrc", missing)

        lines = self.make("status").splitlines()

        self.assertIn(f"other {self.home}/.vimrc -> {mine}", lines)
        self.assertIn(f"other {self.home}/.zshrc -> {missing} (target missing)", lines)

    def test_status_shows_our_links_and_real_files(self):
        self.write_old_file(self.home / ".curlrc")
        self.link(".vimrc", self.copy / "vim/vimrc")
        self.link(".zshrc", self.copy / "missing")

        lines = self.make("status").splitlines()

        self.assertIn(f"  ok  {self.home}/.vimrc -> {self.copy}/vim/vimrc", lines)
        self.assertIn(f"dead  {self.home}/.zshrc -> {self.copy}/missing (target missing)", lines)
        self.assertIn(f" err  {self.home}/.curlrc (exists but is not a symlink)", lines)
        self.assertIn(f"miss  {self.home}/.gitconfig", lines)

    def test_status_shows_links_to_deleted_files(self):
        stale = self.install_then_delete_sources()

        lines = self.make("status").splitlines()

        for name in stale:
            with self.subTest(name=name):
                path = self.home / name
                self.assertIn(f" old  {path} -> {os.readlink(path)} (no longer in this repo)", lines)

    def test_status_does_not_call_your_own_things_old(self):
        self.add_things_that_are_not_ours()

        self.assertNotIn(" old  ", self.make("status"))

    def test_uninstall_keeps_things_that_are_not_ours(self):
        kept = self.add_things_that_are_not_ours()

        self.make("uninstall")

        for name in kept:
            with self.subTest(name=name):
                self.assertTrue(os.path.lexists(self.home / name), "removed")


if __name__ == "__main__":
    unittest.main()
