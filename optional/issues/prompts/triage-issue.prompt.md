# Triage Issue Prompt

Estimate delivery effort and assess readiness for an issue.

Workflow reference:

- `.agents/skills/triage-issue/SKILL.md`

Requirements:

- Read `.agents/references/issue-conventions.reference.md` first.
- Run `.agents/skills/verify-issue-auth/SKILL.md` when the provider is used.
- Ground the estimate in repository paths, counts, and configuration.
- Separate technical risk from delivery cost.
- Give the assumptions and a range. Avoid false precision.
- Check PRD or EDD readiness against the core template.
- Merge labels. Never drop an unrelated label.
- Do not imply that implementation is complete.

Output format:

1. The effort range and assumptions
1. The readiness result (ready, not ready, or not assessed) and reason
1. The proposed issue update
