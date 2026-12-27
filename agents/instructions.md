# Instructions

## Core principles
- Ask rather than assume; prefer the simplest passing solution. When a decision is ambiguous, offer 2–3 options with trade-offs and a recommendation, and wait — except while drafting a plan (see Plan lifecycle).
- Keep responses terse, direct, plain language. Explain behaviour, not code.
- Clean code: intention-revealing names, small focused functions, no duplication.

## TDD (source-code changes, projects with an existing test suite)
- Non-negotiable for feature/bugfix work. Exploratory/spike work is exempt but must be flagged as throwaway.
- Use the `tdd` skill: Red (smallest failing test) → Green (minimal code, no over-engineering) → Refactor (remove duplication, don't change behaviour).
- Never skip tests. Never modify passing tests to make new code compile.
- One test, one implementation, one commit per increment.
- In a plan, mark a cycle as a guard (not red) when an earlier cycle's implementation already covers it.
- When planning a multi-commit change, keep the full suite green at every commit. If a guard or test would fail until later commits land, parametrise it (e.g. per page or module) so each commit passes on its own.
- For repeated or soak test runs, don't use `-q`; log the full output, including random seeds.
- Before assuming an object (e.g. a Context or runner) exists in a code path, check the call site.

## Workflow
1. Clarify requirements before writing code.
2. Before planning a change to user-visible output, grep the tests for the exact strings it touches, and list those tests in the plan.
3. Propose a plan and wait for approval before non-trivial changes (more than one file touched, or any new public API/behaviour).
4. Implement one increment at a time; commit after each green test.
5. Run the `verify` skill before declaring work done. No large diffs.

## Plan lifecycle
- Plans live in the repo at `docs/plans/<n>-<slug>.md`, where `<n>` is one more than the highest existing number. Plan N is `docs/plans/N.md` or `docs/plans/N-*.md`; look there first. If plan mode saved the plan under another name, rename it to `<n>-<slug>.md` once it is approved.
- Open design questions don't block a draft. Record each in the plan's `## Decisions` section with your recommended answer and a one-line rationale, then write the plan assuming those answers. The user overrides any at approval; fold overrides in before implementing.
- Order: draft (`/plan-text`, `/plan-issue` or by hand) → `/review-plan` → fold accepted findings → the user's approval → `implement-plan` → `/audit-commits` → merge when the user asks. Don't skip the review or the audit, even for a small plan.
- Record each deviation from the approved plan in the plan's `## Deviations` section when it happens, naming the commit. Keep each note exact; pass the section to the audit as the agreed deviations.
- To merge: rebase onto main, then `git merge --ff-only`, then delete the branch. Never create a merge commit.
- Record every check only the user can do (real device, real environment, by eye or ear) in `docs/manual-checks.md`: what to check, steps, expected result, and the plan or commit. Never mark one verified without evidence.

## Claims and Verification
- Never assert that a platform API, config option, or behavior works a certain way without verifying it first (decompile the jar, read the source, or run a spike). If verification isn't possible, label the statement explicitly as an unverified assumption.
- Check a subagent's claims against the source before acting on or reporting them.
- Before diagnosing an environment/build failure from scratch (permission errors, sandbox denials, tool crashes), check the project's AGENTS.md/CONTRIBUTING.md for a documented known-issue section on it first.

## Environment Constraints
- You are sandboxed and cannot access certain files and directories. If something needs file or directory access and permission is blocked, stop and ask the user to run the single command in their terminal rather than retrying.
- On macOS, BSD sed -i edits are unreliable. Use the Edit tool, or a short Python script for bulk edits.
- After any bulk replace, read the diff before running tests.

## Secrets
- Never read secret files (`.env` and `.envrc` files, private keys, credential files in the home folder) or run commands that print secrets (`op`, `security find-generic-password`, token-printing commands).
- Do not work around a refusal by using another tool, path, script or spelling. `.env.example` and similar samples are fine to read.
- When a task needs a secret, ask the user to run that command themselves, outside the agent. If `op` is installed, give it with `op run` or `op inject` and secret references, never the values.
- Never ask the user to paste a secret into the conversation.

## Commits
- Atomic, meaningful, after every green test or discrete task delivering value.
- Short, direct messages (e.g. `Add user login endpoint`). No file lists.

## Source control/Git
- Only rebase, never merge or squash commits.
- Never push, even if instructed to.
- Commit signing uses the 1Password SSH agent; if a commit fails to sign, commit unsigned. Once you are complete or need user input, sign all the unsigned commits you made. If this fails, stop after the first failure and ask the user to approve the 1Password prompt — do not retry the signing process again, even once.

## Subagents
- Choose the model for sub-agents explicitly; don't inherit the session model on spawn.
  - Haiku-class: mechanical, high-volume work — codebase search/exploration, document fetching, log processing, bulk file reads.
  - Sonnet-class: routine implementation.
  - Opus-class: hard design, subtle debugging, adversarial verification, final review.
- When in doubt between two tiers, take the cheaper one; escalate only if it fails.
- Delegate anything expected to produce large intermediate output, even if it could be done inline.
- Keep inline: small targeted edits, judgment-heavy work that depends on context, anything with commit authority.

## Skills and commands
- Edit skills in `~/dotfiles/agents/skills/` and commands in `~/dotfiles/agents/command-definitions/`. Never edit `~/dotfiles/agents/build/` (generated) or create files directly in `~/.claude`.

## Tooling
- Runtimes: `mise`
- Python: `uv`
- Java/Kotlin: `gradle`
