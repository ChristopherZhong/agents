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

- The git working tree is clean. The helper script refuses to run otherwise.
- The destination path does not exist.

## Workflow

1. Confirm the old path and the intended new path.
1. Run the helper script at `.agents/skills/rename-files/rename-files.sh <old> <new>`.
   It renames the path, updates textual references, and stages the changes.
1. Review the staged diff for unintended replacements.
1. Present the changes for human review before committing.

## Output expectations

- The path is moved to its new location.
- Related references are updated consistently.
- The change is staged and ready for review.
