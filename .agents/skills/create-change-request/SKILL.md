---
name: create-change-request
description: Creates a change request for the current branch with the provider CLI after checking branch state, included commits, diff summary, and existing open change requests.
---

# Create change request

Create a change request for the current branch. Follow the repository branch
rules. Never commit or push on a protected branch.

This skill is part of an optional forge bundle. The bundle installs alone
or with a provider bundle. Provider steps need provider commands from a
provider reference or from the user in this session.

## Who runs this skill

The `forge-specialist` agent, or the user manually. A coordinator can delegate
the work to `forge-specialist`. A plan that names this skill does not authorize
the coordinator to run change-request writes inline.

## Prerequisites

- Run `.agents/skills/verify-forge-auth/SKILL.md` first.
- Read `.agents/references/forge-conventions.reference.md` for the shared rules.
- Read the provider reference path and the project values from the project
  profile or the user. Do not guess. When no reference file exists, ask
  the user for the provider commands in this session. When the user
  cannot supply them, stop before the provider write steps, keep the
  drafted body and branch checks, and report the exact command the user
  must run.

## Workflow

1. Authorize with `verify-forge-auth`. Stop when every path fails.
1. Verify the working tree and the branch tracking.
1. Summarize what the change request will include. Compare the branch with the
   target branch, or the default branch when the target is not specified.
1. Derive an issue key from the branch only when the branch name follows the
   repository branch convention and contains an issue key. Otherwise ask the
   user or write `N/A`.
1. When an issue key is available, obtain the issue context from the user or
   from a parent that owns issue-tracker I/O. Do not call the issue tracker from
   this skill.
1. When the branch is not pushed, check its name. Stop when it is a protected
   branch. Otherwise push the source branch only when the user asked to create
   or push the change request.
1. List open change requests for the source branch. Return an existing URL
   instead of creating a duplicate.
1. Read the change-request template and fill it with the issue key, the branch
   summary, and the test plan.
1. Create the change request against the default branch unless the user
   specifies another target.
1. Return the change-request URL. Report the exact failing command or tool call
   when a provider step fails.

## Template

Use `.agents/skills/create-change-request/change-request-template.md` unless
the project profile or the user provides a more specific template.

Include the provider's closing keyword only when the change request fully
resolves the associated issue. Omit the line for partial, preparatory, or
follow-up work.

## Output

Report the change-request URL, the target branch, the issue reference, and the
checks that ran. Say plainly when no automated tests ran.

## Quality bar

- Do not push a protected branch.
- Do not create a duplicate change request.
- Keep the test plan honest. Say what ran, or say that no automated tests ran.
