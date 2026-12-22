# Update Change Request Prompt

Refresh an existing change-request body after new commits.

Workflow reference:

- `.agents/skills/update-change-request/SKILL.md`

Requirements:

- Read `.agents/references/forge-conventions.reference.md` first.
- Read the provider reference path from the project profile in
  `.agents/context/`.
- Delegate the work to `forge-specialist` when it is available. Otherwise ask
  the user to run the skill manually.
- Run `.agents/skills/verify-forge-auth/SKILL.md` before any provider call you
  perform yourself.
- Compare the body with the latest commits, the diff, and the issue context
  when one exists.
- Update only a stale, incomplete, or misleading section.
- Preserve useful existing details.
- Keep the test plan honest.

Output format:

1. The change-request URL
1. The sections that changed
1. A statement when the body is already aligned
