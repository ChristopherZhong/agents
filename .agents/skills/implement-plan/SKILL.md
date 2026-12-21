---
name: implement-plan
description: Use when a plan in .agents/docs/plans must be executed from start to finish, including the worktree, the validation, and the optional issue and change request steps.
---

# Implement Plan

Execute a plan file. Do its steps, validate the result, and stop at each approval gate.

## Inputs

- A plan path, or a selection from `.agents/docs/plans/*.plan.md` when the call gives none.
- Plan files use the `<name>.plan.md` suffix under `.agents/docs/plans/`.

Ask for the plan when the directory is missing, is empty, or the choice is
not clear.

## Read the plan first

1. Read the full plan before you change any file.
1. Confirm that the plan has a goal, steps, and a verification section. Ask the
   user when a section is missing.
1. Treat the plan as a guide, not a contract. A durable decision belongs in an
   architecture decision record. Follow `.agents/skills/create-adr/SKILL.md`.

## Workflow

1. Create or reuse a worktree for the task. Follow
   `.agents/skills/create-worktree/SKILL.md`. Use the branch name in the plan
   when the plan gives one. Otherwise ask whether the task has an issue, as
   `.agents/rules/git-workflow.rule.md` requires.
1. When the plan names an issue and `.agents/context/forge.md` exists, set the
   issue status to `In progress` before the first code change. Use the issue
   lifecycle commands in the provider reference.
1. Do the plan steps in order. Keep the plan scope. Ask before you do work that
   the plan does not name.
1. Keep a session note with `.agents/skills/maintain-work-state/SKILL.md` when
   the plan is long or the task pauses.
1. Run every check in the plan. Also run the repository gates: the test
   command, the Markdown lint, and
   `python3 .agents/scripts/validate.py --strict`.
1. Stage the changes and show the diff. Wait for the user before the commit.
   `.agents/rules/git-workflow.rule.md` owns this gate.
1. Commit with a Conventional Commits message.
1. When the plan names an issue and a forge provider exists: push the branch,
   open or update the change request with a closing keyword such as
   `Closes #N` in the body, and watch the checks. Use the forge bundle skills.
1. Merge only when the user asks and the checks pass. Otherwise report the
   change request link.
1. Do not edit `.agents/` by hand. A payload change goes in `agents/`. The
   self-sync follow-up records it.

## Rules

- Ask before you merge, force-push, delete a branch, or remove a worktree.
- Do not commit to the default branch.
- Do not guess when the plan conflicts with the repository. Report the conflict
  and ask one question.
- Rename a plan file to the `.plan.md` suffix when it has another name.

## Output

Report:

- The plan path and the branch.
- The steps done and the steps skipped, with a reason.
- The check results.
- The commit or the change request link.
- The open decisions.
