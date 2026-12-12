# rename-files.sh

## Purpose

Small helper to rename repository files or directories and update textual
references across the repository. It is useful for agent files, prompts,
skills, documentation, or any other tracked asset. It stages the affected paths
but does not commit.

## Usage

Use the helper through the rename skill. The skill chooses the paths, runs a dry
run, and reviews the result.

The skill entry point is:

```text
.agents/skills/rename-files/SKILL.md
```

## Notes

- The script requires a clean git working tree. Staged, unstaged, and untracked
  changes all block the run.
- It rejects absolute paths and parent traversal.
- It will `git mv` tracked files and `mv` untracked files, then update textual
  references (both path and basename).
- It stages only the moved paths and the rewritten reference files.
- It does not create a commit. Review `git diff --staged` and commit with an
  appropriate Conventional Commit message.

## Validation

Run the validator locally before changing or renaming AI assets:

```bash
python3 .agents/scripts/validate.py --strict
```

Example commit message:

```text
chore(agents): rename agent files to '*.agent.md'
```
