# Manage Optional Bundles Prompt

Install or remove named optional bundles in this repository's `.agents/` tree.

Workflow reference:

- `.agents/skills/manage-optional-bundles/SKILL.md`

Requirements:

- Name the operation (install or remove) and each bundle it applies to.
  Ask when the operation is not clear.
- Install: the helper adds dependencies automatically (naming `github`
  also installs `forge`). `forge` may be named alone; add a provider
  bundle or a bring-your-own provider reference only when the user wants
  provider commands in the tree.
- Remove: the helper refuses to remove a bundle while a remaining bundle
  depends on it. Present the dependent bundle. Removing the last
  provider bundle leaves `forge` alone, which is valid.
- Run the helper with `--dry-run` first and present the plan.
- Wait for approval before the helper writes or deletes any file.
- Record project values in `.agents/context/` only from values the user
  provides. On removal, present any context file only the removed bundle
  needed and delete it only with approval.
- Run `.agents/scripts/validate.py --strict` and resolve any failures
  before reporting completion.

Output format:

1. Operation performed and bundles affected
1. Files created, removed, skipped, or kept shared
1. Recorded `optional.bundles` and `optional.tree`
1. Validation status
