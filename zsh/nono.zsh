opencode() {
    NONO_OPENCODE_PROFILE=${NONO_OPENCODE_PROFILE:-nolabs-ai/opencode}

    if ! whence -p opencode &>/dev/null; then
        echo "opencode is not installed" >&2
        return 1
    fi

    # only ever start in a sandbox
    if nono --version &>/dev/null; then
        nono run --profile "$NONO_OPENCODE_PROFILE" \
            --allow-cwd \
            --read "$HOME/.local/share/mise" \
            --allow "$HOME/.agents/skills" \
            -- opencode "$@"
    else
        echo "nono is not available, refusing to run opencode without a sandbox" >&2
        echo "To run it unsandboxed anyway: command opencode" >&2
        return 1
    fi
}

claude() {
    NONO_CLAUDE_PROFILE=${NONO_CLAUDE_PROFILE:-claude-code-local}

    if ! whence -p claude &>/dev/null; then
        echo "claude is not installed" >&2
        return 1
    fi

    # only ever start in a sandbox
    if nono --version &>/dev/null; then
        HERDR_AGENT=claude nono run --profile "$NONO_CLAUDE_PROFILE" \
            --allow-cwd \
            -- claude "$@"
    else
        echo "nono is not available, refusing to run claude without a sandbox" >&2
        echo "To run it unsandboxed anyway: command claude" >&2
        return 1
    fi
}
