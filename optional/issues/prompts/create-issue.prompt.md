# Create Issue Prompt

Create an issue from the requested scope.

Workflow reference:

- `.agents/skills/create-issue/SKILL.md`

Requirements:

- Read `.agents/references/issue-conventions.reference.md` first.
- Run `.agents/skills/verify-issue-auth/SKILL.md` before any provider call.
- Resolve the project, issue type, parent, and components from the project
  profile or the user. Do not guess.
- Discover field IDs from issue-type metadata.
- Do not create a trial issue to test a field.

Output format:

1. The issue key or number and link
1. The fields that were set
1. Any value that the user must confirm
