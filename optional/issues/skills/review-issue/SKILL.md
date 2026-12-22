---
name: review-issue
description: Reviews a PRD or EDD for gaps, ambiguities, and inconsistencies through the core interview workflow; the reviewer performs issue I/O directly or through a specialist.
---

# Review issue

Review a PRD or EDD that lives in an issue tracker. This is planning work. It
does not implement code, run migrations, or start services.

This skill is part of an optional issue bundle. Install the bundle only when
the repository uses an issue tracker.

## Role split

This skill owns specification-review judgment. Issue API work belongs to
`issue-specialist`.

| Context                            | Judgment        | Issue fetch and apply                                            |
| ---------------------------------- | --------------- | ---------------------------------------------------------------- |
| Coordinator, parent, or main agent | Yes             | Only when `issue-specialist` is unavailable. Otherwise delegate. |
| `issue-specialist`                 | No              | Yes. Return data or apply the supplied edit.                     |
| User manually                      | Yes             | Yes                                                              |
| Any other sub-agent                | Yes, when asked | No                                                               |

When `issue-specialist` is asked to review an issue without finished review
decisions, it fetches and returns data only. It does not run an interview or
write a gap backlog.

## What this skill does not do

- Do not review an issue that has no PRD or EDD. Tell the user to run
  `.agents/skills/enrich-issue/SKILL.md` first.
- Do not dump a full audit unless the user asks for one. Resolve one item at a
  time.
- Do not enrich or expand a thin issue. That is `enrich-issue`.
- When `issue-specialist` is available, do not call the provider directly and
  do not run `verify-issue-auth`. Those steps run inside the specialist. When
  you run this skill manually without a specialist, perform the provider steps
  yourself.

## Prerequisites

- A user-supplied issue key, a key inferred from the branch, or a pasted PRD or
  EDD body.
- Delegate every provider call to `issue-specialist` when it is available.
- When no specialist is available, run
  `.agents/skills/verify-issue-auth/SKILL.md` before any direct provider call.

## Workflow

1. Resolve the issue key.
   - When the user supplied a key, use it.
   - When the user pasted a full document, use that text and skip to step 3.
   - Otherwise infer a key only when the branch name clearly contains one.
     Otherwise ask the user and wait.
1. Fetch the issue. Delegate to `issue-specialist` when it is available. Ask
   for data only: summary, description, labels, issue type, status, and parent
   when relevant.
1. Confirm the subject with the user.
   - When the issue was fetched, show the key, summary, type, status, and any
     PRD or EDD label.
   - When the user pasted the body, confirm the pasted document.
     Ask whether this is the right subject. Stop when it is not.
1. Detect the document type.
   - A `PRD` label means PRD.
   - An `EDD` label means EDD.
   - Without a label, use the body when it clearly follows a core template.
   - When neither applies, stop and ask the user to enrich the issue first.
   - When both labels are present or the body is ambiguous, ask the user.
1. Load the core skill. For a PRD, read `.agents/skills/create-prd/SKILL.md`,
   `.agents/skills/create-prd/prd-template.md`,
   `.agents/references/asd-ste100.reference.md`, and
   `.agents/references/ears.reference.md`. For an EDD, read the EDD skill,
   template, and the same two references.
1. Ground the review in the repository when the issue concerns this repository.
   Verify the paths and versions that the issue cites.
1. Review through `.agents/skills/conduct-interview/SKILL.md` in specification
   review mode.
   - Build an internal backlog from the template, the EARS standard, the STE
     standard, and the repository facts.
   - Do not print the backlog.
   - Present one item per turn and wait for the answer.
1. Close out.
   - Summarize the resolved decisions.
   - Offer to apply the agreed changes to the issue tracker.
   - Delegate the apply step to `issue-specialist` when it is available.
     Otherwise apply the changes yourself. Supply the exact description,
     summary, comment, and label changes. Merge the labels. Never drop an
     unrelated label.

## Quality bar

- The core skill owns the template semantics.
- `conduct-interview` owns the interview mechanics.
- This skill owns the document-type gate and the repository grounding.
- `issue-specialist` owns the fetch and the apply when it is used.
- Use verified paths and versions only.

## Related

- `.agents/skills/enrich-issue/SKILL.md`
- `.agents/skills/conduct-interview/SKILL.md`
- `.agents/skills/create-prd/SKILL.md`
- `.agents/skills/create-edd/SKILL.md`
- `.agents/skills/triage-issue/SKILL.md`
- `.agents/skills/review-ears/SKILL.md`
- `.agents/skills/review-ste100/SKILL.md`
- `.agents/references/issue-conventions.reference.md`
