# Plan 4: Stop agent-edited config running outside the sandbox

Status: approved 2026-12-20.

## Problem

Plan 3 left two follow-ups, both ways for a sandboxed agent to affect something outside its own sandbox:

1. Sandboxed Claude can write to `~/.claude` and `~/.harness`. Both can name commands that later run unsandboxed: `~/.claude` when you run `command claude`, and `~/.harness/factory.toml` when you run Factory.
2. opencode leaves a server running that later sessions join.

## Findings

Checked on this machine with Claude Code 2.1.352, opencode 2.6.3 and nono 0.84.0. The Claude checks used a stand-in home folder and a fake local API.

Claude:
- A plain unsandboxed `claude -p` ran hooks from `~/.claude/settings.json` and the project's settings, and MCP commands from `~/.claude.json`, `~/.mcp.json` and the project's `.mcp.json`, without asking.
- A separate config folder (`CLAUDE_CONFIG_DIR`) is not enough. Started in `~`, Claude still ran the hook in `~/.claude`, treating it as project settings.
- A separate folder plus `--setting-sources user` ran none of them, from `~` or from a project. Only the separate folder's skills loaded. The flag also works before `mcp list`, `auth status`, `doctor --help` and `--version`.
- The same holds in an interactive session: planted home and project hooks and a project MCP command all ran under plain `claude`, and none under the new setup.
- Sandboxed Claude and opencode can neither read nor create `~/.claude-host` (tested on Linux only).
- Not proven: which `CLAUDE.md` files load in this mode. They did not show up in any test, including the default setup, so acceptance covers it.

`~/.harness`:
- With it removed from the profile, a sandboxed session can no longer read or write it. `~/Projects` and `~/.claude` are unchanged.
- opencode already has no access.
- Factory starts its agents with nono's stock Claude profile and adds the worktree itself, so this does not affect them.

opencode:
- The normal interface, `models`, `session list`, `mcp list`, `auth list`, `stats` and `plugin list` each leave a server running after they exit.
- The server stays sandboxed, but with the access of the session that started it. A later session in another project uses that server, not a sandbox of its own.
- With `--standalone` first, all of these work and leave nothing running. `auth list` works too, although the nono pack's README says `auth` does not.
- `serve`, `acp`, `service` and `debug` reject `--standalone`.
- Plain `command opencode` leaves an unsandboxed server. A sandboxed opencode then connected to it and made requests, which is a likely way out of the sandbox. `command opencode --standalone` leaves no server.
- `opencode service stop` may not take effect at once: in one test the server was still running a second later. Activation stops servers by process ID instead.

## Decisions

1. **Add a `claude-host` command for unsandboxed sessions.** It uses `~/.claude-host` and ignores project settings. The alternative, stopping sandboxed Claude writing to `~/.claude`, would break its login, history and memory.
2. **Leave `command claude` alone.** It is the only way to get the old behaviour, and shell functions cannot block it anyway. The wrapper's "unsandboxed anyway" hint changes to `claude-host`, and opencode's to `command opencode --standalone`.
3. **Copy the global instructions, do not link them.** Claude can edit `~/dotfiles/agents/instructions.md`, so a link would bring back the problem.
4. **Remove all access to `~/.harness`, in both Claude profiles.** Read-only access would be enough for safety, but nothing known needs it. If you want agents to read Factory's state, move it to `read` instead.
5. **Add `--standalone` in the `opencode` wrapper**, except for `acp`, `api`, `debug`, `serve`, `service`, `uninstall`, `update` and `upgrade`, or when you pass `--standalone` or `--server` yourself. `serve`, `acp`, `service` and `debug` reject the flag, `api` talks to the running server, and the rest do not need it. These still run in the sandbox.
6. **Leave the Mac's mise access to a follow-up.** Making it read-only can only be tested there. Until then `claude-host` is not protected on the Mac.

## What changes for you

- Use `claude-host` instead of `command claude`. It needs its own login once, and has its own history, memory, plugins and skills, starting empty. claude.ai connectors may still load with your account. The copied instructions name skills, such as `tdd` and `verify`, that it will not have. Do not link skills from `~/.claude`, or copy them unread.
- `claude-host` ignores project settings, hooks, skills and `.mcp.json`, and probably project `CLAUDE.md` files. Add what you need to `~/.claude-host`. When the global instructions change, read and copy them again.
- A sandboxed Claude session can no longer run Factory commands that use `~/.harness`, or look at Factory's state and worktrees there. Run those from your own shell, not `claude-host`: Factory's agents would inherit its config folder, which they cannot read.
- Each opencode session has its own server, so nothing carries on after you quit.

