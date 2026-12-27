# Plan 8: Small config fixes

Status: approved 2026-12-27, reviewed once.

## Problem

The repo review found small faults in the shell, git and curl settings, the `Makefile` and the README. Each was checked on Linux with zsh and git 2.53.0.

| File | Fault | Evidence |
| --- | --- | --- |
| `zsh/hass.zsh` | After the first `hass-cli` call, the Home Assistant token is in the environment of every program that shell starts | With stub commands, a later `env` lists both `HASS_` variables |
| `zsh/zshrc:25`, `zsh/_brew.zsh` | Homebrew's path should be set first, but in `en_GB.UTF-8` `aliases.zsh` sorts before `_brew.zsh`. `aliases.zsh` looks for `bat` and `prettyping` as it loads, so it can miss the Homebrew ones | Globbing the names gives `aliases _brew config` in `en_GB.UTF-8` and `_brew aliases config` in `C` |
| `zsh/zshrc:24` | `typeset -U` names a variable that is never used | The list is `_ZSH_CONFIG_FILES`, with an underscore |
| `gitconfig:25` | `conflictstyle` is under `[mergetool]`, where git ignores it | `git help --config` lists only `merge.conflictStyle` |
| `gitconfig:28` | Git strips the plain quotes in the IntelliJ merge command, so file names with spaces are split | Run with `a b` and `m n` as two of the four files, the command gets 7 arguments, not 5 |
| `gitconfig:30` | `keepBackup = false` is under `[mergetool "intellij"]`, where git ignores it, so merges leave `.orig` files | `git-mergetool:524` reads only `mergetool.keepBackup`, default true |
| `curlrc` | `max-time = 90` stops any transfer after 90 seconds, including a working download | curl's manual: the maximum time for each transfer |
| `Makefile` | `make install` runs Python from `agents/scripts/`, which sandboxed Claude can edit. Python looks there first for modules, so a planted `argparse.py` runs even if the script itself is unchanged | A planted file ran through the real `Makefile`, in a copy of the repo |
| `README.md` | Several errors, listed in cycle 8 | Compared with the files |

## Decisions

Each is a recommendation, open to change at approval.

1. **Where do the new tests go?** In `tests/test_shell_config.py`, with `make test` running both folders. They are not about Claude, so `claude/` is the wrong place.
2. **Keep the Home Assistant values for later calls?** Yes, in shell variables that are not exported. This keeps today's one `op read` per value per shell. Not taken: reading them on every call, which keeps nothing in memory but may prompt more often.
3. **How to load Homebrew first?** Rename `_brew.zsh` to `00-brew.zsh`, as digits sorted before letters in both locales tried. Not taken: sourcing it by name in `zshrc`, which needs a special case to avoid loading it twice; forcing the `C` locale, which hides the reason.
4. **`diff3` or `zdiff3`?** `diff3`, as the file already intends. This changes what you see: conflicts will also show the original text. If you prefer today's shorter form, delete the setting instead.
5. **Replace `max-time` with something?** No. `connect-timeout = 10` stays. The cost is that a transfer that stalls after connecting waits until you stop it. Not taken: `speed-limit` with `speed-time`, which would also end quiet but healthy streams.
6. **Stop keeping `.orig` files after a merge?** Yes, as the file already intends. If you prefer to keep them, delete the setting instead.
7. **How to block planted modules?** Run the generator with `python3 -I`, which ignores the script's folder when looking for modules. Claude can still edit the script itself, so the README also says what to read first. Not taken: moving the script out of `agents/`, which belongs with the installer plan.
8. **Copy the `tdd` skill into this repo?** No, document where it comes from: `mattpocock/skills` on GitHub. The installed copy matches the current one there except for one added paragraph. Copying it would mean updating it by hand.
9. **Leave the `~/.claude/skills/ship-plan` paths in `merge`, `yolo` and `implement-next-todo`.** `make install` links the skills there on every machine, so the path exists whichever agent reads it. A relative path could be resolved against the wrong folder.
10. **The installer is out of scope.** Its faults (links to deleted agents left behind, existing files skipped while it says "Done.") need their own plan.

## Cycles (one commit each, suite green at every commit)

"Red" tests fail before the cycle; "guard" tests pass before and after. Tests use stub commands and dummy values, never the real `op`. Shell tests run `zsh -f` with an environment built from scratch: a `PATH` with the stubs first, and a temporary `HOME`. Otherwise real `HASS_` values in your shell would affect them.

### 0. Commit this plan

### 1. Keep the Home Assistant token out of other programs

- Red: after `hass-cli` runs, a child process has no variable whose name contains `HASS_`.
- Guard: `hass-cli` receives both values and its arguments unchanged, including one with a space. Two calls run `op` twice in total. Values already set by the user are used, and `op` is not run.
- Change: `zsh/hass.zsh` keeps what it reads in `_HASS_SERVER` and `_HASS_TOKEN`, not exported, and sets `HASS_SERVER` and `HASS_TOKEN` only for the `hass-cli` call. Add `tests/` to the `test` target in the `Makefile`.

