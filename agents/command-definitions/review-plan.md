<!-- frontmatter:claude
---
description: Review a plan critically with the plan-reviewer agent before implementation begins
argument-hint: "[plan path, or nothing to review the current plan]"
---
-->
<!-- frontmatter:opencode
---
description: Review a plan critically with the plan-reviewer agent before implementation begins
---
-->
<!-- frontmatter:codex
---
description: Review a plan critically with the plan-reviewer agent before implementation begins
argument-hint: "[plan path, or nothing to review the current plan]"
---
-->

Review a plan before any implementation starts.

**Target:** $ARGUMENTS

If no target was given, review the plan for the work in this conversation — the plan you or the user
most recently drafted here, or the most relevant file in the repo's `docs/plans/`. If several plans could be
meant, name the candidates and ask which rather than guessing.

<!--only:claude-->Delegate to the `plan-reviewer` agent via the Agent tool (`subagent_type: "plan-reviewer"`),
without a `model` override: it defaults to Opus.<!--/only--><!--only:opencode-->Delegate to the `plan-reviewer` agent via the task tool (`subagent_type: "plan-reviewer"`).<!--/only--><!--only:codex-->Delegate to the `plan-reviewer` agent via natural-language delegation ("spawn a subagent to review the
plan, using the `plan-reviewer` agent definition").<!--/only--> It can read and search the repo but cannot run
commands, so give it:

- the plan itself, or an absolute path it can read
- the absolute paths of the files the plan touches, as starting points for checking its claims
- the repo and the constraints that matter (toolchain, platform version, known-broken tests)
- any platform API claims already verified, with their evidence, so it rechecks only new or changed ones
- what has already been decided and is not up for review

Ask it for: critical issues first, then gaps and risks, each with its fix. Tell it to challenge the
plan's factual premises — file paths, line references, API claims, test counts — not just its structure,
and to say which claims it could not verify.

When it reports back, relay the findings and your own judgement on each. Do not silently accept a
finding you think is wrong: say so and why. Then ask whether to fold the accepted findings into the
plan before proceeding.