## Remaining risks

- `command claude` still runs whatever agents wrote to `~/.claude`.
- `claude-host` works on files agents can edit, which can contain misleading instructions. Prompts are limited protection: auto mode, now the default, handles many itself, and git obeys commands named in a project's `.git/config`. Use it only where you would run git yourself, or in a fresh clone.
- On the Mac, sandboxed Claude can write to `~/.local/share/mise`, so it can replace nono or Claude itself. It may also be able to read the `claude-host` login from the Keychain (untested).
- Factory runs from `~/Projects/factory`, which agents started there or in `~/Projects` can edit.
- Anything already planted in `~/.harness` stays. On the server, `factory.toml` names no programs or plugins, and the one repo has no added hooks or odd git settings. The worktrees were not checked. Activation repeats the check.
- Sandboxed Claude and opencode sessions still share `~/.claude`, so one can affect the next, inside the sandbox.
- `command opencode` is unsandboxed and reads `~/.config/opencode`, which sandboxed opencode can edit. Without `--standalone` it also leaves a server that sandboxed sessions can use.
- The opencode commands that skip `--standalone` can still start or use a shared server.
- The risks plan 3 accepted are unchanged.

## Cycles (one commit each)

There is no test suite, so each cycle names its check. No existing tests or docs mention the affected messages.

### 0. Commit this plan

### 1. Add `claude-host`

At the end of `zsh/nono.zsh`:

```zsh
# Claude without a sandbox. Sandboxed agents can edit ~/.claude and project settings, which
# can name commands to run, so this uses its own config and ignores project settings.
claude-host() {
    CLAUDE_CONFIG_DIR="$HOME/.claude-host" command claude --setting-sources user "$@"
}
```

In `claude()`, the hint becomes `To run it unsandboxed anyway: claude-host`.

Check: in the script below, `claude-host` and `fallback hint` go from FAIL to ok. The other eleven failures remain until cycle 2.

### 2. Give each opencode session its own server

Above `opencode()`:

```zsh
# opencode normally leaves a server running, confined to the first session's sandbox, and
# later sessions join it. These commands need that server, or reject --standalone.
_opencode_accepts_standalone() {
    case ${1:-} in
        acp|api|debug|serve|service|uninstall|update|upgrade) return 1 ;;
    esac
    [[ -z ${(M)@:#--(standalone|server|server=*)} ]]
}
```

In `opencode()`, after the start folder check:

```zsh
    local -a standalone=()
    _opencode_accepts_standalone "$@" && standalone=(--standalone)
```

and the last line of the `nono run` command becomes `-- opencode "${standalone[@]}" "$@"`. The hint becomes `To run it unsandboxed anyway: command opencode --standalone`.

Check: the script prints `all ok`. Then, from `~/Projects`, run `opencode models` before and after the change. `pgrep -fl 'opencode.*serve'` finds a server before, which must be stopped by process ID, and none after.

### 3. Remove `~/.harness` from the Claude profiles

Delete the `"$HOME/.harness",` line from `nono/profiles/claude-code-sandbox.json` and `claude-code-local.json`.

Check, from `~/Projects`. Before, it lists the folder and prints `wrote`. After, both commands fail with "Permission denied":

```sh
nono run -s --profile claude-code-sandbox --allow-cwd -- \
    sh -c 'ls ~/.harness; touch ~/.harness/.probe && rm ~/.harness/.probe && echo wrote'
```

Run it with `claude-code-local` too. That profile is for the Mac, so here it only shows that the file is valid and the grant is gone. Repeat it on the Mac if `~/.harness` exists there.

### 4. Document it in the README

- After "Where agents can start", add "Running Claude without the sandbox": what `claude-host` is for, the setup steps below, copying the instructions again when they change, and that it is not yet protected on the Mac. Warn against `command claude`.
- Say that each opencode session has its own server, and that unsandboxed use needs `command opencode --standalone`.
- Say that sandboxed Claude cannot use `~/.harness`, so Factory runs from your own shell.
- Mention `claude-host` in the `nono.zsh` table row.

Check: the commands match the code.

### Check script for cycles 1 and 2

