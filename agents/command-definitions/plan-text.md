<!-- frontmatter:claude
---
description: Turn a written description into a reviewed docs/plans plan ready for /ship-plan or /implement-plan
argument-hint: "[description of the change, or a path to a file holding it]"
---
-->
<!-- frontmatter:opencode
---
description: Turn a written description into a reviewed docs/plans plan ready for /ship-plan or /implement-plan
---
-->
<!-- frontmatter:codex
---
description: Turn a written description into a reviewed docs/plans plan ready for /ship-plan or /implement-plan
argument-hint: "[description of the change, or a path to a file holding it]"
---
-->

Turn the given text into an approved implementation plan.

**Target:** $ARGUMENTS

If no target was given, stop and ask the user for the text. If it is a path to a readable file, plan from that file's contents.

1. **Ground the text.** Read the repo's `AGENTS.md`/`CLAUDE.md`, the highest-numbered plan in `docs/plans/` (its layout is the house format), and the code the text touches. Verify every API, config or behaviour claim against source, a decompiled jar or a spike; label any you cannot verify as an unverified assumption. Grep the tests for every user-visible string the change touches. Done when you can name each file the change touches and each test that pins its output.
2. **Settle the questions.** Collect every decision the text leaves open: scope, behaviour on edge cases, naming, where code lives. Answer each with your own recommendation and draft the plan on those answers; the user overrides any of them at approval. Done when every open question has a recommended answer.
3. **Write the plan** to `docs/plans/<n>-<slug>.md`, `<n>` one more than the highest existing number, titled `# Plan <n>: <title>`, with these sections:
   - `## Problem`: what the text asks for and what step 1 found, with `file:line` evidence.
   - `## Decisions`: each question, its recommended answer, a one-line rationale, and, where the choice changes what gets built, the options not taken with their trade-offs.
   - `## Cycles (one commit each, suite green at every commit)`: numbered TDD increments. Each names its failing test (or marks itself a guard when an earlier cycle already covers it), the minimal change, and the files touched. A test that would fail until a later cycle lands is parametrised so every commit passes on its own.
   - `## Tests touched by user-visible text`: the tests found in step 1, or "None".
   - `## Deviations`: empty, for `/implement-plan` to fill.
4. **Check your draft.** Re-open the code behind every claim about it, including those in the cycles. Cite each as `file:line`. Remove any claim you can't support, or label it an unverified assumption. If the plan relies on platform APIs (IntelliJ, Gradle, an SDK), have the `platform-api-researcher` agent check them in its verify-claims mode, and fix or label every claim it marks UNSUPPORTED.
5. **Review it.** <!--only:claude-->Invoke the `review-plan` skill with the plan's absolute path.<!--/only--><!--only:opencode-->Run the review the `review-plan` command describes against the plan's absolute path.<!--/only--><!--only:codex-->Run the review the `review-plan` command describes against the plan's absolute path.<!--/only--> Pass on the platform API claims step 4 verified, with their evidence. Say that the `## Decisions` answers are recommendations the user has not approved yet, so the reviewer should challenge any it thinks wrong. Relay each finding with your verdict: accept, or reject with a reason. This replaces the closing question in `review-plan`: present the findings <!--only:claude-->with AskUserQuestion, up to four per call, each option with its trade-off, your recommendation first and labelled "(Recommended)".<!--/only--><!--only:opencode-->to the user as numbered options, each with its trade-off, your recommendation first and labelled "(Recommended)", and wait for the answers.<!--/only--><!--only:codex-->to the user as numbered options, each with its trade-off, your recommendation first and labelled "(Recommended)", and wait for the answers.<!--/only--> Your verdict is the recommended option. Fold the accepted findings into the plan; record each rejected one in Decisions with its reason, so the audit does not raise it again. A finding that opens a new question goes back through step 2. If the folded changes alter the cycles substantially, review again.
6. **Get approval.** Show the `## Decisions` entries that change what gets built, so the user can override any of them. Fold overrides in, and review again if they alter the cycles substantially. Ask the user to approve the plan as written<!--only:claude-->, through AskUserQuestion, not ExitPlanMode<!--/only-->. Done when the user approves and the file has no open questions, unresolved findings or `TODO`s. Report the path and the command to run next: `/ship-plan <n>` to take it through to main, or `/implement-plan <n>` to stop before the merge.
