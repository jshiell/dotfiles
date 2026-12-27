import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ZSH_DIR = REPO / "zsh"

STUB_OP = """#!/bin/sh
echo "$2" >> "$HOME/op-calls"
case "$2" in
    *api-uri) echo http://stub ;;
    *) echo stub-token ;;
esac
"""
STUB_HASS_CLI = """#!/bin/sh
echo "server=$HASS_SERVER token=$HASS_TOKEN"
printf 'arg=%s\\n' "$@"
"""


def write_stub(path, text):
    path.write_text(text)
    path.chmod(0o755)


class HassCliTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        write_stub(self.home / "op", STUB_OP)
        write_stub(self.home / "hass-cli", STUB_HASS_CLI)

    def run_zsh(self, script, **variables):
        env = {"HOME": str(self.home), "PATH": f"{self.home}:{os.defpath}", **variables}
        result = subprocess.run(
            ["zsh", "-fc", f'source "$1"\n{script}', "-", str(ZSH_DIR / "hass.zsh")],
            env=env, capture_output=True, text=True, check=True,
        )
        return result.stdout.splitlines()

    def op_calls(self):
        log = self.home / "op-calls"
        return log.read_text().splitlines() if log.exists() else []

    def test_token_does_not_reach_other_programs(self):
        output = self.run_zsh("hass-cli info >/dev/null; env")

        self.assertIn(f"HOME={self.home}", output)
        self.assertEqual([line for line in output if "HASS_" in line], [])

    def test_hass_cli_gets_the_values_and_its_arguments(self):
        output = self.run_zsh("hass-cli 'a b' c")

        self.assertEqual(output, ["server=http://stub token=stub-token", "arg=a b", "arg=c"])

    def test_values_are_read_once_per_shell(self):
        output = self.run_zsh("hass-cli one; hass-cli two")

        self.assertEqual(output.count("server=http://stub token=stub-token"), 2)
        self.assertEqual(len(self.op_calls()), 2)

    def test_values_already_set_are_used(self):
        output = self.run_zsh("hass-cli info", HASS_SERVER="http://mine", HASS_TOKEN="mine")

        self.assertEqual(output[0], "server=http://mine token=mine")
        self.assertEqual(self.op_calls(), [])


class LoadOrderTest(unittest.TestCase):
    def test_homebrew_file_loads_first(self):
        files = list(ZSH_DIR.glob("*.zsh"))
        homebrew = [f.name for f in files if "HOMEBREW_BASE_PATH=" in f.read_text()]
        numbered = [f.name for f in files if f.name[0].isdigit()]
        self.assertEqual(len(homebrew), 1)
        self.assertEqual(numbered, homebrew)

        locales = subprocess.run(["locale", "-a"], capture_output=True, text=True, check=True).stdout.split()
        script = 'cd "$1"; shift; for LC_ALL; do files=(*.zsh); print -r -- "$LC_ALL $files[1]"; done'
        first_files = subprocess.run(
            ["zsh", "-fc", script, "-", str(ZSH_DIR), *locales], capture_output=True, text=True, check=True,
        ).stdout.splitlines()
        self.assertEqual(first_files, [f"{locale} {homebrew[0]}" for locale in locales])


def git_setting(name):
    result = subprocess.run(
        ["git", "config", "-f", str(REPO / "gitconfig"), "--get", name], capture_output=True, text=True,
    )
    return result.stdout.rstrip("\n")


class GitConfigTest(unittest.TestCase):
    def test_conflicts_show_the_original_text(self):
        self.assertEqual(git_setting("merge.conflictStyle"), "diff3")

    def test_merges_leave_no_backup_files(self):
        self.assertEqual(git_setting("mergetool.keepBackup"), "false")

    def test_intellij_gets_file_names_with_spaces_whole(self):
        # Swap out whatever program is named, so this never opens the real one.
        command, swaps = re.subn(r"'[^']*'", "print_arguments", git_setting("mergetool.intellij.cmd"), count=1)
        self.assertEqual(swaps, 1)
        self.assertTrue(command.startswith("print_arguments "), command)

        script = "print_arguments() { printf '%s\\n' \"$@\"; }\n" + command
        files = {"LOCAL": "my local", "REMOTE": "remote", "BASE": "base", "MERGED": "my merged"}
        result = subprocess.run(
            ["sh", "-c", script], env={"PATH": os.defpath, **files}, capture_output=True, text=True, check=True,
        )
        self.assertEqual(result.stdout.splitlines(), ["merge", "my local", "remote", "base", "my merged"])


if __name__ == "__main__":
    unittest.main()