Save it outside the repo and run `env -u CLAUDE_CONFIG_DIR zsh -f check.zsh ~/dotfiles/zsh/nono.zsh`. It uses stand-ins for nono, Claude and opencode. Tried on a copy: 13 of 26 fail before, all pass after.

```zsh
# usage: zsh -f check.zsh <path to nono.zsh>
source $1
T=$(mktemp -d); mkdir $T/bin; export AGENT_START_DIRS=$T; cd $T
print '#!/bin/sh\n[ "$1" = --version ] && exit ${NONO_BROKEN:-0}\nwhile [ "$1" != -- ]; do shift; done; shift; echo "sandboxed: $*"' > bin/nono
print '#!/bin/sh\necho "host: config=$CLAUDE_CONFIG_DIR args=$*"' > bin/claude
print '#!/bin/sh' > bin/opencode
chmod +x bin/*; path=($T/bin $path)
integer bad=0
is() { if [[ $2 == $3 ]]; then print "ok   $1"; else print "FAIL $1: got '$2', want '$3'"; bad+=1; fi }
is "tui"            "$(opencode)"                    "sandboxed: opencode --standalone"
is "folder"         "$(opencode ./x)"                "sandboxed: opencode --standalone ./x"
for c in run mini models auth mcp plugin stats session; do
    is $c           "$(opencode $c 'a b')"           "sandboxed: opencode --standalone $c a b"
done
for c in acp api debug serve service uninstall update upgrade; do
    is $c           "$(opencode $c x)"               "sandboxed: opencode $c x"
done
is "already given"  "$(opencode run --standalone x)" "sandboxed: opencode run --standalone x"
is "--server"       "$(opencode --server u)"         "sandboxed: opencode --server u"
is "--server="      "$(opencode run --server=u x)"   "sandboxed: opencode run --server=u x"
is "claude-host"    "$(claude-host mcp list 2>&1)"   "host: config=$HOME/.claude-host args=--setting-sources user mcp list"
is "config not kept" "${CLAUDE_CONFIG_DIR-unset}"    "unset"
is "claude boxed"   "$(claude hi)"                   "sandboxed: claude hi"
is "opencode hint"  "$(NONO_BROKEN=1 opencode 2>&1 | tail -1)" "To run it unsandboxed anyway: command opencode --standalone"
is "fallback hint"  "$(NONO_BROKEN=1 claude 2>&1 | tail -1)" "To run it unsandboxed anyway: claude-host"
cd /; rm -r $T
(( bad )) && print "$bad failed" || print "all ok"
(( ! bad ))
```

## Activation

On each machine, after pulling on the Mac:

1. Stop Factory, and close all Claude and opencode sessions. Open a new shell.
2. Run `pgrep -fl opencode` and stop anything listed with `kill <pid>`.
3. Set up the unsandboxed config. If `~/.claude-host` already exists, stop and look at it first. Read the copy, not the original, and look for `@` imports, which would pull in other files:

   ```sh
   mkdir -m 700 ~/.claude-host &&
       cp ~/dotfiles/agents/instructions.md ~/.claude-host/CLAUDE.md &&
       less ~/.claude-host/CLAUDE.md
   claude-host auth login
   ```

4. If `~/.harness` exists, before starting Factory again:
   - Read every `factory.toml`, `stage-selections.toml` and `stage-plugins` folder under it, and `_shared/plugins`.
   - Check each repo's `.git/config` and `.git/hooks`, or clone it again.
   - Delete any `token` files in `state` and `_server` folders. Sandboxed Claude could read them. Those on the server are from Factory's old layout; the current one creates its own on first start.

## Acceptance (user)

On each machine, except where noted:

1. In a scratch project, add a `SessionStart` hook to `.claude/settings.json` that runs `touch ~/hook-ran`, and an `.mcp.json` server whose command is `touch` with the argument `<your home>/mcp-ran`. Start `claude-host` there, then quit. Neither file exists.
2. Run `claude-host` in `~` and in a project. `/status` shows your account. `/context all` lists `~/.claude-host/CLAUDE.md` under memory files, and not `~/.claude/CLAUDE.md`.
3. Run `claude` in a project. It works as before, and `ls ~/.harness` is refused.
4. Open and quit opencode. `pgrep -fl 'opencode.*serve'` finds nothing.
5. Where Factory is used, run a job from your own shell.

## Rollback

Revert cycles 4 to 1, in that order, and open a new shell. `~/.claude-host` can stay, or be deleted after logging out.

## Deviations

None yet.
