---
name: ship-plan
description: Ship an approved plan — implement, audit, fix, and fast-forward main
disable-model-invocation: true
---
Ship plan $ARGUMENTS: take it from approved to merged on main. Stop and ask only at the stops below.

1. **Start clean.** Resolve the plan (plan N is `docs/plans/N.md` or `docs/plans/N-*.md`). Stop if a
   tracked file has changes (`git status --porcelain --untracked-files=no`). From main, create branch
   `plan-<n>-<slug>`; if the plan file is untracked, commit it there first.
2. **Implement.** Follow the `implement-plan` skill to the end, including its audit.
3. **Fix.** For each audit finding that is drift or a defect: write a failing test, fix, commit. Record
   each justified deviation in the plan's `## Deviations` section, naming the commit by its
   subject (signing and rebasing change hashes). Re-run
   `/audit-commits`. Done when the audit reports every item done or agreed-deviated. Two fix rounds,
   then stop.
4. **Rebase** onto main with `git -c commit.gpgsign=false rebase main`; step 6 does the signing.
5. **Verify.** Run the `verify` skill. Add any check only the user can do to `docs/manual-checks.md`
   and commit it. Then run `git status --porcelain` and account for every entry, untracked files
   included: commit it, or list it in the report. Done when the gate is green and every entry is
   accounted for.
6. **Sign.** `git log --show-signature main..HEAD`; sign any unsigned commit, per the signing rule in
   your instructions. Done when every commit on the branch shows a good signature.
7. **Merge.** `git switch main`, `git merge --ff-only <branch>`, `git branch -d <branch>`. If main moved
   and the fast-forward is refused, switch back to the branch and repeat from step 4.
8. **Report:** plan, commit count, test count, audit verdict, deviations recorded, manual checks
   still open, uncommitted files, new main HEAD.

**Stops:** tracked changes at start; a finding that needs a design decision; findings left after two fix
rounds; a red gate you cannot fix test-first; a signing failure; a rebase conflict.
