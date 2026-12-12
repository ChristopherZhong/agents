# Upstream Handoff Prompt

Fill in every placeholder in this template. Print the completed
template in its own copy-paste block after the sync summary. The
user copies the block into a session that works on the `agents`
repository.

## Upstream improvement from a sync

Work only in the `agents` repository. Do not edit the consumer
repository. Follow the `agents` repository rules and validator.
Present the commit preflight and wait for approval before you
commit.

### Context

- Consumer repository: `<consumer repository name>`
- Previous upstream commit: `<previous upstream commit>`
- New upstream commit: `<new upstream commit>`

### Sync outcome counts

- Created: `<count>`
- Updated: `<count>`
- Merged: `<count>`
- Renamed: `<count>`
- Excluded: `<count>`
- Kept: `<count>`
- Awaiting a decision: `<count>`

### Issues detected

Repeat this block for each issue. Write `None.` when the sync
detected no issue.

- Issue: `<issue description>`
- Evidence: `<brief evidence example, such as a path, a count, or
a short quote>`

### Improvement suggestions for the harness

Repeat this block for each suggestion. Write `None.` when the
sync found no improvement.

- Suggestion: `<improvement suggestion>`
- Reason: `<brief reason>`

### Local divergences kept in the consumer repository

List each divergence that stays only in the consumer repository.
Do not list the same divergence as a requested upstream change.
Write `None.` when the sync kept no divergence.

- Path: `<path>`
- Category: `<category>`
- Reason kept: `<brief reason>`

### Requested upstream changes

Repeat this block for each requested change. State the exact
change. State the test that proves the acceptance criteria.

- Change requested: `<exact upstream change>`
- Acceptance criteria:
  - `<acceptance criterion>`
