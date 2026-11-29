---
name: implement-next-todo
description: Take the next todo item from plan to merged on main, pausing once for plan approval
disable-model-invocation: true
---
Take the next open item in `docs/todo.md` (untracked: edit it in the main checkout, never commit it)
all the way to main. Stop and ask only at the approval and the stops below.

1. **Pick.** Stop if a tracked file has changes (`git status --porcelain --untracked-files=no`). The
   item is the first unchecked `[ ]` line in `docs/todo.md`, or the one named in $ARGUMENTS.
2. **Plan.** Trace the code the item touches, then write `docs/plans/<n>-<slug>.md` (`<n>` one more
   than the highest existing number) as numbered TDD increments, with a `## Decisions` section, an empty
   `## Deviations` section, and the todo item named as its source. Two checks before review: every
   increment leaves the suite green, and every object the plan uses (a context, a runner, a fixture)
   exists at the call site.
3. **Review.** Run `/review-plan` on it and fold every accepted critical and major finding. Repeat until
   no critical finding is open; three rounds, then stop.
4. **Approve.** Show the plan summary, the reviewer verdict, and each open design question with your
   recommended answer and a one-line rationale. Wait for approval; fold any answers into the plan.
5. **Ship.** Follow `~/.claude/skills/ship-plan/SKILL.md` for this plan, every step through its report.
6. **Tick** the item in `docs/todo.md`.

**Stops:** tracked changes at start; no open item; critical findings left after three review rounds;
any ship-plan stop.
