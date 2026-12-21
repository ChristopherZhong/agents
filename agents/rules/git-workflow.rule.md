# Git workflow preference

Team preferences and non-negotiable rules for contributors and automation:

- Use the local `git` CLI (in-repo terminal) for commits and pushes by default.
  - Rationale: uses the local worktree, respects local hooks and user identity,
    and does not require external helper toolchains as a prerequisite.
- Only use GUI clients, MCP, or other Git helpers when the user explicitly
  requests them.
- Commit messages must follow the [Conventional Commits](https://www.conventionalcommits.org/) format (for example, `chore(ci): ...`).
- If a previous commit or workflow step violated these rules, correct it
  immediately in the current session before reporting completion.

## Rules

- A pull request that completes an issue must contain `Closes #<issue-ID>` in
  its body. GitHub closes the issue only when a merged pull request contains a
  closing keyword.
- Do not automatically commit changes. Always stage and wait for user review before committing.
  - Exception: the sync agent commits in its dedicated sync worktree on the
    sync branch. The onboarding prompt is the approval. See
    `.agents/skills/sync-agents/SKILL.md`.
- When making automated edits, stage the changes and verify the resulting file
  contents before reporting completion.

## Worktrees

- Do task work in a dedicated worktree. Use `.agents/skills/create-worktree/SKILL.md`
  to resolve its path and create or reuse it.
- Keep the primary checkout on the repository's default branch. Never switch
  its branch. If it is not on the default branch, stop and ask before proceeding.
- Do not edit task files in the primary checkout.
  - Exception: an approved local merge of the sync branch runs in the primary
    checkout. See `.agents/skills/sync-agents/SKILL.md`.
- Before branch creation, ask the user to select whether the task has an issue.
  If there is no associated issue, use the description without an issue ID.
- Use full-word conventional branch types, such as `feature`, `fix`, and
  `chore`. Use `<type>/<issue-ID>--<description>` when an issue is associated,
  and `<type>/<description>` when it is not.
- Do not remove a worktree or delete a branch without explicit approval.
- Do not use force removal. Ask first.
