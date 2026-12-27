---
name: implement-next-todo
description: Take the next todo item from plan to merged on main, pausing once for plan approval
disable-model-invocation: true
---
Take the next open item in `docs/todo.md` (untracked: edit it in the main checkout, never commit it)
all the way to main. Stop and ask only at the approval and the stops below.

1. **Pick.** Stop if a tracked file has changes (`git status --porcelain --untracked-files=no`). The
   item is the first unchecked `[ ]` line in `docs/todo.md`, or the one named in $ARGUMENTS.
2. **Plan.** Invoke the `plan-text` skill with the item's text and follow every step, naming the todo
   item as the plan's source, with these replacements so that approval is the only pause:
   - **Questions** (its step 2): answer each with your own recommendation and record it in
     `## Decisions` with the options not taken.
   - **Review findings** (its step 5, and the closing question in `review-plan`): your verdict on each
     finding is the answer. Review again while a critical finding is open; three rounds at most.
   - **Approval** (its step 6): show the plan summary, the reviewer verdict and the `## Decisions`
     section, and wait. Fold any overrides into the plan, then go straight to step 3.
3. **Ship.** Follow `~/.claude/skills/ship-plan/SKILL.md` for this plan, every step through its report.
4. **Tick** the item in `docs/todo.md`.

**Stops:** tracked changes at start; no open item; critical findings left after three review rounds;
any ship-plan stop.
