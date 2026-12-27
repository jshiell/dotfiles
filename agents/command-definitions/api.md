<!-- frontmatter:claude
---
description: Establish whether a platform API is the right one to use, and how the platform itself does it
argument-hint: "<the API, the question, or a plan to check>"
---
-->
<!-- frontmatter:opencode
---
description: Establish whether a platform API is the right one to use, and how the platform itself does it
---
-->
<!-- frontmatter:codex
---
description: Establish whether a platform API is the right one to use, and how the platform itself does it
argument-hint: "<the API, the question, or a plan to check>"
---
-->

Answer a platform API question: is this the right API, and how does the platform itself do it?

**Question:** $ARGUMENTS

<!--only:claude-->Delegate to the `platform-api-researcher` agent via the Agent tool
(`subagent_type: "platform-api-researcher"`). It is read-only and cites a source for every claim.<!--/only--><!--only:opencode-->Delegate to the `platform-api-researcher` agent via the task tool
(`subagent_type: "platform-api-researcher"`). It is read-only and cites a source for every claim.<!--/only--><!--only:codex-->Delegate to the `platform-api-researcher` agent via natural-language delegation ("spawn a subagent
for platform API research, using the `platform-api-researcher` agent definition"). It is read-only and
cites a source for every claim.<!--/only-->

If the argument is a plan, ask for its verify-claims mode: every platform API claim in the plan marked
VERIFIED or UNSUPPORTED, with evidence. Relay the count and each UNSUPPORTED claim, and skip the rest of
this command.

Give it: the platform and the version this project targets (or tell it to read that from the build), the
call site or the job to be done, and what has already been established so it does not re-derive it.

Require of it:

- classify the API — supported / public-but-internal / deprecated (with replacement and version) /
  works today by accident
- state the contract: nullability, threading, lifecycle, failure behaviour
- show what the platform's own code does in the same situation
- a URL or `file:line` for every claim; "unverified" rather than an assertion from memory
- name the version the answer holds for, wherever the answer is version-dependent

It delegates bulk doc fetching and decompiled-source reading to haiku sub-agents and keeps the
judgement itself; do not ask it to summarise sources for you, ask it for the verdict plus the evidence.

When it reports back, relay the answer, the contract, and anything it flagged unverified. An unverified
load-bearing claim is a reason to check before building on it, not a footnote.
