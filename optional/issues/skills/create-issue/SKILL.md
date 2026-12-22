---
name: create-issue
description: Creates an issue through the provider after discovering project fields, and optionally routes the issue to triage or PRD and EDD enrichment.
---

# Create issue

Create an issue, then optionally triage it and enrich it. Follow
`.agents/references/issue-conventions.reference.md` for project values,
labels, and body rules.

This skill is part of an optional issue bundle. Install the bundle only when
the repository uses an issue tracker.

## Who runs this skill

The `issue-specialist` agent, or the user manually. A coordinator can delegate
the work to `issue-specialist`. A plan that names this skill does not authorize
the coordinator to run provider writes inline.

## Prerequisites

- Run `.agents/skills/verify-issue-auth/SKILL.md` first.
- Use the provider path that writes a formatted body. Stop when it cannot.
- Read the project values from `.agents/context/issues.md` or from the user.
  Do not guess.
- Read the provider reference named in the profile for the command syntax.

## Workflow

1. Authorize with `verify-issue-auth`. Stop when it fails.
1. Resolve the project values. Ask the user for a missing value. Do not guess.
1. Resolve the field metadata with the command from the provider reference.
1. Draft a concise summary and an initial scope.
1. Create the issue with the provider.
1. Return the issue key or number and the link.

## Field discovery

Field names and required custom fields differ by provider configuration.

1. List the issue types for the project.
1. Read the fields for the selected issue type.
1. Find the parent field, the components, and any required custom field.
1. Use the discovered field ID in the create payload.

Do not hard-code a field ID. Do not create a trial issue to test a field. Do not
probe component names with trial issues. Read the allowed values instead.

## Create payload

| Parameter         | Notes                                |
| ----------------- | ------------------------------------ |
| Project           | From the project profile or the user |
| Issue type        | From the project profile or the user |
| Summary           | Concise, no document-type prefix     |
| Description       | Initial scope, provider body format  |
| Additional fields | Parent and components when needed    |

## Optional triage

When the user asks to size the issue, read and follow
`.agents/skills/triage-issue/SKILL.md`.

## Optional enrichment

When the user asks for a PRD or an EDD, read and follow
`.agents/skills/enrich-issue/SKILL.md`. That skill owns the document
structure through `.agents/skills/create-prd/SKILL.md` or
`.agents/skills/create-edd/SKILL.md`.

Do not invent an alternate template.

## Output

Report the issue key or number, the link, the fields that were set, and any
value that the user must confirm.

## Quality bar

- Prefer a discovered field ID over a hard-coded value.
- Prefer a verified path and a verified version over a guess.
- Do not run git commands, migrations, or service operations unless the user
  explicitly asks.

## Related

- `.agents/skills/verify-issue-auth/SKILL.md`
- `.agents/skills/triage-issue/SKILL.md`
- `.agents/skills/enrich-issue/SKILL.md`
- `.agents/skills/review-issue/SKILL.md`
- `.agents/references/issue-conventions.reference.md`
