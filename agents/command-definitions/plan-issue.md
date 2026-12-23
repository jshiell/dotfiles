<!-- frontmatter:claude
---
description: Examine a GitHub issue, assess feasibility, and prepare a reviewed implementation plan
argument-hint: "[github issue number]"
---
-->
<!-- frontmatter:opencode
---
description: Examine a GitHub issue, assess feasibility, and prepare a reviewed implementation plan
---
-->
<!-- frontmatter:codex
---
description: Examine a GitHub issue, assess feasibility, and prepare a reviewed implementation plan
argument-hint: "[github issue number]"
---
-->

Prepare an implementation plan for a given GitHub issue.

**Target:** $ARGUMENTS

If no target was given, stop and ask the user to provide a GitHub issue number.

1. Read the issue with `gh issue view $ARGUMENTS`.
2. Trace the relevant code; verify every API claim against real source or a decompiled jar. Run a spike if needed.
3. Write the plan to `docs/plans/<n>-<slug>.md`, where `<n>` is one more than the highest existing number there, as numbered TDD increments, each ending with a green build. Name issue #$ARGUMENTS in it.
4. **Check your draft.** Re-open the code behind every claim about it, including those in the increments. Cite each as `file:line`. Remove any claim you can't support, or label it an unverified assumption.
<!--only:claude-->5. Launch the plan-reviewer subagent adversarially against that file. Fix every defect it finds.
6. ONLY THEN call ExitPlanMode with the revised plan.<!--/only--><!--only:opencode-->5. Delegate to the `plan-reviewer` agent via the task tool (`subagent_type: "plan-reviewer"`)
   adversarially against the plan. Fix every defect it finds.
6. ONLY THEN present the revised plan to the user and wait for approval before implementation begins.<!--/only--><!--only:codex-->5. Delegate to the `plan-reviewer` agent via natural-language delegation ("spawn a subagent to review
   the plan, using the `plan-reviewer` agent definition") adversarially against the plan. Fix every
   defect it finds.
6. ONLY THEN present the revised plan to the user and wait for approval before implementation begins.<!--/only-->
