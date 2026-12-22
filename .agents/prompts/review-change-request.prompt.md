# Review Change Request Prompt

Perform an initial review of a change request.

Workflow reference:

- `.agents/skills/review-change-request/SKILL.md`

Requirements:

- Read `.agents/references/forge-conventions.reference.md` first.
- Read the provider reference path from the project profile in
  `.agents/context/`.
- Delegate every provider fetch and post to `forge-specialist` when it is
  available. Otherwise the main agent performs the provider steps itself.
- Run `.agents/skills/verify-forge-auth/SKILL.md` before any provider call you
  perform yourself.
- Keep the review read-only with respect to repository state. Do not commit,
  push, merge, or run migrations. Posting the review and its inline comments,
  replacing an earlier agent note, and resolving the listed threads are the
  only provider writes.
- Judge the diff against the project conventions.
- Include the traffic light every time.
- Use `.agents/skills/review-change-request/review-template.md` for the report.
- When `forge-specialist` is available, prepare inline comments but do not post
  them yourself. Otherwise post them with the review.
- Resolve only the threads that the review confirms are fixed.

Output format:

1. The traffic light and reason
1. The checklist and findings
1. The proposed inline comments and thread resolutions
