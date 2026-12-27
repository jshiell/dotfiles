<!-- frontmatter:claude
---
description: Audit unpushed commits against an approved plan — done, partial, missing, unplanned
argument-hint: "[plan number or path] [commit range]"
---
-->
<!-- frontmatter:opencode
---
description: Audit unpushed commits against an approved plan — done, partial, missing, unplanned
---
-->
<!-- frontmatter:codex
---
description: Audit unpushed commits against an approved plan — done, partial, missing, unplanned
argument-hint: "[plan number or path] [commit range]"
---
-->

Audit the commits on this branch against the plan they were meant to implement.

**Arguments:** $ARGUMENTS

<!--only:claude-->Delegate to the `commit-auditor` agent via the Agent tool (`subagent_type: "commit-auditor"`),
without a `model` override: its definition sets Opus. It is read-only — it reports, it does not repair,
and it must leave the working tree unchanged.<!--/only--><!--only:opencode-->Delegate to the `commit-auditor` agent via the task tool (`subagent_type: "commit-auditor"`). It is
read-only — it reports, it does not repair, and it must leave the working tree unchanged.<!--/only--><!--only:codex-->Delegate to the `commit-auditor` agent via natural-language delegation ("spawn a subagent to audit
commits, using the `commit-auditor` agent definition"). It is read-only — it reports, it does not
repair, and it must leave the working tree unchanged.<!--/only-->

Supply what you know:

- the plan, as an absolute path. Plan N is `docs/plans/N.md` or `docs/plans/N-*.md`. If you do not know
  which plan, say so and let it resolve; do not guess, because auditing against the wrong plan produces
  confident nonsense.
- the commit range, if it is not simply `@{upstream}..HEAD`
- the agreed deviations: the plan's `## Deviations` section, plus any agreed in this conversation but not
  yet recorded there

Require of it:

- classify every plan item: done / partial / missing / deviated, plus unplanned changes, each cited to
  a commit
- do **not** flag deliberately excluded items ("known limitations", "out of scope", conditional steps
  whose condition did not fire) as missing
- distinguish drift from justified deviation
- if the tree matches the plan, say so plainly — a clean report is a valid result

When it reports back, relay the verdict and the findings. For each finding, recommend a test-first fix or
recording it as a justified deviation. Then stop and ask which to act on, unless the skill that called
this command has its own fix step: in that case, return to it. The auditor does
not fix its own findings, and re-running it afterwards is the check that the fix landed.
