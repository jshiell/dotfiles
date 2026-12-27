<!-- frontmatter:claude
---
description: Show what is outstanding in this repo and recommend the one thing to do next
argument-hint: "[area to focus on]"
---
-->
<!-- frontmatter:opencode
---
description: Show what is outstanding in this repo and recommend the one thing to do next
---
-->
<!-- frontmatter:codex
---
description: Show what is outstanding in this repo and recommend the one thing to do next
argument-hint: "[area to focus on]"
---
-->

Work out what is outstanding in this repo and recommend what to do next. Read-only: change nothing.

**Focus:** $ARGUMENTS (the whole repo if none was given)

1. **Gather** from every source that exists, and name any that is missing:
   - work in progress: `git status --short`, `git worktree list`, `git branch --no-merged main`
   - plans in `docs/plans/` that are not finished: check each candidate's cycles against `git log` on main
     and on the unmerged branches, since a plan file does not record its own status
   - unchecked items in `docs/todo.md`
   - checks in `docs/manual-checks.md` not yet marked verified
2. **Report** one short list per source, with a line per item: what it is and its state (for a plan:
   unapproved, approved, part-implemented with the cycles left, or awaiting merge). Say "unknown" where
   the evidence does not settle the state. Omit empty lists.
3. **Recommend one next step**, with a one-line reason and the exact command to run. Prefer finishing work
   in progress over starting something new, unless a todo item is marked more urgent. If only the user can
   do it, such as a manual check, say so.
