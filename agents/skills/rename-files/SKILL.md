---
name: rename-files
description: Use when renaming repository files or directories and updating related references across the repo.
---

# Rename Files

Use this skill when a repository path needs to be renamed and related references should be updated consistently.

## Inputs to inspect

- The current file or directory path to rename.
- Any related documentation, prompt, skill, agent, or rule files that reference that path.
- Repository guidance in AGENTS.md.

## Prerequisites

- The git working tree is clean. The helper script refuses to run on staged,
  unstaged, or untracked changes.
- The destination path does not exist.
- The old and new paths stay inside the repository.

## Workflow

1. Confirm the old path and the intended new path.
1. Run the helper script in dry-run mode:
   `.agents/skills/rename-files/rename-files.sh --dry-run <old> <new>`.
1. Review the planned moves and the files that would change.
1. Run the helper script without `--dry-run`. It renames the path, updates
   textual references, and stages only the moved path and the rewritten files.
1. Review the staged diff with `git diff --staged` for unintended replacements.
1. Run `.agents/scripts/validate.py --strict`.
1. Present the changes for human review before committing.

If a replacement is wrong, stop and ask. Do not commit. Restore the old path
from git history and remove the new path before you retry.

## Output expectations

- The path is moved to its new location.
- Related references are updated consistently.
- The change is staged and ready for review.
