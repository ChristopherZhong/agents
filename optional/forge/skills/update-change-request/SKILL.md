---
name: update-change-request
description: Refreshes an existing change request body with the provider CLI after new commits, aligning the summary, issue reference, and test plan with the branch.
---

# Update change request

Refresh a change request after new commits are pushed. Keep the body aligned
with the branch. Keep the test plan and the issue context accurate.

This skill belongs to the optional forge bundle, which installs on its own
or alongside a provider bundle. For provider steps, take the provider
commands from a provider reference or from the user in this session.

## Who runs this skill

Either the `forge-specialist` agent or the user runs this skill by hand.
A coordinator may hand the work to `forge-specialist`; naming this skill in
a plan does not let the coordinator run change-request writes inline.

## Prerequisites

- Run `.agents/skills/verify-forge-auth/SKILL.md` first.
- Read `.agents/references/forge-conventions.reference.md` for the shared rules.
- Read the provider reference path and the project values from the project
  profile or the user. Do not guess. When no reference file exists, ask
  the user for the provider commands in this session. When the user
  cannot supply them, stop before the provider write steps and report
  the exact command the user must run.

## Workflow

1. Authorize with `verify-forge-auth`. Stop when every path fails.
1. Identify the change-request number from the user, the current branch, or a
   remote view. Ask the user when the number is not clear.
1. Fetch the latest source branch without pushing.
1. Verify the branch state and summarize the remote branch against the
   change-request target branch, or the default branch when the target is
   unknown.
1. View the current change-request body.
1. Derive an issue key from the branch only when the branch name follows the
   repository branch convention and contains an issue key. Otherwise keep the
   existing value, ask the user, or write `N/A`.
1. When an issue key is available, obtain the issue context from the user or
   from a parent that owns issue-tracker I/O. Do not call the issue tracker from
   this skill.
1. Compare the current body with the latest commits, the diff, and the issue
   context when one exists. Update only when the summary, issue, closing line,
   or test plan is stale, incomplete, or misleading.
1. Use the template at
   `.agents/skills/create-change-request/change-request-template.md` unless the
   project profile or the change request provides a more specific template.
1. Update the body.
1. Verify the update with a fresh view.

## Update rules

- Do not commit or push on a protected branch.
- Push a non-protected branch only when the user explicitly asked to push.
- Preserve useful existing details that still apply.
- Add bullets for meaningful new commits. Do not rewrite the whole body for a
  small edit.
- Keep the issue line accurate.
- Include the provider's closing keyword only when the change request fully
  resolves the issue.
- Keep the test plan honest.
- Stop and report the exact failing command or tool call when a provider step
  fails.

## Output

Return the change-request URL and summarize what changed. When no update is
needed, say that the body is already aligned and return the URL.
