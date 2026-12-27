---
name: implement-plan
description: Execute an existing docs/plans/<n>-<slug>.md as TDD increments and audit the commits
argument-hint: "<plan number or path>"
---
Implement plan $ARGUMENTS.

1. Find the plan file: plan N is `docs/plans/N.md` or `docs/plans/N-*.md`. If none matches the argument, STOP and ask.
2. Do NOT enter plan mode and do NOT call ExitPlanMode. The plan is already approved, and that approval covers the test seams it names: treat the `tdd` skill's seam confirmation as given.
3. For each increment, follow the `tdd` skill: write failing test -> implement -> refactor -> run the `verify` skill -> commit (one increment per commit). Done when the gate is green and the increment is committed.
4. When an increment departs from the plan, record it in the plan's `## Deviations` section (add the section if missing) in that increment's commit. Name the commit by its subject, since signing and rebasing change hashes.
5. After `git add`, run `git status` to confirm staging before committing.
6. Rerun any async/listener test 10x to prove determinism. Log the full output, random seeds included, without `-q`.
7. Finish by running `/audit-commits` with the plan's absolute path and its `## Deviations` section as the agreed deviations. Report any drift.
