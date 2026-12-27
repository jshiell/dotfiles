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

1. Read the issue with `gh issue view $ARGUMENTS --json title,state,body,comments,labels`. (Plain `--comments` drops the body when output is not a terminal.) If it cannot be read, stop and say so. Where a later comment changes the scope, the later one wins; note the change in the plan.
2. <!--only:claude-->Invoke the `plan-text` skill with the issue's title, body and comments as its text, and follow every step.<!--/only--><!--only:opencode-->Follow every step the `plan-text` command describes, with the issue's title, body and comments as its text.<!--/only--><!--only:codex-->Follow every step the `plan-text` command describes, with the issue's title, body and comments as its text.<!--/only--> Name issue #$ARGUMENTS in the plan's `## Problem` section. After its step 1, assess feasibility: if the issue is already fixed, or cannot be done as described, stop and report that with evidence instead of drafting.
