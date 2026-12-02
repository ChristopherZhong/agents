---
name: review-ai-assets
description: Orchestrates a combined quality review of agents, skills, prompts, and their composition across structural, semantic, behavioral, and maintainability domains.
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
- `.agents/rules/naming-conventions.rule.md`
- `.agents/rules/markdown.rule.md`
- `.agents/rules/agent-behavior.rule.md`
- Existing review workflows

## Review domains

Route each domain to the skill that owns the corresponding workflow. Do not
copy or restate that workflow in this skill.

### Structural

Check names, metadata, Markdown structure, repository references, and layout.

- Run `.agents/scripts/validate.py --root .`.
- Use [validate-ai-assets](.agents/skills/validate-ai-assets/SKILL.md) for
  layout and convention interpretation.
- Use [align-assets](.agents/skills/align-assets/SKILL.md) for skill, prompt,
  and agent linkage.

### Semantic

Check meaning and cross-asset behavior with dedicated skills:

- [detect-contradictions](.agents/skills/detect-contradictions/SKILL.md)
- [analyze-semantic-ambiguity](.agents/skills/analyze-semantic-ambiguity/SKILL.md)
- [check-persona-consistency](.agents/skills/check-persona-consistency/SKILL.md)
- [assess-cognitive-load](.agents/skills/assess-cognitive-load/SKILL.md)
- [check-semantic-coverage](.agents/skills/check-semantic-coverage/SKILL.md)
- [analyze-composition-conflicts](.agents/skills/analyze-composition-conflicts/SKILL.md)

### Behavioral

Check scope, workflow completeness, safety, and formal requirements:

- Use [review-skill](.agents/skills/review-skill/SKILL.md) for skill scope,
  workflow, gaps, ambiguity, and safety.
- Use [review-prompts](.agents/skills/review-prompts/SKILL.md) for prompt
  triggering conditions, coverage, and cross-prompt conflicts.
- Use [review-ears](.agents/skills/review-ears/SKILL.md) for behavioral
  requirements.
- Use repository rules for permission, git, shell, and destructive-operation
  boundaries.

### Editorial and maintainability

Check voice, terminology, redundancy, alignment, and token efficiency:

- Use [review-ste100](.agents/skills/review-ste100/SKILL.md) for durable
  technical prose.
- Use [review-skill](.agents/skills/review-skill/SKILL.md) for maintainability
  and token efficiency.
- Use [review-prompts](.agents/skills/review-prompts/SKILL.md) for prompt voice,
  duplication, and coverage.
- Use [align-assets](.agents/skills/align-assets/SKILL.md) for cross-asset
  alignment and duplication.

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
1. Apply High and Medium fixes when the repository rules permit edits.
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
