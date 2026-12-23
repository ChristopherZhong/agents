# Review Specification Prompt

Review a specification set of one or more PRDs and EDDs for gaps, ambiguities, inconsistencies, contradictions, and coverage.

Workflow reference:

- `.agents/skills/review-specification/SKILL.md`

Requirements:

- Read every target document fully before reporting.
- Fix mechanical findings directly.
- Ask one question at a time for design choices.
- Record durable decisions with a revisit condition.
- Stop at the stop rule and state the remaining residuals.

Output format:

1. Findings by severity
1. Decisions recorded
1. Freeze statement
