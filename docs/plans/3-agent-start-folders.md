# Plan 3: Limit where sandboxed agents can start

Status: approved 2026-12-19.

## Problem

Ask: stop sandboxed agents editing their own sandbox profile.

An agent gets write access to the folder it starts in. Started in `~/dotfiles/nono`, it can rewrite its profile, and the next session runs with whatever it wrote. The same gap covers other folders that are more dangerous than the profile, so this plan closes it for all of them.

## Findings

Checked on this machine with nono 0.84.0:
- A Claude session can start, with write access, in:
  - `~/.config/nono`, its `profiles` and `packages` folders, and `~/dotfiles/nono`: the sandbox's own rules.
  - `~/.ssh`: the private key file is also readable and the SSH config writable.
  - `~/.local/bin` and `~/.local/share/mise`: tools run outside the sandbox, including nono itself.
  - `~/dotfiles/.git`, `mise`, `vim`, `helix`, `zed`, `ghostty`, `agent-docker`, `docs` and `agents`, and `~/.config/mise`.
- nono already refuses `~`, `~/dotfiles`, `~/dotfiles/zsh`, `~/.config`, `~/.local` and `~/.local/share`, but only because they contain files it protects.
- opencode has the same gap. Tested in `~/dotfiles/nono`, `~/.ssh` and `~/.local/share/mise`.
- A `deny` rule in the profile does not fix it. With `~/dotfiles/nono` or all of `~/dotfiles` denied, a session started in `~/dotfiles/nono` could still write there.
- From `~/Projects`, Claude can write to `~/dotfiles/agents`. opencode cannot, not even through the links in `~/.agents/skills`.
- nono uses the real current folder, not `$PWD`. If a symlink is swapped for a folder after you `cd` through it, `$PWD` names the new folder while nono opens the old target.
- Recorded sessions in `~/Projects` and below would be unaffected. Those in `~/.harness` and `~/plan87-*` worktrees match factory runs. Factory calls nono directly, not through the shell wrappers, so this plan does not change it.

## Decisions

1. **Allow named folders rather than block dangerous ones.** A block list has to be complete, and the list above was longer than expected.
2. **Check in the shell wrappers.** `claude` and `opencode` in `zsh/nono.zsh` already decide whether an agent may start, so one check covers both. On Linux, an agent in an allowed folder cannot edit the wrapper file or nono. On the Mac it can replace nono (see Remaining risks).
3. **Default folder: `~/Projects` and anything below it.** `~/dotfiles/agents` is left out: Claude can still edit it by path from a project, but starting there would give opencode access it does not have today.
4. **`AGENT_START_DIRS` in `~/.zshrc.local` replaces the default.** The wrappers are shared with the Mac, where projects may live elsewhere. Entries must be absolute paths. Others are ignored, because `.` would match every folder.
5. **Check the real folder**, following symlinks in both the current folder and the entries.
6. **One-off exceptions keep the sandbox:** `AGENT_START_DIRS=/some/path claude`. `command claude` remains for deliberate unsandboxed sessions.
7. **No exceptions for subcommands** such as `claude --version`.

## What changes for you

- Starting Claude or opencode anywhere else prints the refused folder and the allowed ones, then stops. That includes `claude --version`, `claude mcp` and `opencode auth`.
- Work on the rest of `~/dotfiles` needs an unsandboxed session, or a clone under `~/Projects`. Clone from GitHub or with `--no-hardlinks`, as a plain local clone shares files with the original's `.git`. To review, fetch the clone's branch into `~/dotfiles` and read the diff there, not in the clone, whose git settings an agent can edit.
- On the Mac, set `AGENT_START_DIRS` before pulling if projects are not in `~/Projects`.

## Remaining risks

Not fixed here. All exist today.

Need their own follow-up:
- **`~/.claude` and `~/.harness`.** Claude can write to both, and opencode to `~/.claude`. Claude's settings can name commands, which an unsandboxed `command claude` would run. `~/.harness/factory.toml` can name the programs Factory launches, including its sandbox.
- **opencode's background server.** opencode v2 can run its tools in a shared server, which may be outside the sandbox. `--standalone` avoids this, but does not work with `serve`, `auth` or `acp`.
- **nono on the Mac.** `claude-code-local` grants write access to `~/.local/share/mise`, where nono is installed. Read access, as on Linux, is the likely fix, but must be tested on the Mac.

Accepted:
- Agent-edited project files can affect your normal shell without you running the code. `git` obeys commands named in a repo's `.git/config`, and mise runs a project's config on `cd` once you have trusted it. mise refuses untrusted config (tested).
- `make install` in `~/dotfiles` can run `agents/scripts/generate-definition.py`, which Claude can edit. Read changes under `agents/` before running it.
- Claude can write to `~/.gradle`, `~/.m2`, `~/.config/gh`, `~/.cache/uv`, `~/.cache/ms-playwright` and `~/.agents/skills`, and opencode to `~/.codex`, `~/.config/opencode` and `~/.agents/skills`. Tools outside the sandbox also use these.
- Calling `nono run` directly skips the check.

