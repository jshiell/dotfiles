# Plan 9: A safer installer

Status: reviewed and approved.

## Problem

Each fault was reproduced with the real `Makefile`, in a scratch clone with a fake home folder (Linux, GNU Make 4.4.1).

| Command | Fault | Evidence |
| --- | --- | --- |
| `make install` | **It can destroy your own file.** If an agent or command file of yours has the same name as one of ours, and is older than our generated copy, it is replaced by a link | A `~/.claude/agents/reader.md` dated January became a link, and its text was lost. A newer file was left alone |
| `make install` | Deleting an agent, command or skill from the repo leaves its links behind. Agents and commands keep working, because their generated copy also stays | After deleting one of each, all nine links remained, and only the three skill links were broken |
| `make install` | It says "Done." when a file or folder of yours stopped it linking something | With a real `~/.curlrc` and `~/.config/zed` in the way, it printed "Done." |
| `make uninstall` | It removes links that are not ours, if they have a name we use | A `~/.vimrc` link to a file of my own was removed |
| `make uninstall` | It leaves the links of deleted agents, commands and skills | The same nine links remained |
| `make status` | It reports a link to somewhere else as `ok`, and does not mention links left by deleted files | The `~/.vimrc` link above showed as `ok` |

All the `make install` changes below were tried together in the scratch clone and worked. The `status` and `uninstall` changes have not been tried. The spike is not to be copied in; the cycles rebuild it test-first.

## Decisions

Each is a recommendation, open to change at approval.

1. **What counts as ours?** A link whose target is inside the folder `make` runs from. Links to another clone of this repo are not ours, nor are links into a folder with a similar name (`~/dotfiles-old`), relative links, or targets containing `/../`. Ownership is decided first: a link to somewhere else is never ours, broken or not. This needs no record of what was installed. Not taken: a list file, which can go out of date.
2. **What does `make install` do with something that is not ours?** Leave it, and name it at the end: "Done, but 2 not linked." Not taken: moving it aside as a backup, which changes your files without asking. A link of yours that is broken is still replaced if it has a name we use, as today.
3. **Should `make install` or `make status` fail when something is not linked?** No, both still exit 0. mac-bootstrap runs both and stops at the first failure, so one existing file would keep it from applying the macOS settings. Not taken: failing, and changing mac-bootstrap to allow it.
4. **When are leftover links removed?** On every `make install` and `make uninstall`, naming each one. Only links that are ours and have the same name as their target, and only in the folders for nono profiles, agents, commands and skills. Every link we make in those folders has its target's name, so an alias you made to one of our skills is left. Not taken: a separate `make prune`, which is easy to forget.
5. **Remove leftover generated copies in `agents/build/`?** No. Without a link nothing reads them.
6. **Stay in the `Makefile`?** Yes, with one shared shell function that says what state a link is in. Not taken: a separate script, as there are only three users of it. For macOS's older tools, use plain `define NAME` (`define NAME =` needs Make 3.82), and no `case` with unbalanced `)` patterns inside `$(...)` (bash 3.2 misreads it). Both limits are from general knowledge, not tested.
7. **Out of scope:** moving the generator out of `agents/`, and tests for the generator's output and `zsh/nono.zsh`.

## Cycles (one commit each, suite green at every commit)

"Red" tests fail before the cycle; "guard" tests pass before and after. Tests go in `tests/test_makefile.py`. They run `make` in a temporary copy of the repo cut down to one agent, one command and one skill, for speed. `HOME` is always a temporary folder, passed to `make` both in the environment and as an argument, so a test can never touch the real one.

- The copy holds every link source, including both `gitconfig.*` files, but not `.git` or `agents/build`. Otherwise links would be broken for reasons unrelated to the test.
- The copy, the home folder and "somewhere else" are three separate folders under one resolved temporary path. Otherwise a file from "somewhere else" could count as ours.
- The test helper removes `MAKELEVEL`, `MAKEFLAGS` and `MFLAGS` from the environment. Otherwise, under `make test`, the inner `make` prints "Leaving directory" after its last message.

### 0. Commit this plan

### 1. Never replace your own agent or command file

- Red: for an agent and a command, for each of Claude, opencode and Codex, a real file older than the repo's is unchanged after `make install`.
- Red: so is a working link to a file somewhere else that is older than the repo's. The old date goes on the file, not the link: with a new file this passes today.
- Guard: missing links, broken links, and links that are already ours end up pointing at the generated file.
- Guard: after `make install`, an agent and a command definition are edited and given a newer date. After another install, the text read through each link is the new text.
- Change: the six rules that link generated files first check what is there. The generated file stays a normal prerequisite.

