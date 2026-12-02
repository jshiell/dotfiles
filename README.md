# DotFiles

Dot files. Oh, the dot files.

For a new Mac, try [the bootstrap](https://github.com/jshiell/mac-bootstrap).

## Architecture

### Bootstrap

Symlinking is handled either by the `Makefile` in this repo or by the separate [mac-bootstrap](https://github.com/jshiell/mac-bootstrap) Ansible project.

```
git clone git@github.com:jshiell/dotfiles.git ~/dotfiles
cd ~/dotfiles
make install
```

`make status` shows the current state of all managed symlinks. `make uninstall` removes them.

### Git

`~/.gitconfig` symlinks to `gitconfig`, which ends with `[include] path = ~/.gitconfig.os`. `make install` links `~/.gitconfig.os` to `gitconfig.macos` or `gitconfig.linux` according to `uname -s`; each holds the signing key for that OS, and the macOS one also sets `gpg.ssh.program` to 1Password's `op-ssh-sign`. Run `make install` on every machine after pulling this change, or commit signing loses its key. On an unsupported OS the link step fails with `Unsupported OS`.

An existing `~/.gitconfig.os` is treated as up to date, so after changing which file an OS maps to, `rm ~/.gitconfig.os` and re-run `make install`.

On Linux no `gpg.ssh.program` is set, so git signs with `ssh-keygen` and needs an `ssh-agent` (`SSH_AUTH_SOCK`) that holds the Linux signing key.

### Shell (Zsh)

`~/.zshrc` symlinks to `zsh/zshrc`, which resolves its own location through symlinks and then sources every `*.zsh` file in the same directory alphabetically. Each file is responsible for a single tool or concern:

| File | Purpose |
|---|---|
| `brew.zsh` | Homebrew path setup (Linux/Intel/ARM), `bat` and `prettyping` aliases |
| `config.zsh` | History, keybindings, completions |
| `editor.zsh` | Sets `$EDITOR` |
| `gpg.zsh` | Sets `GPG_TTY` for pinentry |
| `mise.zsh` | [mise](https://mise.jdx.dev/) polyglot version manager |
| `rustup.zsh` | Cargo `bin` path |
| `starship.zsh` | [Starship](https://starship.rs/) prompt init |
| `znap.zsh` | [Znap](https://github.com/marlonrichert/zsh-snap) plugin manager; loads ohmyzsh plugins and zsh-syntax-highlighting |
| `zoxide.zsh` | [zoxide](https://github.com/ajeetdsouza/zoxide) smart `cd` init |

### Prompt

Configured via `starship.toml` using the `gruvbox_dark` preset. Starship is initialised last, after the Znap/ohmyzsh stack, so it takes precedence over any ohmyzsh theme.

### Vim

`~/.vimrc` symlinks to `vim/vimrc` and `~/.vim` symlinks to `vim/`. Plugin management uses [Pathogen](https://github.com/tpope/vim-pathogen) (vendored in `vim/autoload/`) with plugins stored as git submodules in `vim/bundle/`:

- `vim-colors-solarized` — colour scheme
- `vim-airline` + `vim-airline-themes` — status bar
- `command-t` — fuzzy file finder

### Helix

`~/.config/helix` symlinks to `helix/`. Uses the `solarized_dark` theme.

### Zed

`~/.config/zed` symlinks to `zed/`. Settings use the NeoSolarized theme (system-adaptive light/dark) with Monaspace Neon NF as the buffer font.

### Terminal

`~/.config/ghostty` symlinks to `ghostty/`. Font is Monaspace Neon NF.