### 2. Load Homebrew's path first

- Red: the Homebrew file, found by its `HOMEBREW_BASE_PATH=` line, is the only `*.zsh` file in `zsh/` whose name starts with a digit. This fails today on any machine.
- In the same test: it sorts first in every locale that `locale -a` lists, set with `LC_ALL` in one `zsh`. Today this fails only where a locale such as `en_GB.utf8` is installed, as it is here.
- Change: rename the file (decision 3) and delete the `typeset -U` line.

### 3. Show the original text in merge conflicts

- Red: `git config -f gitconfig --get merge.conflictStyle` prints `diff3`.
- Change: move the setting to a `[merge]` section.

### 4. Stop leaving `.orig` files

- Red: `git config -f gitconfig --get mergetool.keepBackup` prints `false`.
- Change: move the setting to `[mergetool]`.

### 5. Pass file names with spaces to IntelliJ

- Red: with the program swapped for a stub, the configured command gets exactly `merge` and the four file names, in order, when two contain spaces.
- The swap replaces the first single-quoted word, whatever it says, and the test checks that exactly one was replaced. Otherwise `make test` could open the real IntelliJ on a Mac.
- Change: write the quotes as `\"`. Also spell the path `Contents/MacOS`, as `gitconfig.macos` does.

### 6. Let long downloads finish

- No test: proving it takes a transfer of over 90 seconds, and checking for the missing line would only repeat the edit.
- Change: delete `max-time` from `curlrc`.

### 7. Ignore modules planted beside the generator

- Red: in a temporary copy of the `Makefile` and `agents/`, without `agents/build/`, add an `argparse.py` that writes a marker file. Building the Claude `merge.md` through `make` succeeds and leaves no marker.
- Change: `python3 -I` in the six generator lines of the `Makefile`. The test goes in `tests/test_makefile.py`.

### 8. Correct the README

- No test.
- Opening: `make install` does the linking. mac-bootstrap, which no longer uses Ansible, clones this repo and links it.
- Clone with `--recurse-submodules`, or the Vim plugins are missing. For an existing clone, give `git submodule update --init`.
- `make install` runs a script in `agents/scripts/`, and sandboxed Claude can edit all of `~/dotfiles/agents`. Before running it, check `git diff HEAD -- agents` and `git status --short --ignored agents`. Without `--ignored`, a planted `.gitignore` could hide a file. `agents/build/` is expected in that list.
- Shell table:
  - `00-brew.zsh` for Homebrew's path only, and why it has a number.
  - New rows for `aliases.zsh` (which takes the `bat` and `prettyping` text), `hass.zsh` and `op.zsh`.
  - Add `zsh-completions` and `zsh-fzf-history-search` to the Znap row.
- Prompt: Starship loads before Znap, not last. `znap.zsh` skips its own theme when Starship is installed.
- Remove `command-t`, which is no longer a submodule.
- The instructions and `implement-plan` rely on the `tdd` skill, which is not in this repo. Give the install command, with options taken from the tool's docs but not run here. opencode also reads Claude's skills folder.

  ```sh
  npx skills@latest add mattpocock/skills --skill tdd -g -a claude-code -a codex
  ```

### 9. Manual checks

- No test.
- Change: add the checks under Acceptance to `docs/manual-checks.md`.

## Remaining risks

- The token stays in the shell's own memory, as today, and `hass-cli` and anything it starts still receive it.
- If you set `HASS_TOKEN` as an exported variable yourself, it stays exported.
- That macOS sorts `00-brew.zsh` first is expected but not tested here.
- `python3 -I` does not protect against edits to the generator itself. Reading the changes first is still needed.
- Whether `idea merge` waits until you finish is unknown. If it does not, `trustExitCode = true` makes git mark the file resolved too early. Acceptance step 3 checks this.

## Acceptance (user)

After merging, pull into `~/dotfiles`, check `agents/` as the README describes, and run `make install`. Then, on each machine:

1. Open a new terminal window, not a shell inside an old one, which would inherit the token. Run `hass-cli info`, then `env | grep -c HASS_`. The first works and the second prints `0`.
2. On macOS, run `print -l ~/dotfiles/zsh/*.zsh | head -1`. It prints the path of `00-brew.zsh`.
3. On macOS, in a repo with a conflicted file whose name has a space, run `git mergetool --tool=intellij`. IntelliJ opens that file, git waits until you save, the result is right, and no `.orig` file is left.

## Tests touched by user-visible text

None. The existing tests, all in `claude/`, do not mention any text changed here.

## Deviations

- "Ignore modules planted beside the generator": the test builds one file with each of the six generator lines, not only the Claude `merge.md`, so none can lose `-I` unnoticed.
- "Pass file names with spaces to IntelliJ merges": the fault in the Problem table does not occur in practice. It was only tested in a plain shell. `git mergetool` 2.53.0 splits only at line breaks, so it already passed names with spaces whole. The change is kept so that the setting does not rely on that.
