---
name: review-change-request
description: Performs an initial change-request review with a checklist, a traffic-light merge risk, and a review body posted directly or through a forge specialist.
---

# Review change request

Perform an initial review. Confirm that the core logic is not broken, the change
is coherent, and the tests are adequate. This does not replace human review for
domain judgment or approval.

This skill is part of an optional forge bundle. The bundle installs alone
or with a provider bundle. Without a provider reference, use the local
git path below; judgment and the review body need no provider.

## Role split

This skill owns code-review judgment. Provider API work belongs to
`forge-specialist`.

| Context                            | Judgment        | Provider fetch and post                                               |
| ---------------------------------- | --------------- | --------------------------------------------------------------------- |
| Coordinator, parent, or main agent | Yes             | Only when `forge-specialist` is unavailable. Otherwise delegate.      |
| `forge-specialist`                 | No              | Yes. Return data, post the supplied body, and resolve the listed IDs. |
| User manually                      | Yes             | Yes                                                                   |
| Any other sub-agent                | Yes, when asked | No                                                                    |

When `forge-specialist` is asked to review a change request without a finished
review body, it fetches and returns data only. It does not write a traffic light
or a checklist review.

## Read-only with respect to repository state

The reviewer must never stage, commit, push, or merge code locally.

Allowed local git: fetch, checkout to switch branches, status, diff, and log.

Do not run database migrations. Review a migration file by reading it.

When `forge-specialist` is available, do not call the provider CLI, the
provider MCP, or `verify-forge-auth`. Those steps run inside the specialist.
When you run this skill manually without a specialist, perform the provider
steps yourself after authorization.

## When to use

- The user asks to review a change request or to check merge readiness.
- The user gives a change-request number or a source branch.

## Prerequisites

- Work from the repository root.
- Read `.agents/references/forge-conventions.reference.md` for the shared rules.
- Read the provider reference path from the project profile, and read that
  reference for the commands and terminology. When no provider reference
  is recorded, skip provider fetch and post and use the local git path.
- Read the project path and default branch from the project profile or the user.
  Use the change-request target branch as the diff base; use the default branch
  when the target is unknown.
- When you perform provider I/O yourself, run
  `.agents/skills/verify-forge-auth/SKILL.md` first.
- Extract the number from the user request. When the user gives only a source
  branch, delegate a branch lookup to `forge-specialist` when it is available,
  or look up the branch yourself.
- When a checkout is needed and the working tree is dirty, warn the user and ask
  before switching.

## Workflow

1. Parse the change-request number and the branch when given.
1. Fetch context through `forge-specialist` when it is available. Otherwise
   perform the provider fetch yourself, or use the local git path when provider
   I/O is unavailable.
1. Judge the diff with the review process below. Write the review yourself.
1. Show the review to the user.
1. When the fetch succeeded and `forge-specialist` is available, delegate the
   post step to it. Otherwise post the review yourself only when provider I/O is
   available. Skip posting on the local path when provider I/O is unavailable.

### Fetch through the specialist

Ask `forge-specialist` to authorize and return data only: title, description,
branches, SHAs, full diff, existing review threads, unresolved threads, and the
latest check or pipeline status. Do not ask for a review.

When the fetch fails, stop using provider I/O for this review. Use the local
path and ask the user for the branch name when you do not have it.

### Local git path

Use this path when no provider I/O is available. It is read-only with respect to
the remote.

1. Get the branch from the user, the provider UI, or a remote fetch.
1. Fetch the branch and check it out when appropriate. Warn when the working
   tree is dirty.
1. Diff against the target branch.

Tell the user which branch to check out afterward. Do not run a destructive git
command without permission.

## Review process

### 1. Gather context

Read the title, description, and diff from the fetch step, the local diff, the
provider UI, or a user paste. Ground every claim in a file you can see.

When a dependency or schema change is present, read the manifest and lockfile
diff. Run the project's documented installer only when you must execute the
code, and warn the user that it may change the working tree. Do not run
migrations.

### 2. Core logic and coherence

- Confirm that each changed area is consistent with the existing patterns.
- Look for an obvious regression, such as removed error handling or an inverted
  condition.
- Confirm that the change matches the change-request summary. Flag unrelated
  edits and unclear scope.
