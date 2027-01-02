# Forge Conventions

Reusable change-request conventions for the optional forge bundle. Load this
file before you create, update, or review a change request.

This file does not name a provider, a host, a repository, or an organization.
The provider reference and the repository project profile supply those values.

## Forge bundle skills

A forge bundle skill is part of an optional forge bundle. The bundle installs
alone or with a provider bundle. Provider steps need provider commands from a
provider reference or from the user in this session.

The `forge-specialist` agent, or the user manually, runs a forge bundle skill.
A coordinator can delegate the work to `forge-specialist`. A plan that names a
forge bundle skill does not authorize the coordinator to run change-request
writes inline.

## Provider profile

Read the repository project profile from `.agents/context/` when it exists. Ask
the user when a value is missing. Do not guess.

| Value                   | Used for                                    |
| ----------------------- | ------------------------------------------- |
| Provider name           | Selects the provider reference              |
| Provider reference path | Command syntax, terminology, and auth steps |
| Host                    | Authentication and browse links             |
| Project path            | API calls and change-request links          |
| Default branch          | Branch checks and fallback diff base        |
| Protected branches      | Push and merge guards                       |
| Change-request template | Body structure                              |
| Dependency installer    | Local dependency refresh after checkout     |

Record these values once in a durable context note. Do not repeat them in every
skill.

## Authorization

Run `.agents/skills/verify-forge-auth/SKILL.md` before any provider API call.
Stop when every authorization path fails. Do not retry the same call in a loop.

## CLI and MCP

Use the provider CLI for change-request work when it is available. Use the
provider MCP when the workflow is MCP-oriented or the CLI is unavailable.

Do not invent MCP tool names. Inspect the enabled tool list first.

## Change-request body

Use the template path from the project profile when it names one; otherwise use
`.agents/skills/create-change-request/change-request-template.md`.

- State the issue key when one exists. Write `N/A` when none exists.
- Summarize behavior, documentation, or workflow changes.
- List the validation commands that actually ran.
- Say plainly when no automated tests ran.
- Include the provider's closing keyword only when the change request fully
  resolves the issue.

## Branch and push safety

- Never commit or push on a protected branch.
- Push a source branch only when the user asked to create the change request or
  explicitly asked to push.
- Never force-push.
- Do not run database migrations or start services during a review.

## Duplicate change requests

List open change requests for the source branch before you create one. Return
the existing URL instead of creating a duplicate.

## Review I/O

The reviewer judges the diff. When a forge specialist is available, the
specialist fetches data and posts the review. Otherwise the reviewer performs
the provider steps.

Fetch:

- Change-request metadata and description.
- Source and target branches, and the commit SHAs.
- The full diff.
- Existing review threads and unresolved threads.
- The latest check or pipeline status.

Post:

- Replace an earlier agent review note before posting a new one. A note is
  replaceable only when all of these are true:
  - The author is the account that is authenticated for this run.
  - The body starts with the `# Change Request Review` heading.
  - The body contains the `<!-- review-change-request:agent-review -->`
    marker.
    Match the heading at the start of the body. Do not match a heading that
    another note quotes.
- List the matching notes with their ID, author, and first line before you
  delete anything. Delete only a note from that list.
- Stop and ask the user when more than one note matches, or when the
  authenticated account is unknown. Delete nothing in that case.
- Never delete a note from another user, a bot, or a system event.
  Irrelevance alone is not a reason to delete. A stale note from another
  author is superseded by the new review, not removed.
- Resolve only the thread IDs that the reviewer listed.
- Post inline comments that the reviewer wrote. Do not rewrite them.
- Post the reviewer's complete markdown as one note.

Filter system notes and already-resolved threads out of the fetch payload.

## Review note shape

Use one stable heading prefix and the agent-review marker so a later run can
find and replace its own note. Keep the traffic light, checklist, and
recommendation sections.
