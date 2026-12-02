# Create Worktree Prompt

Create or reuse a git worktree for a branch.

Workflow reference:

- `.agents/skills/create-worktree/SKILL.md`

Requirements:

- Before creating a branch, ask the user to select **Issue-associated** or
  **No associated issue**.
- If **Issue-associated** is selected, get the issue ID. Ask for its provider
  when a numeric ID could refer to more than one tracker.
- If **No associated issue** is selected, do not add an issue ID to the branch.
  Use the task description after the full-word branch type.
- Use a branch name that describes the work. Use a full-word type prefix, such
  as `feature`, `fix`, or `chore`, and use lowercase kebab-case.
- Read user-wide and repository worktree config. Apply the configured path
  precedence and defaults in the skill.
- Check the primary checkout, registered worktrees, destination path, and
  branch location before creating anything.
- Never switch the primary checkout from its current branch. Stop and ask if it
  is not on the repository's default branch.
- Prepare only the setup steps that the repository documents.
- Do not copy secrets, remove worktrees, delete branches, start services,
  commit, or push.

Output format:

1. Issue association choice
1. Branch
1. Worktree path
1. Created or reused
1. Base ref
1. Blockers or user decisions