## Cycles (one commit each)

There is no test suite, so each cycle names its check. No existing tests or docs mention the affected messages.

0. **Commit this plan.**

1. **Refuse to start agents outside the allowed folders.** File: `zsh/nono.zsh`. Add this function at the top, and call `_agent_may_start_here || return 1` in both wrappers just before `# only ever start in a sandbox`:

```zsh
# A session can write to the folder it starts in, so only start where that is safe:
# never in folders holding the sandbox profiles, SSH keys or tools on the PATH.
_agent_may_start_here() {
    local -a allowed_dirs=($AGENT_START_DIRS)
    (( $#allowed_dirs )) || allowed_dirs=("$HOME/Projects")

    # The real folder, not $PWD: a symlink we came through may have changed since.
    local here dir
    here=$(builtin pwd -P) || return 1
    for dir in "${allowed_dirs[@]}"; do
        [[ $dir == /* ]] || continue # a relative entry would match wherever we are
        [[ $here == "${dir:A}" || $here == "${dir:A}"/* ]] && return 0
    done

    echo "Refusing to start an agent in $here" >&2
    echo "Agents may only start under: ${(j:, :)allowed_dirs}" >&2
    return 1
}
```

   Check: save the script below outside the repo and run `zsh -f check.zsh ~/dotfiles/zsh/nono.zsh`. It uses stand-in folders and a fake `nono`. It must fail before the change and pass after it.

```zsh
wrappers=${1:A} box=$(mktemp -d) failed=0
box=${box:A}
trap 'command rm -rf "$box"' EXIT
HOME=$box/home
mkdir -p $HOME/{Projects/app,Projects2,"my code",dotfiles/{agents,nono},.ssh} $box/bin
printf '#!/bin/sh\n[ "$1" = --version ] || echo STARTED\n' > $box/bin/nono
printf '#!/bin/sh\n' | tee $box/bin/claude > $box/bin/opencode
chmod +x $box/bin/*
path=($box/bin $path)
unset AGENT_START_DIRS
source $wrappers

expect() { # starts|refused, description; runs in the current folder
    local tool result
    for tool in claude opencode; do
        [[ $($tool 2>/dev/null) == STARTED ]] && result=starts || result=refused
        [[ $result == $1 ]] && print "ok    $tool $1: $2" || { print "FAIL  $tool $result: $2"; failed=1 }
    done
}

for dir in Projects Projects/app; do cd $HOME/$dir; expect starts $dir; done
for dir in . dotfiles dotfiles/agents dotfiles/nono .ssh Projects2; do cd $HOME/$dir; expect refused $dir; done

ln -s $HOME/dotfiles/nono $HOME/Projects/link
cd $HOME/Projects/link; expect refused "link to a protected folder"
rm -f $HOME/Projects/link; mkdir $HOME/Projects/link; expect refused "link swapped after cd"

ln -s $HOME $box/linked-home
cd $HOME/Projects/app; HOME=$box/linked-home expect starts "home is a symlink"

cd $HOME/dotfiles/nono
for entry in "" . .. "~/dotfiles"; do AGENT_START_DIRS=("$entry"); expect refused "entry '$entry'"; done

AGENT_START_DIRS=("$HOME/my code")
cd "$HOME/my code"; expect starts "custom folder"
cd $HOME/Projects; expect refused "default replaced by custom folder"
cd $HOME/Projects2; AGENT_START_DIRS=$HOME/Projects2 expect starts "one-off exception"
cd /
exit $failed
```

2. **Document it.** File: `README.md`.
   - A short section on the default folder, `AGENT_START_DIRS`, one-off exceptions, and the clone steps above. Entries must be absolute and should not sit inside a folder agents can write to, where an agent could swap them for a link.
   - Add the missing `nono.zsh` row to the shell table.
   - In the Docker section, correct the reason for copying the setup script: agents can no longer start in `agent-docker` through the wrappers, but copying and reading it first remains the safe habit.

## Activation

1. Open a new shell and close the old ones, which keep the old wrappers.
2. Restart running sessions, which keep the access they started with.
3. Stop any opencode background server. None was running when this was reviewed.

## Acceptance (user)

- `cd ~/dotfiles/nono && claude`, `cd ~/.ssh && opencode` and `cd ~/dotfiles/agents && opencode` are refused.
- `claude` and `opencode` both start in a project under `~/Projects`.
- `cd ~/dotfiles/docs && AGENT_START_DIRS=$PWD claude` starts.

## Rollback

Revert cycles 2 and 1, then open a new shell.

## Deviations
