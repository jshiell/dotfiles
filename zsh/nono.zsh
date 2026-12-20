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

# opencode normally leaves a server running, confined to the first session's sandbox, and
# later sessions join it. These commands need that server, or reject --standalone.
_opencode_accepts_standalone() {
    case ${1:-} in
        acp|api|debug|serve|service|uninstall|update|upgrade) return 1 ;;
    esac
    [[ -z ${(M)@:#--(standalone|server|server=*)} ]]
}

opencode() {
    # nono's stock profile lets opencode reach systemd's socket on Linux, and so escape.
    local profile=nolabs-ai/opencode
    [[ $OSTYPE == linux* ]] && profile=opencode-sandbox
    profile=${NONO_OPENCODE_PROFILE:-$profile}

    if ! whence -p opencode &>/dev/null; then
        echo "opencode is not installed" >&2
        return 1
    fi

    _agent_may_start_here || return 1

    local -a standalone=()
    _opencode_accepts_standalone "$@" && standalone=(--standalone)

    # only ever start in a sandbox
    if nono --version &>/dev/null; then
        nono run --profile "$profile" \
            --allow-cwd \
            --read "$HOME/.local/share/mise" \
            --allow "$HOME/.agents/skills" \
            -- opencode "${standalone[@]}" "$@"
    else
        echo "nono is not available, refusing to run opencode without a sandbox" >&2
        echo "To run it unsandboxed anyway: command opencode --standalone" >&2
        return 1
    fi
}

claude() {
    # The Mac profile has no socket checks, so on Linux Claude could escape through systemd.
    local profile=claude-code-local
    [[ $OSTYPE == linux* ]] && profile=claude-code-sandbox
    profile=${NONO_CLAUDE_PROFILE:-$profile}

    if ! whence -p claude &>/dev/null; then
        echo "claude is not installed" >&2
        return 1
    fi

    _agent_may_start_here || return 1

    # only ever start in a sandbox
    if nono --version &>/dev/null; then
        HERDR_AGENT=claude nono run --profile "$profile" \
            --allow-cwd \
            -- claude "$@"
    else
        echo "nono is not available, refusing to run claude without a sandbox" >&2
        echo "To run it unsandboxed anyway: claude-host" >&2
        return 1
    fi
}

# Claude without a sandbox. Sandboxed agents can edit ~/.claude and project settings, which
# can name commands to run, so this uses its own config and ignores project settings.
claude-host() {
    CLAUDE_CONFIG_DIR="$HOME/.claude-host" command claude --setting-sources user "$@"
}
