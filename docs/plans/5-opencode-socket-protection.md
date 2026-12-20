# Plan 5: Block local sockets in opencode's sandbox

Status: approved.

## Problem

On the server, sandboxed opencode can connect to almost any local socket your user can, including systemd's. That lets it run commands with no sandbox at all. Sandboxed Claude is protected there, because the `claude-code-sandbox` profile turns on nono's socket checks. opencode uses nono's stock profile, which does not.

## Findings

Tested on the server with nono 0.84.0 and opencode 2.6.3:
- **The escape is real.** From opencode's sandbox, `systemd-run --user` ran a command without the sandbox's restrictions. It could open `~/.ssh/config`, which the sandbox refuses.
- opencode can also reach the SSH agent, gpg-agent, snapd, Tailscale, rex, D-Bus and the agent Docker daemon.
- With socket checks on and no SSH agent or Docker access, the same command is refused. Of the sockets listening at the time, only a harmless systemd user lookup could still be reached.
- With checks on, programs can create sockets only in folders the profile names. opencode sets `TMPDIR` to `~/.cache/opencode/tmp`, so allowing that folder covers tools that use it. Sockets directly in `/tmp` or a project folder are refused, though opencode can create them today.
- `models`, `auth list`, `run` up to choosing a model, and the normal interface all start under the profile below. No real prompt was sent.
- Connections to abstract sockets (ones with no file path) outside the sandbox are already blocked. With checks on, opencode cannot create its own either.
- nono refuses to start if the named profile does not exist, so a missing link cannot start opencode unprotected.
- The `claude` wrapper has a similar weakness: without `NONO_CLAUDE_PROFILE`, Claude on Linux gets the Mac profile, which has no socket checks. The server sets it today.
- **git already fails in sandboxed opencode**, with or without this change, because the stock profile cannot read `~/.gitconfig.os`.

## Decisions

1. **Add an `opencode-sandbox` profile** that extends nono's stock one and turns on socket checks.
2. **Make it the wrapper's default on Linux.** A setting in `~/.zshrc.local` would leave opencode exposed whenever the line was missing. `NONO_OPENCODE_PROFILE` still overrides it. The Mac keeps the stock profile, as these checks are Linux-only.
3. **Do not allow the SSH agent.** opencode could use your key through it, and with git failing nothing known needs it.
4. **Do not allow Docker.** Plan 2 left opencode out. Adding it later is one line.
5. **Leave git alone.** Fixing it means deciding whether opencode may sign commits with your key.
6. **Make `claude-code-sandbox` Claude's default on Linux too**, for the same reason. `NONO_CLAUDE_PROFILE` still overrides it, so nothing changes on the server today.

## What changes for you

- On the server, opencode can no longer use the SSH agent, so `ssh` and `git` over SSH will not work from it.
- It can no longer use Docker, `systemctl --user` or `systemd-run`.
- A tool that creates a socket in a project folder or directly in `/tmp` will fail with "Permission denied". So will one that creates an abstract socket.

## Remaining risks

