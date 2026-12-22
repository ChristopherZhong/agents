---
name: enrich-issue
description: Enriches an issue by composing the core PRD or EDD workflow, then applying the provider's labels, summary, and issue type.
---

# Enrich issue

Expand an existing issue as a product requirements document or an engineering
design document.

This skill is part of an optional issue bundle. Install the bundle only when
the repository uses an issue tracker.

## Composition

The document structure belongs to the core skills.

- For a PRD, read `.agents/skills/create-prd/SKILL.md` and
  `.agents/skills/create-prd/prd-template.md`.
- For an EDD, read `.agents/skills/create-edd/SKILL.md` and
  `.agents/skills/create-edd/edd-template.md`.
- Read `.agents/references/asd-ste100.reference.md` for prose.
- Read `.agents/references/ears.reference.md` for behavioral requirements.
- Read `.agents/references/issue-conventions.reference.md` for labels, issue
  types, summaries, and body writes.

Do not duplicate a template here. Follow the selected core skill.

When the document type is unclear, ask the user before drafting.

When the user asks to review an existing PRD or EDD for gaps, this skill does
not run the review. Use `.agents/skills/review-issue/SKILL.md` instead. Do not
start an interview here.

## Prerequisites

- Run `.agents/skills/verify-issue-auth/SKILL.md` first.
- Use the provider path that writes a formatted body. Stop when it cannot.
- Read the project values from `.agents/context/issues.md` or from the user.
- Do not enrich through a path that stores markdown as escaped plaintext.

## Workflow

1. Authorize with `verify-issue-auth`. Stop when it fails.
1. Parse the issue key or number.
1. Fetch the issue. Read at least the summary, description, labels, issue type,
   parent, project, and status.
1. Choose the document type. Load the core PRD or EDD skill.
1. Ground the draft in the repository when the issue concerns this repository.
   Read paths and versions. Do not guess.
1. Draft the description in markdown with the selected core skill.
1. Merge the labels. Add `PRD` or `EDD`. Keep unrelated labels.
1. Edit the issue with the provider. Set the description, the improved
   summary, the merged labels, and the issue type from
   `.agents/references/issue-conventions.reference.md`.
1. Fetch the issue again. Reject escaped plaintext. Rewrite the body in the
   provider's rich format when the converter drops a task list or a table
   header.
1. Reply with the link and a short change summary.

## Quality bar

- The core skill owns the template and the document semantics.
- This skill owns provider orchestration and repository grounding.
- Use verified paths and versions only.
- Do not run git commands, migrations, or service operations unless the user
  explicitly asks for implementation work.

## Related

- `.agents/skills/verify-issue-auth/SKILL.md`
- `.agents/skills/create-issue/SKILL.md`
- `.agents/skills/review-issue/SKILL.md`
- `.agents/skills/create-prd/SKILL.md`
- `.agents/skills/create-edd/SKILL.md`
- `.agents/references/issue-conventions.reference.md`
