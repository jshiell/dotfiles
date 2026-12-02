# Plan 1: Per-OS gitconfig includes for signing

## Problem

Ask: add two gitconfig includes, one for macOS and one for Linux, and move the signing key and `gpg.ssh.program` into them.

Findings:
- `gitconfig:4` holds `user.signingkey` (the macOS key) and `gitconfig:9` holds `gpg.ssh.program = /Applications/1Password.app/.../op-ssh-sign`, a macOS-only path.
- `Makefile:38` lists `$(HOME)/.gitconfig` in `LINKS`; its rule is at `Makefile:110-111` (`ln -sfn $(DOTFILES)/gitconfig $@`). `DOTFILES := $(shell pwd)` (`Makefile:1`). `LINKS` drives `install`, `uninstall` and `status`.
- Git has no OS-conditional include, so the platform file is chosen at install time.
- `allowed_signers` holds only the macOS public key; the Linux key is absent.
- `gitconfig:8` `allowedSignersFile = /Users/jsh/.ssh/allowed_signers` is an absolute macOS path, so Linux cannot verify signatures as it stands.
- No test suite exists and `docs/plans/` is new. TDD does not apply; each cycle names a shell check that must pass before its commit.
- `~/.gitconfig` is a symlink to this repo's `gitconfig`, so editing the repo edits the live config of the machine doing the work.
- Unverified assumptions (confirmed by the checks below, not before): git silently ignores a missing `include.path` target; git expands `~/` in `include.path` and in `allowedSignersFile`; plain `git config` follows includes while `--global`/`--file` do not.

## Decisions

1. **Selection mechanism: Makefile symlink.** `gitconfig` gets `[include] path = ~/.gitconfig.os`; `make install` links `~/.gitconfig.os` to `gitconfig.macos` or `gitconfig.linux` by `uname -s`. (User.)
2. **Linux `gpg.ssh.program`: unset.** `gitconfig.linux` has no `[gpg "ssh"] program`. (User.)
3. **Linux signing key:** `ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIHUotFP4qB3CGKOcd4KngqH0/ZiXz/VauzuKleYlT0Mj`. macOS keeps its existing key. (User.)
4. **Include goes at the end of `gitconfig`**, so the OS file can override later if needed; no conflicts today as the moved keys are deleted.
5. **Linux key added to `allowed_signers`** with the same `jamie@infernus.org namespaces="git"` format, so Linux-signed commits verify.
6. **`allowedSignersFile` made portable** (`~/.ssh/allowed_signers`) in its own commit, so Linux verification actually works. (User.)
7. **Unsupported OS: `make install` fails** with `Unsupported OS: <uname>`; `help`, `status` and `uninstall` keep working. The guard lives in the recipe, not at parse time, so no `$(error)` fires for other targets. (User.)
8. **`~/.gitconfig.os` added to `$(LINKS)`** so `status` and `uninstall` cover it.
9. **Work happens directly on main.** The activation step runs right after the Makefile cycle, before the include commit, so the live config is never without a key. (User.)
10. **mac-bootstrap needs no change**: Makefile only. (User.)
11. **Linux needs an `ssh-agent` holding the key** (no `program` set); stated in the README only.
12. **The OS link has no prerequisite on its source file.** An existing link is considered up to date, so after changing the OS file mapping, `rm ~/.gitconfig.os` and re-run `make install`; stated in the README.
13. **The plan file is committed first** so deviations are not lost.

## Cycles (one commit each, suite green at every commit)

No suite exists. All checks run outside the repo with `HOME=$tmp` and `GIT_CONFIG_NOSYSTEM=1`; `grep -c` exits 1 on zero matches, so check scripts must not use `set -e` naively.

0. **Commit this plan.** Files: `docs/plans/1-os-gitconfig-includes.md`.

1. **Trust the Linux key.**
   Check: `allowed_signers` ends with a newline before the append; afterwards it has exactly 2 lines with identical `awk '{print $1,$2}'` output; `printf '%s\n' "<linux key>" > $tmp/k; ssh-keygen -l -f $tmp/k` parses it.
   Change: append the Linux line.
   Files: `allowed_signers`.

2. **Add the OS files and Makefile link (inert).**
   Check:
   - `git config --file gitconfig.macos user.signingkey` and `gpg.ssh.program` print the macOS key and 1Password path; `gitconfig.linux` prints the Linux key and no `program`.
   - `make -n HOME=$tmp $tmp/.gitconfig.os` shows `ln -sfn .../gitconfig.macos` on this machine.
   - `make -n UNAME_S=Linux HOME=$tmp $tmp/.gitconfig.os` shows `gitconfig.linux`.
   - `make UNAME_S=Plan9 HOME=$tmp $tmp/.gitconfig.os` exits non-zero with `Unsupported OS: Plan9`, while `make UNAME_S=Plan9 HOME=$tmp status` succeeds.
   - `make HOME=$tmp status` lists `.gitconfig.os`.
   Change: create `gitconfig.macos` (`[user] signingkey`, `[gpg "ssh"] program`) and `gitconfig.linux` (`[user] signingkey`). In `Makefile` add `UNAME_S := $(shell uname -s)`, a nested `ifeq` setting `OS_GITCONFIG` (empty if unsupported, no parse-time error), the `$(LINKS)` entry after `.gitconfig`, and the `$(HOME)/.gitconfig.os` rule after the `.gitconfig` rule, beginning with `@test -n "$(OS_GITCONFIG)" || { echo "Unsupported OS: $(UNAME_S)" >&2; exit 1; }`. Nothing includes it yet, so behaviour is unchanged.
   Files: `gitconfig.macos`, `gitconfig.linux`, `Makefile`.

   **Activation step (no commit):** from `/Users/jsh/dotfiles` on main, run `make $(HOME)/.gitconfig.os`. Done when `make status` shows `ok` for `.gitconfig.os`. Because `$(HOME)` is outside the sandbox write list this may need the user to run it; if blocked, stop and ask them to run that single command.

3. **Make `allowedSignersFile` portable.**
   Check: with `GIT_CONFIG_GLOBAL` pointing at the edited `gitconfig` and `HOME=$tmp` containing `.ssh/allowed_signers`, `git config --type=path gpg.ssh.allowedSignersFile` prints `$tmp/.ssh/allowed_signers`.
   Change: `allowedSignersFile = ~/.ssh/allowed_signers`.
   Files: `gitconfig`.

4. **Include the OS file; remove the moved keys from `gitconfig`.**
   Check, with plain `git config` (no `--global`/`--file`), `HOME=$tmp`, `GIT_CONFIG_GLOBAL=$tmp/gitconfig`, `GIT_CONFIG_NOSYSTEM=1`, run from outside the repo, with `$tmp/.gitconfig.os` linked to each OS file in turn:
   - `user.signingkey` returns the matching key, and `--show-origin` names the OS file;
   - `gpg.ssh.program` returns the 1Password path for macOS and nothing for Linux;
   - with `.gitconfig.os` absent, `git config user.name` still works;
   - `grep -Ec 'signingkey|program' gitconfig` prints 0.
   Change: delete the `signingkey` and `program` lines; append `[include] path = ~/.gitconfig.os`.
   Files: `gitconfig`.

5. **Document it.**
   Check: README names `~/.gitconfig.os`, the two OS files, re-running `make install` on every machine, removing an existing link after changing mappings, and the Linux `ssh-agent` requirement.
   Change: add a short "Git" subsection after Bootstrap.
   Files: `README.md`.

## Tests touched by user-visible text

None (no test suite; no tests reference these strings).

## Deviations

