# Review AI Assets Prompt

Run the complete AI asset review for this repository.

Workflow reference:

- `.agents/skills/review-ai-assets/SKILL.md`

Requirements:

- Route the review through structural, semantic, behavioral, and
  editorial-and-maintainability domains.
- Invoke dedicated semantic and specialist skills as applicable.
- Reuse existing layout, skill, prompt, requirements, prose, and alignment
  workflows instead of duplicating them.
- Identify repeated or deterministic checks that could be scripted to reduce
  manual effort and token use; distinguish candidates from subjective checks
  and do not implement new scripts unless requested.
- Report findings by severity with exact file paths.
- Apply only fixes allowed by repository rules.
- Re-run validation after material edits.

Output format:

1. Findings by severity
1. Domain results
1. Specialist skills invoked
1. Automation opportunities, or state that none are suitable
1. Fixes applied
1. Open questions
1. Readiness summary
