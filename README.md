# DotFiles

Dot files. Oh, the dot files.

For a new Mac, try [the bootstrap](https://github.com/jshiell/mac-bootstrap).

## Architecture

### Bootstrap

`make install` links the files into place. On a new Mac, [mac-bootstrap](https://github.com/jshiell/mac-bootstrap) clones this repo and runs it for you.

```
git clone --recurse-submodules git@github.com:jshiell/dotfiles.git ~/dotfiles
cd ~/dotfiles
make install
```

The Vim plugins are submodules. If they are missing from an existing clone, run `git submodule update --init`.

`make install` runs a script from `agents/scripts/`, and sandboxed Claude can edit everything in `~/dotfiles/agents`. Before running it again, check for changes you did not make:

```
git diff HEAD -- agents
git status --short --ignored agents
```

`agents/build/` holds generated files, so expect to see it listed as ignored. Look into anything else that is.

A link is ours if it points into the folder you run `make` from. `make install` leaves your own files, and working links to somewhere else, and names them at the end. It replaces a broken link that has a name we use. To let it link one it left, move yours aside and run it again.

Both `make install` and `make uninstall` remove links to files since deleted from this repo, but only among the nono profiles, agents, commands and skills. They also remove a link you made there yourself, if it points at something in this repo that `make` does not link and has the same name. If something else is dropped, such as `helix`, remove its link yourself. `make uninstall` leaves your own files and links to somewhere else.

`make status` shows the state of each link:

| Word | Meaning |
| --- | --- |
| `ok` | Points into this folder. It may still be the wrong file, such as the other system's `~/.gitconfig.os` |
| `dead` | Points into this folder, but its target is missing |
| `other` | Points somewhere else |
| `err` | A file or folder is there instead of a link |
| `miss` | Nothing is there |
| `old` | Points into this folder, but is not one of the links `make` manages now, usually because its file was deleted. The next `make install` removes it |

### Git

`~/.gitconfig` symlinks to `gitconfig`, which ends with `[include] path = ~/.gitconfig.os`. `make install` links `~/.gitconfig.os` to `gitconfig.macos` or `gitconfig.linux` according to `uname -s`; each holds the signing key for that OS, and the macOS one also sets `gpg.ssh.program` to 1Password's `op-ssh-sign`. Run `make install` on every machine after pulling this change, or commit signing loses its key. On an unsupported OS the link step fails with `Unsupported OS`.

An existing `~/.gitconfig.os` is treated as up to date, so after changing which file an OS maps to, `rm ~/.gitconfig.os` and re-run `make install`.

On Linux no `gpg.ssh.program` is set, so git signs with `ssh-keygen` and needs an `ssh-agent` (`SSH_AUTH_SOCK`) that holds the Linux signing key.

### Where agents can start

An agent can write to the folder it starts in, so `claude` and `opencode` only start in `~/Projects` and below. To use other folders, set them in `~/.zshrc.local`. This replaces the default:

```
AGENT_START_DIRS=("$HOME/Projects" "$HOME/work")
```

Use absolute paths, as others are ignored. Do not list a folder that sits inside one agents can write to, because an agent could swap it for a link to somewhere else.

For a one-off exception that keeps the sandbox, run `AGENT_START_DIRS=$PWD claude`.

To let an agent work on this repo, give it a clone under `~/Projects`. Clone from GitHub or with `--no-hardlinks`, as a plain local clone shares files with the original's `.git`. Then fetch the clone's branch into `~/dotfiles` and review the diff there, not in the clone, whose git settings an agent can edit.

### Running Claude without the sandbox

Use `claude-host`, not `command claude`. Sandboxed agents can edit `~/.claude` and project settings, which can name commands to run. `claude-host` ignores both and uses its own `~/.claude-host`, which they cannot write to.

Set it up once on each machine. Read the copy, not the original, and look for `@` imports, which pull in other files:

```
mkdir -m 700 ~/.claude-host
cp ~/dotfiles/agents/instructions.md ~/.claude-host/CLAUDE.md
less ~/.claude-host/CLAUDE.md
claude-host auth login
```

- Copy and read the instructions again when they change. Do not link them, or skills, from anywhere agents can write.
- It has its own history, memory, plugins and skills. Add any settings or MCP servers you need to `~/.claude-host`.
- It still works on files agents can edit, and git obeys commands named in a project's `.git/config`. Use it only where you would run git yourself, or in a fresh clone.
- On macOS, sandboxed Claude may be able to read its login, because nono's Claude profile allows access to `~/Library/Keychains`. This is untested.

Sandboxed Claude cannot use `~/.harness`. Run Factory from your own shell, not `claude-host`, whose config folder Factory's agents would inherit but cannot read.

### Sandbox profiles

The `claude` and `opencode` wrappers choose a nono profile for the system they run on:

| Tool | Linux | macOS |
|------|-------|-------|
| `claude` | `claude-code-sandbox` | `claude-code-local` |
| `opencode` | `opencode-sandbox` | nono's stock `nolabs-ai/opencode` |

Set `NONO_CLAUDE_PROFILE` or `NONO_OPENCODE_PROFILE` to use another.

The Linux profiles block local sockets such as systemd's and D-Bus. Without that, an agent can ask systemd to run commands outside the sandbox, as opencode can with the stock profile. Claude can still reach the SSH agent and the agents' Docker daemon; opencode cannot.

- A new Linux machine needs these profiles linked, which `make install` does. nono refuses to start if a profile is missing.
- After a refusal, opencode may suggest a `nono run` command. Do not run it: it leaves out this profile.

### Secrets

Claude Code is blocked from reading secret files and running commands that print secrets. Instead, it asks you to run them, using `op run` or `op inject` if `op` is installed. Managed settings hold the deny rules and a hook (`claude/secret_guard.py`) that checks each call. The sandbox profiles also remove secret environment variables, and on macOS block `op`, `.env` files in the working folder and some credential files. None of this covers opencode.

Run the tests with `make test`.

Install on each machine, from your own shell. Sandboxed agents can edit these files, so read them first:

```sh
# macOS
D="/Library/Application Support/ClaudeCode"
# Linux: D=/etc/claude-code
sudo install -d -m 755 "$D/managed-settings.d" /etc/claude-code
sudo install -o root -m 755 ~/dotfiles/claude/secret_guard.py /etc/claude-code/claude-secret-guard
sudo install -o root -m 644 ~/dotfiles/claude/managed-settings.json "$D/managed-settings.d/50-secret-guard.json"
```

Install again after either file changes. The hook needs `/usr/bin/python3`.

To check it, start `claude`: `/status` should list managed settings, and asking it to read a `.env` file or run `op item list` should be refused.

If the hook fails, every call it checks is blocked, so remove it from a normal terminal (set `D` as above):

```sh
sudo rm "$D/managed-settings.d/50-secret-guard.json" /etc/claude-code/claude-secret-guard
```

What stops working inside Claude:

- Claude running `op`. In sandboxed Claude on macOS, this includes `!` commands.
- On macOS, anything that reads a project `.env`: apps, tests, `docker compose`, and `mise` if it loads the file.
- On macOS, builds that need `~/.gradle/gradle.properties` or `~/.m2/settings.xml`.
- In sandboxed Claude, variables such as `GH_TOKEN` and `GITHUB_TOKEN` are removed, so `gh` may not authenticate and `mise` may hit GitHub rate limits.

`claude-host` gets the rules and hook, but not the sandbox blocks.

This stops accidents, not a determined agent: a script can still open files the sandbox does not block.

### opencode servers

opencode normally leaves a server running that later sessions join, with the first session's access. The `opencode` wrapper adds `--standalone`, so each session has its own. Without the sandbox, run `command opencode --standalone`: leaving the flag out starts an unsandboxed server that sandboxed sessions can use.

`acp`, `api`, `debug`, `serve` and `service` do not get the flag, so they can still start or use a shared server. To find one, run `pgrep -fl 'opencode.*serve'`, then stop it with `kill <pid>`.

### Docker for sandboxed agents (Linux)

`agent-docker/setup.sh` sets up a rootless Docker daemon under its own user, `agentdocker`. The `claude-code-sandbox` nono profile lets Claude reach that daemon's socket and nothing else of Docker's. Agents cannot normally start in `agent-docker`, but do not rely on that for something root runs: never run the script from here with `sudo`. Copy it, read the copy, then run the copy:

```
sudo install -o root -g root -m 0700 ~/dotfiles/agent-docker/setup.sh /root/agent-docker-setup.sh
sudo less /root/agent-docker-setup.sh
sudo /root/agent-docker-setup.sh
```

Then turn off the root Docker daemon and leave the `docker` group, since access to that daemon is equivalent to root. The second command reports an error if you were never in the group, which is harmless:

```
sudo systemctl disable --now docker.socket docker.service containerd.service
sudo gpasswd -d "$USER" docker
```

Reboot afterwards so that running sessions pick up the group changes.

- Containers cannot mount project folders or anything else private to your user. Use `docker cp` or build an image instead.
- Published ports default to `127.0.0.1`, but an agent can override that, including with `--net=host`.
- All sessions share the daemon and can see each other's containers. `docker login` in a sandbox stores credentials where every Claude session can read them.
- Do not use this socket from an unsandboxed shell: agents control the daemon, so it is not trusted.
- If you suspect tampering, remove the `agentdocker` user and set it up again. Re-running the script is not enough. Removal steps are in `docs/plans/2-sandboxed-docker.md`.

Run `docker system prune` from a sandboxed session to reclaim disk space. Restart the daemon after upgrading Docker, as package upgrades do not:

```
sudo -u agentdocker env XDG_RUNTIME_DIR=/run/user/$(id -u agentdocker) systemctl --user restart docker
sudo journalctl _UID=$(id -u agentdocker)
```

The second command shows its logs.

### The `tdd` skill

The agent instructions and the `implement-plan` skill use a `tdd` skill that is not in this repo. It comes from [mattpocock/skills](https://github.com/mattpocock/skills). opencode also reads Claude's skills, so install it for Claude and Codex:

```
npx skills@latest add mattpocock/skills --skill tdd -g -a claude-code -a codex
```

### Shell (Zsh)

`~/.zshrc` symlinks to `zsh/zshrc`, which resolves its own location through symlinks and then sources every `*.zsh` file in the same directory, in name order. The Homebrew file starts with a number so that it loads first, as other files look for tools it puts on the `PATH`. Each file is responsible for a single tool or concern:

| File | Purpose |
|---|---|
| `00-brew.zsh` | Homebrew path setup (Linux/Intel/ARM) |
| `aliases.zsh` | Uses `bat` for `cat` and `prettyping` for `ping`, if installed |
| `config.zsh` | History, keybindings, completions |
| `editor.zsh` | Sets `$EDITOR` |
| `gpg.zsh` | Sets `GPG_TTY` for pinentry |
| `hass.zsh` | Runs `hass-cli` with the Home Assistant address and token from 1Password |
| `mise.zsh` | [mise](https://mise.jdx.dev/) polyglot version manager |
| `nono.zsh` | Runs `claude` and `opencode` in a [nono](https://github.com/nolabs-ai/nono) sandbox, only from allowed folders, and `claude-host` without one |
| `op.zsh` | 1Password CLI completions |
| `rustup.zsh` | Cargo `bin` path |
| `starship.zsh` | [Starship](https://starship.rs/) prompt init |
| `znap.zsh` | [Znap](https://github.com/marlonrichert/zsh-snap) plugin manager; loads ohmyzsh plugins, zsh-syntax-highlighting, zsh-completions and zsh-fzf-history-search |
| `zoxide.zsh` | [zoxide](https://github.com/ajeetdsouza/zoxide) smart `cd` init |

### Prompt

Configured via `starship.toml` using the `gruvbox_dark` preset. Starship loads before Znap, which skips its own theme when Starship is installed.

### Vim

`~/.vimrc` symlinks to `vim/vimrc` and `~/.vim` symlinks to `vim/`. Plugin management uses [Pathogen](https://github.com/tpope/vim-pathogen) (vendored in `vim/autoload/`) with plugins stored as git submodules in `vim/bundle/`:

- `vim-colors-solarized` — colour scheme
- `vim-airline` + `vim-airline-themes` — status bar

### Helix

`~/.config/helix` symlinks to `helix/`. Uses the `solarized_dark` theme.

### Zed

`~/.config/zed` symlinks to `zed/`. Settings use the NeoSolarized theme (system-adaptive light/dark) with Monaspace Neon NF as the buffer font.

### Terminal

`~/.config/ghostty` symlinks to `ghostty/`. Font is Monaspace Neon NF.
