---
name: yolo
description: Take a written description from plan to merged on main without asking anything, recording every decision in the plan
argument-hint: "[description of the change, or a path to a file holding it]"
disable-model-invocation: true
---
Plan and ship the text below, **unattended**: you answer the questions the user would normally be asked.
Invoking this skill is the user's approval of the plan and of the merge to main. It replaces any
instruction to wait for an answer or approval, except the stops below.

**Text:** $ARGUMENTS

1. **Start clean.** Stop if no text was given, or if a tracked file has changes
   (`git status --porcelain --untracked-files=no`); `ship-plan` would refuse them after the planning is
   done.
2. **Plan.** Invoke the `plan-text` skill with the text and follow every step, with these replacements:
   - **Questions** (its step 2): still list the options and trade-offs, then answer each one yourself
     under the decision rule below.
   - **Review findings** (its step 5, and the closing question in `review-plan`): your verdict on each
     finding is the answer. Three review rounds at most.
   - **Approval** (its step 6): already given. Confirm the plan has no open questions, unresolved
     findings or `TODO`s, then go straight to step 3.

   Done when the plan file exists and its `## Decisions` section has an entry for every question and every
   rejected finding.
3. **Ship.** Read `~/.claude/skills/ship-plan/SKILL.md` (it cannot be invoked as a skill) and follow it
   for this plan's number, every step through its report.
4. **Report.** Add to the `ship-plan` report, or to the stop message if you stopped: the plan's path and
   its **own call** decisions, so the user can overturn any of them.

## Decision rule

- **A recommendation exists**, from you, the reviewer or the text: take it.
- **No recommendation exists**: choose the option that best fits the text and the repo's conventions. On
  a tie, take the simplest, then the easiest to reverse.

Record each answer in `## Decisions` as it is made, extending `plan-text`'s entry format:

`- **<question>** <answer>. <one-line rationale>. (<accepted recommendation | own call>; not taken: <other options>)`

**Stops:** no text; tracked changes at start; critical findings left after three review rounds; any
`ship-plan` stop.
