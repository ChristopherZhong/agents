---
name: create-worktree
description: Use when a task needs a git worktree created or reused, its configured location resolved, and the primary checkout kept unchanged.
---

# Create Worktree

Create or reuse a worktree without changing the primary checkout. This skill
does not remove worktrees, delete branches, start services, commit, or push.

User-facing prompt reference:

- `.agents/prompts/create-worktree.prompt.md`

## Inputs

- **Issue association**: ask the user to select either **Issue-associated** or
  **No associated issue**.
- **Issue ID**: required when Issue-associated is selected. Use the provider's
  native form when it matches the repository. Keep self-identifying keys such
  as `PROJ-123`. Prefix an external numeric ID with the full provider name.
  Ask which provider applies when a numeric ID is ambiguous.
- **Description**: a short, lowercase, kebab-case description of the task.
- **Branch type**: use a full word, such as `feature`, `fix`, or `chore`. Do not
  abbreviate conventional commit types.
- **Base ref**: default to the repository's default branch.
- **Reuse allowed**: use true for a resumable workflow branch and false for a
  new task branch.

Never invent an issue ID. If the user selects **No associated issue**, omit the
issue ID and use the description after the branch type.

Branch formats:

```text
<type>/<issue-ID>--<description>
<type>/<description>
```

Examples:

```text
feature/PROJ-123--configure-worktree-policy
feature/configure-worktree-policy
```

## Resolve configuration and paths

Read these files if they exist:

- User-wide config: `~/.agents/config.yaml`
- Repository config: `<primary-checkout>/.agents/config.yaml`

Do not create or modify either config file as part of worktree creation.

The user-wide config can define a default root and per-repository overrides:

```yaml
worktrees:
  root: ~/worktrees
  owner/repo: ~/repo.worktrees
```

The repository config can define a shared repository-specific root:

```yaml
worktrees:
  root: ../repo.worktrees
```

Treat `root` and each `owner/repo` key as direct children of `worktrees`.
Expand `~` to the user's home directory. Resolve relative paths in the user-wide
config from the home directory. Resolve relative paths in the repository config
from the primary checkout root.

Resolve the worktree location in this order:

1. A matching `owner/repo` entry in the user-wide config. Append the branch
   path to its configured root.
1. `worktrees.root` in the repository config. Append the branch path.
1. `worktrees.root` in the user-wide config. Append `<repo-name>/<branch>`.
1. The default `<home>/worktrees/<repo-name>/<branch>`.
1. The sibling fallback
   `<parent-of-primary>/<primary-basename>.worktrees/<branch>` only when the
   home directory is unavailable.

Find `owner/repo` from the repository's `origin` remote. Use the primary
checkout's directory name for `<repo-name>`. Preserve branch slashes as path
separators. If a configured path is invalid or cannot be resolved, report the
problem and ask; do not silently choose another location. If `origin` is
missing, ask for the worktree root and the `owner/repo` key.

## Workflow

1. Run `git worktree list --porcelain`. Treat its first worktree entry as the
   primary checkout.
1. Resolve the default branch with
   `git symbolic-ref --quiet --short refs/remotes/origin/HEAD` and remove the
   `origin/` prefix. If this fails, ask for the base ref.
1. Confirm the primary checkout is on the default branch. If it is not, stop
   and ask. Never switch its branch.
1. Check for conflicts. Stop and ask when:
   - The destination exists but is not a registered worktree.
   - The branch is checked out in another worktree. Report that path.
   - The branch exists and reuse is not allowed.
1. Create or reuse the worktree:
   - Registered destination for this branch and reuse allowed: reuse it.
   - Local branch exists: `git worktree add <path> <branch>`.
   - Branch exists only on the remote: fetch it, create a local tracking
     branch, then add the worktree.
   - New branch: fetch the base ref, then run
     `git worktree add -b <branch> <path> origin/<base-ref>`.
1. Prepare the worktree only with setup steps documented by the repository.
   Link or create environment files only when documented. Never copy secrets.
1. Use the worktree for all subsequent work. Do not edit the primary checkout.
1. Report the branch, path, whether it was created or reused, and the base ref.

## Cleanup

- Do not remove a worktree unless the user asks.
- Before removal, run `git status --short` in the worktree. Stop when it has
  changes.
- Remove only after approval: `git worktree remove <path>`.
- Do not use `--force` without explicit approval.
- Do not delete the branch unless the user asks.

## Safety

- Do not run destructive git commands.
- Do not start, stop, or restart services.
- Do not commit or push.
- Stop when a path, branch, or base ref is ambiguous.
