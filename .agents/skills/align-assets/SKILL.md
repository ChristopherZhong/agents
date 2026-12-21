---
name: align-assets
description: Use when agents, skills, prompts, rules, references, or docs may maintain the same information in more than one place, so each topic gets one canonical owner and the rest link to it.
---

# AI Asset Alignment

Use this skill when multiple assets may describe the same workflow, or when
the same information may be maintained in more than one file.

## Scope

This skill links, deduplicates, and aligns related assets across the whole
repository. It proposes changes and asks before restructuring, renaming,
merging, or deleting an asset. It does not invent new workflow intent.

The validator reports verbatim duplicated paragraphs as warnings. This skill
owns the semantic pass: the same information stated in different words, and
the choice of one canonical owner for each topic.

User-facing prompt reference:

- `.agents/prompts/align-related-ai-assets.prompt.md`

Use that prompt when you want a short reusable invocation for this workflow. Treat this skill as the procedural source of truth and keep the prompt concise.

## Inputs to inspect

- `.agents/agents/`
- `.agents/prompts/`
- `.agents/skills/`
- `.agents/rules/`
- `.agents/references/`
- `.agents/context/`, when it exists
- `docs/`, when it exists
- See `AGENTS.md` for repository-wide guidance.
- `README.md`

## Workflow

1. Run `.agents/scripts/validate.py` and collect the duplicate-prose
   warnings. Do not add `--strict` for this inventory run; warnings must
   not stop the review. Treat each warning as an inventory item, not as a
   verdict.
1. Review the existing assets and group assets that describe the same
   workflow. Group files that maintain the same topic, even when the
   wording differs.
1. Assign each topic one canonical owner. Use `.agents/rules/` for
   behavior, `.agents/references/` for standards, a skill for a procedure,
   an ADR for a decision, and `.agents/context/` for a durable fact. See
   `.agents/rules/naming-conventions.rule.md` for the layer rules.
1. For each related workflow set, make the skill the procedural source of
   truth. If no skill owns the workflow, propose one through
   `.agents/skills/design-agent/SKILL.md` or ask.
1. Replace restatements with a link to the canonical owner.
1. Make the prompt the concise user-facing invocation and have it reference the skill.
1. Make the agent a thin coordinator that references the skill and prompt instead of restating the workflow.
1. Keep variants only when they differ meaningfully in scope or intent.
   Record the reason for each deliberate variant in the report. Intentional
   copies are not violations: self-sync mirrors, generated files, optional
   bundles that install on their own, and boilerplate recorded in the
   validator exemption set.
1. Propose an update to `AGENTS.md` or the relevant `.agents/rules/` file when a
   new convention needs to be explicit. Get approval before editing.

## Output expectations

- Related workflow assets should be explicitly linked.
- Procedural duplication should move into the skill where possible.
- Prompts and agents should stay concise once the workflow is aligned.
- Each duplicated topic names one canonical owner.
- Remaining duplicated information is listed with the reason it is kept, or
  with the fix that removes it.
- Validator duplicate-prose warnings are cleared, linked to their canonical
  copy, or exempted with a recorded reason.
