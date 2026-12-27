---
name: triage-todos
description: Clear small todo items in parallel — plan, approve once, implement in worktrees, merge
disable-model-invocation: true
---
Clear the small, independent open items in `docs/todo.md` (untracked: edit it in the main checkout,
never commit it). Stop and ask only at the approval and the stops below.

1. **Triage.** Read `docs/todo.md`. An item is a candidate when it is small, touches no file another
   candidate touches, and needs no design decision. List the rest with the question each needs.
2. **Plan.** Assign plan numbers in order up front. Per candidate, invoke the `plan-text` skill with the
   item's text and its number, naming the todo item as the plan's source, with these replacements:
   - **Questions** (its step 2): an item that raises one is no longer a candidate. Delete its draft plan
     if one exists, and list the item with the skipped ones.
   - **Review findings** (its step 5, and the closing question in `review-plan`): run the reviews in
     parallel; your verdict on each finding is the answer.
   - **Approval** (its step 6): step 3 below asks once for all plans.

   Done when every plan has a review with no open critical finding.
3. **Approve.** Show one table: item, plan, increments, files touched, reviewer verdict, plus the
   skipped items and their questions. Wait for approval; drop any plan the user rejects.
4. **Implement.** Worktrees live only at `<repo>/.worktrees/<slug>`, where `<repo>` is the main
   checkout's root; use that path rather than the Agent tool's worktree isolation. Add `.worktrees/` to
   `.git/info/exclude` if absent. Per approved plan, from main in `<repo>`:
   `git worktree add .worktrees/<slug> -b todo-<slug>`, then move its untracked plan file to the same
   `docs/plans/` path in the worktree and commit it there with `git -c commit.gpgsign=false commit`; a
   new worktree holds only committed files. Dispatch one `implementation` agent (Sonnet) per worktree,
   at most 3 at a time, giving it the worktree's absolute path as its only working directory. Each
   follows `implement-plan` there with three changes: it runs smoke and the tests it touched in place of
   `verify`, commits with `git -c commit.gpgsign=false commit`, and leaves out the closing audit, which
   step 5 runs. It reports a 3-line summary.
5. **Audit.** Run `/audit-commits` per branch, giving it the plan's absolute path in that worktree and
   the plan's `## Deviations` section as the agreed deviations. Fix findings test-first on that branch;
   two rounds, then drop the branch.
6. **Merge, one branch at a time,** smallest first: rebase onto main, run the full gate (the `verify`
   skill), sign the branch's commits, then `git merge --ff-only`, `git worktree remove
   .worktrees/<slug>` and `git branch -d todo-<slug>`. Tick its item in `docs/todo.md`. A branch that
   goes red or conflicts is dropped, not forced; keep its worktree for the user.
7. **Report:** a table of item, plan, branch, commits, tests added, gate, audit, merged or dropped
   (with why), then the skipped items and their questions.

**Stops:** no candidates; a signing failure; main's gate red before the first merge.