### 2. Say what was not linked

- Red: with a real `~/.curlrc` and a `~/.vimrc` link to somewhere else, `make install` names both, ends with "Done, but 2 not linked.", and exits 0.
- Guard: with nothing in the way, the last line is "Done.".
- Change: check every link at the end of `install`.

### 3. Remove links to deleted files

- Red: after deleting the agent, the command and the skill from the copy, `make install` removes all nine links and names them.
- Guard: these are left in the same folders: a skill folder of your own, a link into `<copy>-old/`, a relative link, and an alias with a different name to one of our skills.
- Guard: `make -n install` creates and removes nothing, as mac-bootstrap relies on that for its dry run.
- Change: decision 4, for `install`.

### 4. Uninstall only our links

- Red: `make uninstall` leaves a `~/.vimrc` link to somewhere else, working or broken, and says so.
- Guard: it removes every link that `make install` made, including broken ones, and leaves real files.
- Change: decision 1, for `uninstall`.

### 5. Uninstall links to deleted files

- Red: `make uninstall` removes the links of files deleted since the last install, and names them.
- Guard: it leaves the same things as the cycle 3 guard.
- Change: decision 4, for `uninstall`.

### 6. Show links to somewhere else

- Red: `make status` shows `other` for a link to somewhere else, adding "(target missing)" if it is broken.
- Guard: `ok`, `err` and `miss`, and `dead` for our own broken links, are shown as today, and it exits 0.
- Change: use the shared function.

### 7. Show links to deleted files

- Red: `make status` shows `old` for a link to a deleted file that the next install will remove.
- Guard: an alias to one of our skills is not shown as `old`.
- Change: list leftover links.

### 8. Update the README and manual checks

- No test.
- README: what `make install` leaves alone, what it removes, and what each `make status` word means.
- README: `ok` means only that a link points into this folder. A `~/.gitconfig.os` link to the other system's file still shows `ok`, so keep the existing advice to remove it.
- README: leftovers are removed only from the nono profile, agent, command and skill folders. Dropping `helix` from the repo, for example, would leave its link. Correct any claim that `make uninstall` removes every link.
- `docs/manual-checks.md`: the steps under Acceptance.

## Remaining risks

- Links made from another clone that still exists count as somebody else's. `make install` will name them, and you must remove them yourself.
- After `~/dotfiles` is moved, `make install` relinks current files. Links to files already deleted from the repo stay, and are not reported.
- If `~/dotfiles` is itself a link, macOS might see a different path depending on how `make` is run, and show our links as `other`. They would be left alone. Linux always uses the resolved path. This is unverified on macOS.
- `make -B install` still replaces your files, as `-B` forces every rule to run.
- Broken links made by versions of this repo from before `agents/build/` existed are not removed as leftovers, or reported. This Linux machine has none; the Mac is unchecked.
- `make -f ~/dotfiles/Makefile`, run from another folder, treats that folder as the repo, so `uninstall` could remove links of yours that point into it, if they have names we use. Run `make` from `~/dotfiles`, or with `-C`. Found by the audit.
- A file of yours already replaced by an earlier `make install` cannot be recovered by this plan.
- macOS ships GNU Make 3.81. The syntax planned is meant to work there, but that is unverified. Acceptance step 1 checks it, using a temporary home folder.
- Home folder paths containing spaces do not work, as today.

## Acceptance (user)

After merging, on each machine, pull into `~/dotfiles` and check `agents/` as the README describes:

1. Run `make test`. It runs every install, uninstall and status path with a temporary home folder, so on macOS it also shows that the older `make` and `bash` accept the changes. Stop if anything fails.
2. Run `make status` before installing. Look at anything not marked `ok`.
3. Run `make install`. It names any links it removes and anything it could not link.
4. Run `make status` again. Everything is `ok`, apart from what step 3 named.

## Tests touched by user-visible text

None. The one existing test in `tests/test_makefile.py` builds generated files directly and checks no messages.

## Deviations

- **Decision 4, narrowed after the merge.** A leftover must also point into `agents/build/`, `agents/skills/` or `nono/profiles/`, the only folders its links come from. Before, a link you made to anything else in the repo was removed if it had the same name. Found by the audit, agreed by the user. Commit: "Keep your own links into other parts of the repo".
