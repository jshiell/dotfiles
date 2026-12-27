<!-- frontmatter:claude
---
description: Merge a finished branch to main — rebase, verify, sign, fast-forward, delete the branch
argument-hint: "[branch]"
disable-model-invocation: true
---
-->
<!-- frontmatter:opencode
---
description: Merge a finished branch to main — rebase, verify, sign, fast-forward, delete the branch
---
-->
<!-- frontmatter:codex
---
description: Merge a finished branch to main — rebase, verify, sign, fast-forward, delete the branch
argument-hint: "[branch]"
---
-->

Merge a finished branch into main.

**Branch:** $ARGUMENTS (the current branch if none was given)

1. **Check it is ready.** Switch to the branch if it is not checked out. Stop if it is main, if a tracked
   file has changes (`git status --porcelain --untracked-files=no`), or if it has no commits ahead of main.
   If it implements a plan and you have no evidence that `/audit-commits` ran on its latest commits, say so
   and ask whether to audit first.
2. **Merge.** Read `~/.claude/skills/ship-plan/SKILL.md` and follow it from its **Rebase** step through its
   **Report** step, for this branch. Its stops for those steps apply here too. Leave out report lines that
   need a plan or an audit when there was none.

Never push.
