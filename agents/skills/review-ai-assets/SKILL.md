---
name: review-ai-assets
description: Use when a combined quality review of agents, skills, prompts, and their composition is needed across structural, semantic, behavioral, and maintainability domains.
---

# Review AI Assets

Use this skill for a complete review of an AI asset or a related set of assets.

## Scope

This skill routes checks to existing validators and specialist skills. It
reports findings and permitted fixes; it does not duplicate specialist
procedures or invent asset intent. Ask when a proposed fix requires an
unapproved behavior or policy decision.

User-facing prompt reference:

- `.agents/prompts/review-ai-assets.prompt.md`

## Inputs to inspect

- Target agent, skill, prompt, rule, and reference files
- Directly linked Markdown assets
- All files under `.agents/rules/`
- Existing review workflows

## Review domains

Route each domain to the skill that owns the corresponding workflow. Do not
copy or restate that workflow in this skill.

### Structural

Check names, metadata, Markdown structure, repository references, layout, and duplicate prose.

- Run `.agents/scripts/validate.py --strict`.
- Use `.agents/skills/validate-ai-assets/SKILL.md` for
  layout and convention interpretation.
- Use `.agents/skills/align-assets/SKILL.md` for skill, prompt,
  and agent linkage.

### Semantic

Check meaning and cross-asset behavior with dedicated skills:

- `.agents/skills/detect-contradictions/SKILL.md`
- `.agents/skills/analyze-semantic-ambiguity/SKILL.md`
- `.agents/skills/check-persona-consistency/SKILL.md`
- `.agents/skills/assess-cognitive-load/SKILL.md`
- `.agents/skills/check-semantic-coverage/SKILL.md`
- `.agents/skills/analyze-composition-conflicts/SKILL.md`

### Behavioral

Check scope, workflow completeness, safety, and formal requirements:

- Use `.agents/skills/review-skill/SKILL.md` for skill scope,
  workflow, gaps, ambiguity, and safety.
- Use `.agents/skills/review-prompts/SKILL.md` for prompt
  triggering conditions, coverage, and cross-prompt conflicts.
- Use `.agents/skills/review-ears/SKILL.md` for behavioral
  requirements.
- Use repository rules for permission, git, shell, and destructive-operation
  boundaries.

### Editorial and maintainability

Check voice, terminology, redundancy, alignment, and token efficiency:

- Use `.agents/skills/review-ste100/SKILL.md` for durable
  technical prose.
- Use `.agents/skills/review-skill/SKILL.md` for maintainability
  and token efficiency.
- Use `.agents/skills/review-prompts/SKILL.md` for prompt voice,
  duplication, and coverage.
- Use `.agents/skills/align-assets/SKILL.md` for cross-asset
  alignment, whole-repository information duplication, and canonical
  ownership.

### Automation opportunities

As a cross-cutting check, identify repeated or deterministic review steps that
could be handled by a script to reduce manual effort and token use. Prefer
checks with objective inputs and outputs, such as naming, frontmatter,
reference, and format validation. Keep semantic judgments in review skills.
Report candidate automation with its trigger, expected result, and failure
reporting needs. Recommend automation; do not add scripts unless requested.

## Workflow

1. Identify the review target and expected asset type.
1. Read the target and all directly linked assets.
1. Route the target through the four domains above.
1. Invoke specialist skills only when they apply to the target.
1. Identify suitable mechanical automation candidates without treating subjective judgments as deterministic checks.
1. Apply mechanical or unambiguous High and Medium fixes. Ask before a fix that
   changes behavior or policy.
1. Re-run structural validation and material specialist rechecks.
1. Report pass/fail status and unresolved assumptions.

## Output format

1. Findings by severity with file paths
1. Domain results: structural, semantic, behavioral, editorial and maintainability
1. Specialist skills invoked
1. Automation opportunities, or state that none are suitable
1. Fixes applied
1. Open questions
1. Readiness summary
