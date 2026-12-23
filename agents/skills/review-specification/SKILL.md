---
name: review-specification
description: Use when a specification set of one or more PRDs and EDDs needs an iterative review for gaps, ambiguities, inconsistencies, contradictions, and coverage before the documents are frozen.
---

# Review Specification

Audit a specification set: one or more PRDs, one or more EDDs, or a linked set. Resolve findings in place when the user asks for changes. Do not invent product behavior.

User-facing prompt reference:

- `.agents/prompts/review-specification.prompt.md`

## When to use

- The user asks for gaps, ambiguities, inconsistencies, or contradictions in a specification.
- One or more PRD and EDD pairs describe related behavior.
- Several documents share terms, owners, or boundaries.
- A document in one domain depends on a document in another domain.
- A document is near approval and needs a final audit.
- Several review rounds keep finding new items.

For a single EARS-only or STE-only audit, use `.agents/skills/review-ears/SKILL.md` or `.agents/skills/review-ste100/SKILL.md`. This skill coordinates the whole review.

## Inputs to inspect

- The target specification set. A set can contain one or more PRDs and one or more EDDs, grouped by domain. For example, the work model PRD/EDD and the coordination engine PRD/EDD.
- `.agents/references/ears.reference.md`
- `.agents/references/asd-ste100.reference.md`
- `.agents/skills/create-prd/prd-template.md`
- `.agents/skills/create-edd/edd-template.md`
- Linked context: `docs/vision.md`, `docs/glossary.md`, and related ADRs.

## Document map

Before the checks, record one row for each document:

| Field      | Meaning                                                    |
| ---------- | ---------------------------------------------------------- |
| Path       | The document path.                                         |
| Type       | PRD or EDD.                                                |
| Domain     | The platform area, such as work model or coordination.     |
| Status     | Draft, in review, or approved.                             |
| Owns       | The concepts that this document is the canonical owner of. |
| Depends on | The documents that it cites or assumes.                    |

Use the map to find a concept with two owners, a concept with no owner, or a dependency that the documents do not state.

## Workflow

1. Read every target document fully before you report a finding.
1. Build the document map.
1. Review each document against its template.
1. Review each PRD and EDD pair. The EDD must cover every product requirement. The PRD must not claim behavior that the EDD does not define.
1. Review across the set. Check shared terms, one canonical owner for each concept, stated boundaries, and dependencies between documents.
1. Build a findings backlog ordered by severity. Do not print the backlog.
1. Classify each finding as a contradiction, a gap, an ambiguity, an inconsistency, or a style issue.
1. Apply a fix directly when the intent is clear and the change is mechanical.
1. Ask one question at a time for a design choice. Give the current understanding, why it matters, a recommended answer, and the question.
1. After the answer, apply it, re-lint, and continue with the next finding.
1. Record each durable decision with the choice, the reasons, the rejected alternatives, and a revisit condition. This prevents the same finding from returning.
1. Apply the stop rule at the end of the round.

## Checks

| Check          | Question                                                                                         |
| -------------- | ------------------------------------------------------------------------------------------------ |
| Document map   | Does each document state its domain, owned concepts, and dependencies?                           |
| EARS           | Does each requirement have one system, one `SHALL`, and one testable obligation?                 |
| STE            | Is the prose short, active, present tense, and unambiguous?                                      |
| Terms          | Does each domain term have one definition, one spelling, and one owning document across the set? |
| Cross-links    | Does each ID, path, and requirement reference resolve within the set?                            |
| Pairing        | Does each PRD behavior have an EDD contract, and does each EDD behavior have a PRD source?       |
| Scenarios      | Is each setup complete, and does each negative case have one cause?                              |
| Coverage       | Does each in-scope concept have a scenario or an out-of-scope statement?                         |
| Contradictions | Does any rule require and forbid the same behavior, within or across documents?                  |
| Scope          | Does each document's scope rule describe what it contains and what it defers?                    |
| Sequencing     | Is the dependency order between documents stated and respected?                                  |

## Trivial and non-trivial findings

- **Trivial:** a missing system name, a stale count, a term spelling, a broken cross-reference, or a scenario setup gap. Fix it.
- **Non-trivial:** a change to behavior, scope, an invariant, or a product decision. Ask.

Do not ask the user to confirm a mechanical fix.

## Stop rule

Stop when no material finding remains:

- No finding changes behavior, a requirement, an invariant, or a test.
- Every in-scope concept has an exercising scenario.
- Every scenario is self-contained.
- Every term has one meaning.
- Every requirement has one `SHALL`.
- Every concept has one canonical document.
- Every document boundary is stated.
- Every cross-document reference resolves.

Record the remaining style findings. Do not chase them. Freeze the documents. Reopen only for a contradiction, an untestable requirement, or a broken cross-reference.

## Output

- The updated documents, or a draft when the user asked for one.
- A document map when the set has more than one document.
- A findings log grouped by severity.
- The recorded decisions.
- A freeze statement with the remaining residuals.

## Boundaries

- Do not add scope to make a document look complete.
- Do not resolve a product question by preference. Ask.
- Do not treat the PRD and the EDD as separate truths. The PRD owns product behavior; the EDD owns the technical contract.
- Do not review a document in isolation when the set shares terms or behavior.
- Do not let one rule live in two documents without a canonical owner.
- Do not run unbounded rounds. Use the stop rule.
