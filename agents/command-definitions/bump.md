<!-- frontmatter:claude
---
description: Replicate a previous version-bump commit for a new version, using it as a template
argument-hint: "<version> [template commit]"
---
-->
<!-- frontmatter:opencode
---
description: Replicate a previous version-bump commit for a new version, using it as a template
---
-->
<!-- frontmatter:codex
---
description: Replicate a previous version-bump commit for a new version, using it as a template
argument-hint: "<version> [template commit]"
---
-->

Add support for a new version by replicating a previous bump commit.

**Arguments:** $ARGUMENTS — the first is the target version; the second, if given, is the template commit.

If no template commit was supplied, find the most recent commit that did the same job. Search the whole
history, not just recent commits: `git log --oneline -S'<newest version supported now>'` finds the commit
that introduced it, and `git log --oneline -- <file declaring the version>` and
`git log --oneline -i --grep=bump --grep=upgrade` find others. State which commit you chose and why
before proceeding — the wrong template silently produces a wrong bump.

Then read the template in full — `git show <commit>` — and enumerate every file it touched and what it
did to each. That enumeration is the work list.

<!--only:claude-->Delegate to the `implementation` agent via the Agent tool (`subagent_type: "implementation"`), passing
the target version, the template commit, and your enumeration.<!--/only--><!--only:opencode-->Delegate to the `implementation` agent via the task tool (`subagent_type: "implementation"`), passing
the target version, the template commit, and your enumeration.<!--/only--><!--only:codex-->Delegate to the `implementation` agent via natural-language delegation ("spawn a subagent for
implementation, using the `implementation` agent definition"), passing the target version, the template
commit, and your enumeration.<!--/only-->

## TDD position

A bump replicates a change that is already tested. There is no new behaviour to drive from a new failing
test, so the gate is **the existing suite plus the `verify` skill**, not a fresh red test. Two
consequences:

- If the template commit added or parameterised a test (a supported-versions list, a fixture per
  version), the bump extends that in the same way. That extension *is* the test, and it should fail
  before the change and pass after — check it.
- If the existing suite passes both before and after with nothing exercising the new version, say so.
  That is a coverage gap in the template, worth reporting rather than papering over.

## Stop and escalate rather than improvise

The template is authority only for what it covers. Stop and report back if the new version needs
anything off-template:

- an API that was renamed, removed, or changed signature
- a new incompatibility, deprecation, or behaviour change between the two versions
- a file the template touched that no longer exists, or a new file that clearly needs the same treatment
- a test that fails for a reason the template gives no guidance on

In those cases the work is a change, not a replication, and it goes back through planning. Do not
invent a fix to keep the bump moving.

## Finish

Run the `verify` skill. Report the diff against the template — every place the new bump diverges from
what the template did, with the reason. Then stop: no commit unless commit authority was granted, and
never push.
