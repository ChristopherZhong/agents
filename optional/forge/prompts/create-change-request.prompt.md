# Create Change Request Prompt

Create a change request for the current branch.

Workflow reference:

- `.agents/skills/create-change-request/SKILL.md`

Requirements:

- Read `.agents/references/forge-conventions.reference.md` first.
- Read the provider reference path from the project profile in
  `.agents/context/`.
- Delegate the work to `forge-specialist` when it is available. Otherwise ask
  the user to run the skill manually.
- Run `.agents/skills/verify-forge-auth/SKILL.md` before any provider call you
  perform yourself.
- Verify the branch state and the included commits.
- Check for an existing open change request for the source branch.
- Do not push a protected branch.
- Use `.agents/skills/create-change-request/change-request-template.md`.
- Keep the test plan honest.

Output format:

1. The change-request URL
1. The target branch and issue reference
1. The checks that ran, or a statement that no automated tests ran
