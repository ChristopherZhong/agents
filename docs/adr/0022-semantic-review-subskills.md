# 0022 — Semantic review sub-skills stay separate

**Status:** Accepted · 2026-12-21

## Context

`review-ai-assets` routes the semantic domain to six small skills:
`detect-contradictions`, `analyze-semantic-ambiguity`,
`check-persona-consistency`, `assess-cognitive-load`,
`check-semantic-coverage`, and `analyze-composition-conflicts`. Each is 29 to
36 lines and is independently selectable by a harness. Inside this
repository, only `review-ai-assets` references them.

An open question remained: fold them into `review-ai-assets` as sections, or
keep them as separate skills.

## Decision

Keep the six skills separate.

## Consequences

- A harness can route a narrow request, such as a contradiction check,
  directly to the owning skill.
- `review-ai-assets` stays a router and does not grow by about 186 lines.
- The payload keeps six more assets to maintain. Their descriptions must stay
  accurate, or routing selects the wrong one.
- The catalog lists each skill.

## Alternatives rejected

- **Fold all six into `review-ai-assets`:** It hides six capabilities behind
  one skill, contradicts the recent direction of splitting large procedures
  into references, and needs the deprecation cycle before any removal.
- **Keep only `detect-contradictions`:** It keeps the broadest skill but
  removes five focused capabilities that a harness can select directly.
