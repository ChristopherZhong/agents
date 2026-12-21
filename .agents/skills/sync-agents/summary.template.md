# Sync Summary Template

Fill in this template for the end-of-sync summary. Print the completed
summary for a non-technical reader. The reader must understand the result
without hunting through technical detail. Replace the instruction sentences
in each section with the filled text.

## Style rules

- Write short sentences in active voice.
- State one idea in each sentence.
- Use common words.
- Define an unavoidable technical word at first use. Avoid the word
  when you can.
- Put counts before lists.
- Put each filename on its own line as a sub-bullet. Do not run
  filenames together in comma-separated lines.
- Put hashes and trees only in the technical appendix.
- State a common path prefix once for each group.
- List plain filenames after the common prefix.
- Never compress filenames with brace expansion.
- Read `.agents/references/asd-ste100.reference.md` for the full
  prose standard.

---

## Short answer

`<one to three plain sentences: the sync finished or awaits a decision
from the user, with headline counts of new, updated, and merged items>`

## What this means for you

`<two to three short sentences in plain words that explain the effect
on the reader>`

## Added, updated, stayed the same, needs your decision

Repeat one group for each outcome and each common path prefix. Put one
filename on each line as a sub-bullet under the prefix line.

For a recorded optional bundle, prefix the group with that bundle. State one
common `.agents/` prefix for each bundle and outcome.

**Added (`<count>`)**

- `<common path prefix>` (`<count>`)
  - `<filename>`
  - `<filename>`

**Updated (`<count>`)**

- `<common path prefix>` (`<count>`)
  - `<filename>`

**Stayed the same (`<count>`)**

- `<common path prefix>` (`<count>`)
  - `<filename>`

**Needs your decision (`<count>`)**

- `<common path prefix>` (`<count>`)
  - `<filename>`

Example shape:

```text
Created (8)
- `.agents/agents/` (8)
  - adr-author.agent.md
  - ai-asset-reviewer.agent.md
  - prose-reviewer.agent.md
  - requirements-reviewer.agent.md
  - skill-reviewer.agent.md
  - spec-author.agent.md
  - work-state-maintainer.agent.md
  - worktree-creator.agent.md
```

## Problems found

Write one problem per bullet. Put the resolution and any open decision
on sub-bullet lines. Write `No problems were found.` when the sync found
no problem.

- `<problem in plain words>`
  - Resolution: `<how the sync resolved the problem>`
  - Decision needed: `<decision still needed, or "No decision needed.">`

## Checks result

`<the result in plain words. Write "All checks passed." when the
validator passes. State a failure in plain words when the validator
fails.>`

## Where the change went

`<one to three short sentences: the PR link, or the local merge result.
State that the remote default branch is unchanged after a local merge.
State that the branch is unmerged when the user declined.>`

- Pull request: `<link, or "none">`
- Local merge: `<"merged into <branch>", "declined", or "not applicable">`
- Remote default branch: `<"unchanged", or "not applicable">`

## Technical appendix

Place the following items after the plain summary. Put one path on each
line under its category.

- Created (`<count>`)
  - `<path>`
- Updated (`<count>`)
  - `<path>`
- Merged (`<count>`)
  - `<path>`
- Renamed (`<count>`)
  - `<path>`
- Excluded (`<count>`)
  - `<path>`
- Kept (`<count>`)
  - `<path>`
- Awaiting a decision (`<count>`)
  - `<path>`
- Previous commit: `<full previous commit identifier>`
- New commit: `<full new commit identifier>`
- Previous payload tree: `<full previous payload tree identifier>`
- New payload tree: `<full new payload tree identifier>`
- `<a statement that both identifiers are unchanged when the payload
tree did not change>`
- Previous optional tree: `<full previous optional tree identifier, or "none recorded">`
- New optional tree: `<full new optional tree identifier, or "unchanged">`
- Recorded optional bundles: `<sorted bundle names, or "none recorded">`
- `<for each recorded bundle, one line: bundle name and outcome>`
- `<a statement that optional state is unchanged when neither the resolved
base nor the new optional tree changed>`
- Previous linting tree: `<full previous linting tree identifier, or "none recorded">`
- New linting tree: `<full new linting tree identifier, or "unchanged">`
- Recorded linting components: `<linting.ci and linting.pm values, or "none recorded">`
- `<for each unsupported tooling component, one line: component, detected
value, and the decision (proceeded without it, issue filed with its
number or URL, or handoff printed)>`
- `<a statement that linting state is unchanged when neither the resolved
linting base nor the new linting tree changed>`
- Next command for the user, when `package.json` or `bun.lock` changed:
  `bun install`
- `<for each merged file, a statement that the Step 8 completeness
check was performed>`
- Onboarding flow document:
  `.agents/references/onboarding-flow.reference.md`
- Pull request: `<link, or "none">`
- Validator output (Step 12), verbatim:
  - `<verbatim validator output in a code block>`
- Step 13 commit preflight:
  - Proposed Conventional Commit message: `<message>`
  - Staged paths:
    - `<path>`
  - Bundle plan (dry run): `<the plan from the bundle helper, or "no bundles">`