- **Factory's agents have the same hole.** Factory starts them with nono's stock Claude profile, and the same `systemd-run` test escaped from it. This needs its own change in Factory. Until then, treat Factory's agents as unsandboxed.
- `command opencode`, or calling `nono run` with the stock profile, is not covered.
- nono checks a socket's address and then lets the call continue, so a program can change the address in between. Plan 2 accepted this. nono's [advisory](https://github.com/nolabs-ai/nono/security/advisories/GHSA-vwvh-p2j9-535r) describes a proof of concept that worked after 316 tries. nono's `linux.isolate.mounts` setting hides most of these sockets, but is reported to need an AppArmor change on Ubuntu. That is a possible follow-up.
- Network access is unrestricted, so services on localhost stay reachable, including any unsandboxed opencode server.
- opencode can write to `~/.claude`, so it could plant a hook that uses your SSH key or Docker when sandboxed Claude next starts. The whole chain is untested.
- After a refusal, nono's opencode plugin can suggest a `nono run` command that leaves out this profile. The README warns about it.
- opencode still has the access plans 3 and 4 list, such as writing to `~/.codex`.

## Cycles (one commit each)

There is no test suite, so each cycle names its check.

### 0. Commit this plan

### 1. Add the profile

`nono/profiles/opencode-sandbox.json`:

```json
{
  "meta": {
    "name": "opencode-sandbox",
    "description": "OpenCode for a Linux sandbox",
    "author": "Jamie Shiell"
  },
  "extends": "nolabs-ai/opencode",
  "linux": {
    "af_unix_mediation": "pathname"
  },
  "filesystem": {
    "unix_socket_subtree_bind": [
      "$HOME/.cache/opencode/tmp"
    ]
  }
}
```

Nothing uses it yet. Check: `nono profile validate` passes. Then save this script outside the repo and run it from `~/Projects` with `nolabs-ai/opencode`, then with the path of the new file:

```bash
# usage: bash check.sh <profile name or path>
nono run -s --no-audit --profile "$1" --allow-cwd --read "$HOME/.local/share/mise" -- bash -c '
timeout 5 systemd-run --user --wait --pipe -q true 2>/dev/null && echo ESCAPED || echo "systemd-run failed"
python3 - <<P
import os, socket
def attempt(name, path):
    s = socket.socket(socket.AF_UNIX)
    try:
        s.connect(path); print(name, "reachable")
    except PermissionError:
        print(name, "blocked")
    except OSError as e:
        print(name, "INCONCLUSIVE:", e.strerror)
run = f"/run/user/{os.getuid()}"
attempt("user bus", run + "/bus")
attempt("systemd", run + "/systemd/private")
attempt("agent", os.environ.get("SSH_AUTH_SOCK", "/nonexistent"))
attempt("docker", "/srv/agent-docker/docker.sock")
path = os.environ["TMPDIR"] + f"/plan5-{os.getpid()}.sock"
server = socket.socket(socket.AF_UNIX); server.bind(path); server.listen()
attempt("own socket", path); os.remove(path)
P'
```

- Stock profile: `ESCAPED`, and everything reachable.
- New profile: `systemd-run failed`, the first four blocked, and `own socket` reachable.
- `INCONCLUSIVE` is not a pass.

Then link only this profile, because cycle 2 takes effect in new shells at once. `make install` would also do it, but can run a script over files Claude can edit:

```sh
make "$HOME/.config/nono/profiles/opencode-sandbox.json"
```

### 2. Use it by default on Linux

In `opencode()`, replace the `NONO_OPENCODE_PROFILE=` line, and pass `"$profile"` to `nono run`:

```zsh
    # nono's stock profile lets opencode reach systemd's socket on Linux, and so escape.
    local profile=nolabs-ai/opencode
    [[ $OSTYPE == linux* ]] && profile=opencode-sandbox
    profile=${NONO_OPENCODE_PROFILE:-$profile}
```

Check: in the script below, `opencode linux` goes from FAIL to ok. `claude linux` still fails until cycle 3. Plan 4's script still prints `all ok`. Then, with the real tools, `opencode models` works from `~/Projects`.

```zsh
# usage: zsh -f check-wrapper.zsh <path to nono.zsh>
source $1
unset NONO_OPENCODE_PROFILE NONO_CLAUDE_PROFILE
T=$(mktemp -d); mkdir $T/bin; export AGENT_START_DIRS=$T; cd $T
print '#!/bin/sh\n[ "$1" = --version ] && exit 0\necho "$3"' > bin/nono
print '#!/bin/sh' | tee bin/opencode > bin/claude
chmod +x bin/*; path=($T/bin $path)
is() { [[ $2 == $3 ]] && print "ok   $1" || print "FAIL $1: got $2" }
is "opencode linux"    "$(OSTYPE=linux-gnu opencode)"            opencode-sandbox
is "opencode mac"      "$(OSTYPE=darwin25.0 opencode)"           nolabs-ai/opencode
is "opencode override" "$(NONO_OPENCODE_PROFILE=other opencode)" other
is "claude linux"      "$(OSTYPE=linux-gnu claude)"              claude-code-sandbox
is "claude mac"        "$(OSTYPE=darwin25.0 claude)"             claude-code-local
is "claude override"   "$(NONO_CLAUDE_PROFILE=other claude)"     other
cd /; rm -r $T
```

### 3. Do the same for Claude

In `claude()`, replace the `NONO_CLAUDE_PROFILE=` line, and pass `"$profile"` to `nono run`:

```zsh
    # The Mac profile has no socket checks, so on Linux Claude could escape through systemd.
    local profile=claude-code-local
    [[ $OSTYPE == linux* ]] && profile=claude-code-sandbox
    profile=${NONO_CLAUDE_PROFILE:-$profile}
```

Check: all six lines of the script print ok, and plan 4's script still prints `all ok`.

### 4. Document it in the README

Add "Sandbox profiles" before "opencode servers":
- Which profile each tool uses on Linux and macOS, and that `NONO_CLAUDE_PROFILE` and `NONO_OPENCODE_PROFILE` override them.
- That the Linux profiles block local sockets such as systemd and D-Bus, that opencode also cannot reach the SSH agent or Docker, and that it can escape with nono's stock profile.
- That a new Linux machine needs the profiles linked, which `make install` does.
- Not to run a `nono run` command opencode suggests after a refusal, because it leaves out this profile.

Check: names and claims match the code.

## Activation

On the server, close all opencode sessions and open a new shell. `~/.zshrc.local` needs no change. On the Mac, just pull.

## Acceptance (user)

On the server:

1. In a project, open opencode and do some ordinary work, including running the project's tests.
2. While it is open, run `pgrep -af 'nono run'` in another terminal. It shows `--profile opencode-sandbox`.

On the Mac, start `claude` and `opencode` as usual.

## Rollback

Revert cycles 4 to 1, in that order, delete `~/.config/nono/profiles/opencode-sandbox.json`, and open a new shell. That reopens the escape.

## Deviations

None yet.
