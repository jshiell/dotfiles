DOTFILES := $(shell pwd)

# Git has no OS-conditional include, so ~/.gitconfig.os is linked to the file for this OS.
# Left empty on an unsupported OS; the link recipe reports it so other targets keep working.
UNAME_S := $(shell uname -s)
ifeq ($(UNAME_S),Darwin)
OS_GITCONFIG := gitconfig.macos
else ifeq ($(UNAME_S),Linux)
OS_GITCONFIG := gitconfig.linux
else
OS_GITCONFIG :=
endif

NONO_PROFILE_DIR := $(HOME)/.config/nono/profiles
NONO_PROFILES := $(notdir $(wildcard $(DOTFILES)/nono/profiles/*))

CLAUDE_AGENT_DIR := $(HOME)/.claude/agents
OPENCODE_AGENT_DIR := $(HOME)/.config/opencode/agents
CODEX_AGENT_DIR := $(HOME)/.codex/agents

# Each agent has one templated source in agents/agent-definitions/; agents/build/claude-agents/,
# agents/build/opencode-agents/ and agents/build/codex-agents/ are generated from it (see the pattern
# rules below) and gitignored. Codex agents are whole-file TOML, not markdown, so CODEX_AGENTS carries
# the .toml extension instead of reusing AGENT_DEFINITIONS directly.
AGENT_DEFINITIONS := $(notdir $(wildcard $(DOTFILES)/agents/agent-definitions/*.md))
CLAUDE_AGENTS := $(AGENT_DEFINITIONS)
OPENCODE_AGENTS := $(AGENT_DEFINITIONS)
CODEX_AGENTS := $(AGENT_DEFINITIONS:.md=.toml)

CLAUDE_COMMAND_DIR := $(HOME)/.claude/commands
OPENCODE_COMMAND_DIR := $(HOME)/.config/opencode/commands
CODEX_COMMAND_DIR := $(HOME)/.codex/prompts

# Each command has one templated source in agents/command-definitions/; agents/build/claude-commands/,
# agents/build/opencode-commands/ and agents/build/codex-commands/ are generated from it (see the
# pattern rules below) and gitignored.
COMMAND_DEFINITIONS := $(notdir $(wildcard $(DOTFILES)/agents/command-definitions/*.md))
CLAUDE_COMMANDS := $(COMMAND_DEFINITIONS)
OPENCODE_COMMANDS := $(COMMAND_DEFINITIONS)
CODEX_COMMANDS := $(COMMAND_DEFINITIONS)

CLAUDE_SKILL_DIR := $(HOME)/.claude/skills
AGENTS_SKILL_DIR := $(HOME)/.agents/skills
CODEX_SKILL_DIR := $(HOME)/.codex/skills
SKILLS := $(notdir $(wildcard $(DOTFILES)/agents/skills/*))

LINKS := \
	$(HOME)/.curlrc \
	$(HOME)/.gitconfig \
	$(HOME)/.gitconfig.os \
	$(HOME)/.vim \
	$(HOME)/.vimrc \
	$(HOME)/.zshrc \
	$(HOME)/.claude/CLAUDE.md \
	$(HOME)/.codex/AGENTS.md \
	$(HOME)/.config/ghostty \
	$(HOME)/.config/helix \
	$(HOME)/.config/starship.toml \
	$(HOME)/.config/zed \
	$(HOME)/.config/opencode/instructions.md \
	$(HOME)/.config/mise/config.toml \
	$(HOME)/.ssh/allowed_signers \
	$(addprefix $(NONO_PROFILE_DIR)/,$(NONO_PROFILES)) \
	$(addprefix $(CLAUDE_AGENT_DIR)/,$(CLAUDE_AGENTS)) \
	$(addprefix $(OPENCODE_AGENT_DIR)/,$(OPENCODE_AGENTS)) \
	$(addprefix $(CODEX_AGENT_DIR)/,$(CODEX_AGENTS)) \
	$(addprefix $(CLAUDE_COMMAND_DIR)/,$(CLAUDE_COMMANDS)) \
	$(addprefix $(OPENCODE_COMMAND_DIR)/,$(OPENCODE_COMMANDS)) \
	$(addprefix $(CODEX_COMMAND_DIR)/,$(CODEX_COMMANDS)) \
	$(addprefix $(CLAUDE_SKILL_DIR)/,$(SKILLS)) \
	$(addprefix $(AGENTS_SKILL_DIR)/,$(SKILLS)) \
	$(addprefix $(CODEX_SKILL_DIR)/,$(SKILLS))

# Shell test: does the link $(1) point into this repo? Anything else belongs to someone else, including
# a relative link, or one into a folder with a similar name.
IS_OURS = case "$$(readlink "$(1)")" in */../*) false ;; "$(DOTFILES)"/*) true ;; *) false ;; esac

# Shell function: prints the state of the link $1, one of
#   ok    our link        dead  our link, but its target is missing
#   other a link to somewhere else, broken or not
#   err   not a link      miss  nothing there
# macOS has Make 3.81, which does not accept "define NAME =".
define LINK_STATE
link_state() { \
	if [ -L "$$1" ]; then \
		if ! $(call IS_OURS,$$1); then echo other; \
		elif [ -e "$$1" ]; then echo ok; \
		else echo dead; \
		fi; \
	elif [ -e "$$1" ]; then echo err; \
	else echo miss; \
	fi; \
}
endef

# The folders whose contents follow the files in this repo, so links there can outlive their file.
LINK_DIRS := \
	$(NONO_PROFILE_DIR) \
	$(CLAUDE_AGENT_DIR) $(OPENCODE_AGENT_DIR) $(CODEX_AGENT_DIR) \
	$(CLAUDE_COMMAND_DIR) $(OPENCODE_COMMAND_DIR) $(CODEX_COMMAND_DIR) \
	$(CLAUDE_SKILL_DIR) $(AGENTS_SKILL_DIR) $(CODEX_SKILL_DIR)

# Shell function: prints our links to files that have since been deleted from this repo, one per line.
# Every link made in LINK_DIRS points into one of the folders in IS_FROM_LINK_SOURCE and has its target's
# name; one that does not is a link you made yourself.
IS_FROM_LINK_SOURCE = case "$$(readlink "$(1)")" in \
	"$(DOTFILES)"/agents/build/*|"$(DOTFILES)"/agents/skills/*|"$(DOTFILES)"/nono/profiles/*) true ;; *) false ;; esac

define STALE_LINKS
stale_links() { \
	for link in $(addsuffix /*,$(LINK_DIRS)); do \
		if [ -L "$$link" ] && $(call IS_OURS,$$link) && $(call IS_FROM_LINK_SOURCE,$$link) \
			&& [ "$$(basename "$$link")" = "$$(basename "$$(readlink "$$link")")" ]; then \
			case " $(LINKS) " in *" $$link "*) ;; *) echo "$$link" ;; esac; \
		fi; \
	done; \
}
endef

define REMOVE_STALE_LINKS
$(STALE_LINKS); \
stale_links | while IFS= read -r link; do \
	echo "Removing $$link (no longer in this repo)"; \
	rm "$$link"; \
done
endef

.PHONY: install
install: $(LINKS) ## Symlink all dotfiles into place
	@$(REMOVE_STALE_LINKS)
	@$(LINK_STATE); \
	skipped=0; \
	for link in $(LINKS); do \
		state=$$(link_state "$$link"); \
		if [ "$$state" = other ]; then \
			echo "Not linked: $$link (links to $$(readlink "$$link"))"; \
			skipped=$$((skipped + 1)); \
		elif [ "$$state" = err ]; then \
			echo "Not linked: $$link (exists but is not a symlink)"; \
			skipped=$$((skipped + 1)); \
		fi; \
	done; \
	if [ "$$skipped" -eq 0 ]; then echo "Done."; else echo "Done, but $$skipped not linked."; fi

# Files generated by pattern rules (agents/build/claude-agents/%, agents/build/opencode-agents/%,
# agents/build/codex-agents/%, agents/build/claude-commands/%, agents/build/opencode-commands/%,
# agents/build/codex-commands/%) must not be treated as disposable intermediates -- the symlinks in
# $(CLAUDE_AGENT_DIR)/$(OPENCODE_AGENT_DIR)/$(CODEX_AGENT_DIR)/$(CLAUDE_COMMAND_DIR)/
# $(OPENCODE_COMMAND_DIR)/$(CODEX_COMMAND_DIR) point straight at them, so make must not delete them
# after building.
.SECONDARY:

.PHONY: uninstall
uninstall: ## Remove all managed symlinks
	@$(LINK_STATE); \
	for link in $(LINKS); do \
		state=$$(link_state "$$link"); \
		if [ "$$state" = ok ] || [ "$$state" = dead ]; then \
			echo "Removing $$link"; \
			rm "$$link"; \
		elif [ "$$state" = other ]; then \
			echo "Leaving $$link (links to $$(readlink "$$link"))"; \
		fi; \
	done
	@$(REMOVE_STALE_LINKS)
	@echo "Done."

.PHONY: status
status: ## Show the state of each managed symlink
	@$(LINK_STATE); \
	for link in $(LINKS); do \
		state=$$(link_state "$$link"); \
		note=; \
		[ -e "$$link" ] || note=" (target missing)"; \
		if [ "$$state" = ok ]; then echo "  ok  $$link -> $$(readlink "$$link")"; \
		elif [ "$$state" = dead ]; then echo "dead  $$link -> $$(readlink "$$link")$$note"; \
		elif [ "$$state" = other ]; then echo "other $$link -> $$(readlink "$$link")$$note"; \
		elif [ "$$state" = err ]; then echo " err  $$link (exists but is not a symlink)"; \
		else echo "miss  $$link"; \
		fi; \
	done
	@$(STALE_LINKS); \
	stale_links | while IFS= read -r link; do \
		echo " old  $$link -> $$(readlink "$$link") (no longer in this repo)"; \
	done

.PHONY: test
test: ## Run the tests
	python3 -m unittest discover -s claude
	python3 -m unittest discover -s tests

.PHONY: help
help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  %-12s %s\n", $$1, $$2}'

.DEFAULT_GOAL := help

# --- Links ---

$(HOME)/.curlrc:
	ln -sfn $(DOTFILES)/curlrc $@

$(HOME)/.gitconfig:
	ln -sfn $(DOTFILES)/gitconfig $@

$(HOME)/.gitconfig.os:
	@test -n "$(OS_GITCONFIG)" || { echo "Unsupported OS: $(UNAME_S)" >&2; exit 1; }
	ln -sfn $(DOTFILES)/$(OS_GITCONFIG) $@
	
$(HOME)/.vim:
	ln -sfn $(DOTFILES)/vim $@

$(HOME)/.vimrc:
	ln -sfn $(DOTFILES)/vim/vimrc $@

$(HOME)/.zshrc:
	ln -sfn $(DOTFILES)/zsh/zshrc $@

$(HOME)/.config:
	mkdir -p $@

$(HOME)/.config/ghostty: | $(HOME)/.config
	ln -sfn $(DOTFILES)/ghostty $@

$(HOME)/.config/helix: | $(HOME)/.config
	ln -sfn $(DOTFILES)/helix $@

$(HOME)/.config/starship.toml: | $(HOME)/.config
	ln -sfn $(DOTFILES)/starship.toml $@

$(HOME)/.config/zed: | $(HOME)/.config
	ln -sfn $(DOTFILES)/zed $@

$(HOME)/.config/mise: | $(HOME)/.config
	mkdir -p $@

$(HOME)/.config/mise/config.toml: | $(HOME)/.config/mise
	ln -sfn $(DOTFILES)/mise/config.toml $@

$(HOME)/.ssh:
	mkdir -p $@

$(HOME)/.ssh/allowed_signers: | $(HOME)/.ssh
	ln -sfn $(DOTFILES)/allowed_signers $@

$(NONO_PROFILE_DIR):
	mkdir -p $@

$(NONO_PROFILE_DIR)/%: | $(NONO_PROFILE_DIR)
	ln -sfn $(DOTFILES)/nono/profiles/$* $@

$(HOME)/.config/opencode:
	mkdir -p $@

$(HOME)/.config/opencode/instructions.md: | $(HOME)/.config/opencode
	ln -sfn $(DOTFILES)/agents/instructions.md $@

$(HOME)/.claude:
	mkdir -p $@

$(HOME)/.claude/CLAUDE.md: | $(HOME)/.claude
	ln -sfn $(DOTFILES)/agents/instructions.md $@

$(HOME)/.codex:
	mkdir -p $@

$(HOME)/.codex/AGENTS.md: | $(HOME)/.codex
	ln -sfn $(DOTFILES)/agents/instructions.md $@

$(CLAUDE_AGENT_DIR):
	mkdir -p $@

# Generated files are newer than most of what they could replace, so make runs these link rules even
# when something is already there. Only a missing file, a broken link or a link into this repo is ours
# to replace. The generated file must stay a normal prerequisite, so that make keeps it up to date.
define LINK_GENERATED
@if [ ! -e "$@" ] || $(call IS_OURS,$@); then \
	echo "ln -sfn $< $@"; \
	ln -sfn "$<" "$@"; \
fi
endef

# Generate the platform-specific agent file from its templated source.
$(DOTFILES)/agents/build/claude-agents/%.md: $(DOTFILES)/agents/agent-definitions/%.md $(DOTFILES)/agents/scripts/generate-definition.py
	@mkdir -p $(DOTFILES)/agents/build/claude-agents
	python3 -I $(DOTFILES)/agents/scripts/generate-definition.py --target claude $< $@

$(DOTFILES)/agents/build/opencode-agents/%.md: $(DOTFILES)/agents/agent-definitions/%.md $(DOTFILES)/agents/scripts/generate-definition.py
	@mkdir -p $(DOTFILES)/agents/build/opencode-agents
	python3 -I $(DOTFILES)/agents/scripts/generate-definition.py --target opencode $< $@

$(DOTFILES)/agents/build/codex-agents/%.toml: $(DOTFILES)/agents/agent-definitions/%.md $(DOTFILES)/agents/scripts/generate-definition.py
	@mkdir -p $(DOTFILES)/agents/build/codex-agents
	python3 -I $(DOTFILES)/agents/scripts/generate-definition.py --target codex $< $@

$(CLAUDE_AGENT_DIR)/%: $(DOTFILES)/agents/build/claude-agents/% | $(CLAUDE_AGENT_DIR)
	$(LINK_GENERATED)

$(OPENCODE_AGENT_DIR): | $(HOME)/.config/opencode
	mkdir -p $@

$(OPENCODE_AGENT_DIR)/%: $(DOTFILES)/agents/build/opencode-agents/% | $(OPENCODE_AGENT_DIR) $(HOME)/.config/opencode/agent-memory
	$(LINK_GENERATED)

$(HOME)/.config/opencode/agent-memory: | $(HOME)/.config/opencode
	mkdir -p $@

$(CODEX_AGENT_DIR): | $(HOME)/.codex
	mkdir -p $@

$(CODEX_AGENT_DIR)/%: $(DOTFILES)/agents/build/codex-agents/% | $(CODEX_AGENT_DIR)
	$(LINK_GENERATED)

# Generate the platform-specific command file from its templated source.
$(DOTFILES)/agents/build/claude-commands/%.md: $(DOTFILES)/agents/command-definitions/%.md $(DOTFILES)/agents/scripts/generate-definition.py
	@mkdir -p $(DOTFILES)/agents/build/claude-commands
	python3 -I $(DOTFILES)/agents/scripts/generate-definition.py --target claude $< $@

$(DOTFILES)/agents/build/opencode-commands/%.md: $(DOTFILES)/agents/command-definitions/%.md $(DOTFILES)/agents/scripts/generate-definition.py
	@mkdir -p $(DOTFILES)/agents/build/opencode-commands
	python3 -I $(DOTFILES)/agents/scripts/generate-definition.py --target opencode $< $@

$(DOTFILES)/agents/build/codex-commands/%.md: $(DOTFILES)/agents/command-definitions/%.md $(DOTFILES)/agents/scripts/generate-definition.py
	@mkdir -p $(DOTFILES)/agents/build/codex-commands
	python3 -I $(DOTFILES)/agents/scripts/generate-definition.py --target codex $< $@

$(CLAUDE_COMMAND_DIR):
	mkdir -p $@

$(CLAUDE_COMMAND_DIR)/%: $(DOTFILES)/agents/build/claude-commands/% | $(CLAUDE_COMMAND_DIR)
	$(LINK_GENERATED)

$(OPENCODE_COMMAND_DIR): | $(HOME)/.config/opencode
	mkdir -p $@

$(OPENCODE_COMMAND_DIR)/%: $(DOTFILES)/agents/build/opencode-commands/% | $(OPENCODE_COMMAND_DIR)
	$(LINK_GENERATED)

$(CODEX_COMMAND_DIR): | $(HOME)/.codex
	mkdir -p $@

$(CODEX_COMMAND_DIR)/%: $(DOTFILES)/agents/build/codex-commands/% | $(CODEX_COMMAND_DIR)
	$(LINK_GENERATED)

$(CLAUDE_SKILL_DIR):
	mkdir -p $@

$(CLAUDE_SKILL_DIR)/%: | $(CLAUDE_SKILL_DIR)
	ln -sfn $(DOTFILES)/agents/skills/$* $@

$(AGENTS_SKILL_DIR):
	mkdir -p $@

$(AGENTS_SKILL_DIR)/%: | $(AGENTS_SKILL_DIR)
	ln -sfn $(DOTFILES)/agents/skills/$* $@

$(CODEX_SKILL_DIR): | $(HOME)/.codex
	mkdir -p $@

$(CODEX_SKILL_DIR)/%: | $(CODEX_SKILL_DIR)
	ln -sfn $(DOTFILES)/agents/skills/$* $@
