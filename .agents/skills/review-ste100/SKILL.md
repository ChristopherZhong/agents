---
name: review-ste100
description: Use when a document needs an ASD-STE100 Issue 9 prose audit for approved words, clarity, sentence limits, and consistency.
---

# Review STE100

Audit technical prose in a document against ASD-STE100 Issue 9. Report defects.
Do not weaken EARS requirements to satisfy a style rule.

User-facing prompt reference:

- `.agents/prompts/review-ste100.prompt.md`

## When to use

- The user asks for an STE, ASD-STE100, or Simplified Technical English review.
- A specification, design document, plan, runbook, or durable note needs a
  prose review.
- A review finds unapproved words, long sentences, passive voice, inconsistent
  terms, or vague wording.

For a conversational gap review, use `.agents/skills/conduct-interview/SKILL.md`
instead. This skill is a written audit.

## Inputs to inspect

- The target document or pasted text.
- `.agents/references/asd-ste100.reference.md`
- `.agents/references/ears.reference.md` for behavioral requirements.
- Related documents that establish terms and conventions.

## Workflow

1. Read the STE Issue 9 reference and the target document.
1. Check words and terms: approved words, parts of speech, meanings, forms,
   technical nouns, technical verbs, multi-word nouns, and spelling (Section 1
   and Section 2).
1. Check verbs and voice: approved verb forms, allowed tenses, past participles,
   `-ing` forms, active voice, and the descriptive passive exception (Section 3).
1. Check sentences: length, articles, demonstrative adjectives, omitted words,
   contractions, vertical lists, and connecting words (Section 4 and Section
   8).
1. Check procedures and notes: 20-word limit, one instruction per sentence,
   imperative form, condition first, note content, and safety instructions
   (Sections 5 and 7).
1. Check descriptive writing: 25-word limit, key words, paragraphs, one topic
   per paragraph, and six-sentence paragraph limit (Section 6).
1. Check punctuation and word count: semicolons, hyphens, parentheses, colons
   in vertical lists, and word-count rules (Section 8).
1. Check writing practices and recommendations: sentence construction,
   restricted meanings, phrasal verbs, consistent style, and GR-1 to GR-8
   (Section 9).
1. Check behavioral requirements for valid EARS before you review their prose.
   Keep EARS keywords and `SHALL` as the intentional repository exception.
1. Propose a rewrite that preserves the meaning.
1. Ask before applying a rewrite when the intent is unclear.
1. Report findings by severity and state whether the document passes.

## Output format

```markdown
## Findings

- **High:** [Meaning or safety defect.] (`section`, Rule X.Y)
- **Medium:** [Clarity or consistency defect.] (`section`, Rule X.Y)
- **Low:** [Style issue.] (`section`, Rule X.Y)

## Proposed rewrites

- Before: [original sentence]
- After: [STE sentence]

## Summary

[Pass or fail. State the remaining assumptions or limits.]
```

## Rules

- Keep the meaning. Do not remove a requirement, condition, or warning.
- Keep EARS keywords and `SHALL` in behavioral requirements. Treat `SHALL` as
  an intentional exception to the Issue 9 dictionary, which maps `shall` to
  `MUST`.
- Use `MUST` for obligation, `CAN` for possibility, ability, or permission, and
  `RECOMMEND (v)` for a recommendation in ordinary prose. Do not use `should`.
- Cite the relevant Issue 9 Part 1 rule number from
  `.agents/references/asd-ste100.reference.md` when you report a defect.
- Do not apply STE to code, identifiers, paths, or commit messages.
- Treat a long EARS sentence as a Low finding. Do not remove `SHALL` to shorten
  it.