- Check the project rules. Flag forbidden debug output, destructive database
  commands, service restarts, and non-conventional commit messages.
- Check the repository conventions. Follow `AGENTS.md` and the project patterns.

### 3. Inline comments

Prepare line-specific feedback. When `forge-specialist` is available, do not
post the comments yourself.

Collect a list for the poster: a repository-relative file path, a 1-based line
number, and the comment body.

Include a comment when you find broken code, incorrect logic, a pattern
violation, a security concern on a changed line, or a missing test at the line
that needs coverage.

Do not include architecture, scope, or overall assessment. Those belong in the
main note. Do not comment on a file that the change request did not change. Do
not add more than about three to five inline comments on one file. Consolidate
the rest into the main note.

Reference the inline comments in the main note.

### 4. Prior threads

For each unresolved thread from the fetch step, decide from the current head,
not from the original comment SHA.

| Decision   | When                                                                                                |
| ---------- | --------------------------------------------------------------------------------------------------- |
| Resolve    | You can still identify the same defect and confirm that it is fixed.                                |
| Leave open | The defect remains, is partly fixed, needs author confirmation, or you did not re-check the thread. |

A missing line is not a fix. Code can move, rename, or inline and still be
wrong. List those threads under author confirmation.

Collect the thread IDs to resolve. When the fetch returned only a note ID, pass
that ID as the thread locator. Include prior agent reviews and other reviewer
comments when you judged them addressed. Do not resolve a system note, an
already resolved thread, or an author-confirmation item.

When a specialist is available, do not resolve a thread yourself. Pass the ID
list to `forge-specialist`. Mention what you resolved, or that none qualified,
in the main note.

### 5. Tests

- For a code change, confirm that existing tests cover the change or that new
  tests were added.
- When the author says that no unit test change is required, check that the
  reason is sound.
- Check that new tests follow the project test patterns and target the changed
  behavior.
- Do not require tests for a documentation-only or configuration-only change
  that adds no logic.

### 6. Change-request checklist

Walk through the template and mark each item from the code and content that you
can see, not from the author's checkboxes.

Report each item as pass, fail, not applicable, or unclear.

- Summary: the change request states what changed and why.
- Unit tests: existing tests cover the change, new tests were added, or the
  reason for no test change is sound.
- External testing: recorded when the repository requires it.
- Database: a migration is called out when present.
- Environment variables: a new variable is documented.
- Security: no secret, key, or credential is present, and security impact is
  considered.
- Pre-merge: the code follows the project conventions, and the change is
  limited to the request.
- CI: note the lint, test, and build status when you can verify it. Otherwise
  ask the author to confirm.

### 7. Traffic light

Always include a traffic-light assessment, even when the checklist passes.

| Light | Meaning                                                                      | When to use                                                                                  |
| ----- | ---------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| RED   | The current flow changed significantly. Merge only when that was the intent. | A core path, critical logic, or shared code changed in a way that alters existing behavior.  |
| AMBER | Moderate risk. Review carefully.                                             | A critical path or shared code changed narrowly, or the tests are light for the scope.       |
| GREEN | Low risk. The change is localized or well covered.                           | New code or a small edit with good test coverage and no material change to an existing flow. |

State the light and one short reason.

### 8. Output format

Produce a review report with
`.agents/skills/review-change-request/review-template.md`. The traffic light
section is required.

The traffic light reflects risk to existing flows, not only checklist pass or
fail.

### 9. Post the review

When the fetch succeeded and `forge-specialist` is available, delegate the post
step to it and do not post the review yourself. Otherwise post the review
yourself only when provider I/O is available.

Give the specialist:

1. The change-request number.
1. The complete review markdown.
1. The inline comment list.
1. The thread IDs to resolve.
1. The instruction to replace an earlier agent review note first: delete only
   a note from the authenticated account that starts with the
   `# Change Request Review` heading and contains the
   `<!-- review-change-request:agent-review -->` marker. Then resolve only the
   listed threads, post the inline comments, and post the main note.

Skip the post step on the local path when provider I/O is unavailable. Still
give the user the full review.

The I/O rules and note cleanup details live in
`.agents/references/forge-conventions.reference.md` and the provider reference.

## Scope

- In scope: correctness, coherence, tests, and alignment with the change-request
  template and the project rules.
- Out of scope: domain approval and product decisions.
