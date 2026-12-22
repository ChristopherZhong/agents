# Issue Conventions

Reusable issue conventions for the optional issue bundle. Load this file before
you create, enrich, triage, review, or update an issue with the issue skills.

This file does not name a site, a project key, or an organization. The
repository supplies those values.

## Project values

Read the repository project profile from `.agents/context/issues.md` when it
exists. Ask the user when a value is missing. Do not guess.

| Value              | Used for                              |
| ------------------ | ------------------------------------- |
| Provider name      | Selects the provider reference        |
| Provider reference | Command syntax, terminology, and auth |
| Host               | Authentication and browse links       |
| Project            | Issue creation and search             |
| Issue type names   | Task, story, bug, and other types     |
| Parent field ID    | Issue roll-up                         |
| Component IDs      | Component assignment                  |
| PRD and EDD labels | Document type detection               |
| Readiness label    | Implementation gate                   |

Record these values once in a durable context note. Do not repeat them in every
skill.

## Authorization

Run `.agents/skills/verify-issue-auth/SKILL.md` before any issue read or write.
Stop when authorization fails. Do not retry the same call in a loop.

## MCP and CLI

Use the provider MCP when it is available.

- A formatted description or a markdown comment needs a path that supports it.
- A CLI is acceptable for reads, authentication checks, search, labels, issue
  type, and a plain summary.
- A CLI that stores markdown as escaped plaintext is not a fallback for a
  formatted body. Do not accept `\#` or `\*\*` in a stored description.

After a body write, fetch the issue again with a markdown or rich-text response
format. If escaped markdown is present, rewrite the body through a path that
supports formatted text.

The provider reference lists the known converter gaps.

## Field discovery

Discover field IDs from issue-type metadata. Do not guess.

1. List the project issue types.
1. Read the fields for the selected issue type.
1. Find the parent field, components, and any required custom field.
1. Use the field ID in the create or edit payload.

Do not create a test issue to discover a field or a component. Do not probe
component names with trial creates.

## Labels

An edit may replace the whole label array. Always read the current labels,
merge the requested labels, and deduplicate. Never drop an unrelated label.

Useful labels:

- `PRD` - the issue body is a product requirements document.
- `EDD` - the issue body is an engineering design document.
- `ready-to-implement` - the issue passed the readiness check.

## Issue types and summaries

Follow the document type:

| Document | Issue type                       | Label | Summary                    |
| -------- | -------------------------------- | ----- | -------------------------- |
| PRD      | Story, or the project equivalent | `PRD` | Product-facing summary     |
| EDD      | Task, or the project equivalent  | `EDD` | Engineering-facing summary |

Do not add a `[PRD]` or `[EDD]` prefix to the summary. Use a domain tag only
when the repository defines one.

## Readiness

Use the readiness label only when all are true:

- The body is a complete PRD or EDD for its template.
- The internal gap backlog is empty.
- The open-questions section is absent, empty, or states that there are none.

Remove the label when the issue is not ready, lacks a PRD or EDD, or readiness
was not assessed.

## Issue keys in branches

A branch may embed an issue key. Treat the key as optional. Infer it only when
the branch name clearly contains one, such as `feature/<PROJECT>-123`.
Otherwise ask the user. Do not invent a key.

## Related standards

- Write prose in ASD-STE100. Read `.agents/references/asd-ste100.reference.md`.
- Write behavioral requirements in EARS. Read
  `.agents/references/ears.reference.md`.
- Use `.agents/skills/create-prd/SKILL.md` and
  `.agents/skills/create-edd/SKILL.md` for document structure.
