---
name: manage-optional-bundles
description: Use when the user asks to install or remove an optional bundle (forge, issues, github, gitlab, jira, database) in this repository's .agents/ tree.
---

# Manage Optional Bundles

Use this skill when the user asks to opt in to or opt out of an optional
bundle. One skill manages both directions through the shipped helper;
the user never clones the upstream repository by hand.

User-facing prompt reference:

- `.agents/prompts/manage-optional-bundles.prompt.md`

## Inputs to inspect

- The operation the user asked for: install or remove. When the request
  does not say, ask. Do not guess the direction.
- The bundle names the user named.
- `.agents/config.yaml` — it must record `agents.upstream` and
  `agents.commit` from the core sync. Installs also need it to resolve
  defaults; removals need `optional.bundles` and `optional.tree`. When
  the config is missing, stop and run the `sync-agents` skill first.

## Shared rules

- The helper is
  `.agents/skills/manage-optional-bundles/manage-optional-bundles.py`.
  It fetches the recorded upstream into a temporary clone itself and
  reads it with git only. It never executes fetched content.
- Run the helper with `--dry-run` first. Present the plan and wait for
  the user's approval. Then run the same command without `--dry-run`.
  Exception: during onboarding, the sync agent applies the plan without
  a separate approval. The onboarding prompt is the approval. The plan
  still goes into the end-of-sync preflight.
- Run `.agents/scripts/validate.py --strict` at the end. Fix every
  reported error before you report completion.
- During onboarding, the sync agent selects the bundles. A git target
  selects `forge`. It also selects the provider bundle when the origin
  provider has one. With no origin, it selects no provider bundle. The
  `sync-agents` skill owns this selection.

## Install workflow

1. Confirm each bundle name with the user. Name only the bundles the user
   wants. During onboarding, the sync agent selects the bundles and already
   has approval. Do not ask again. The helper adds hard dependencies
   automatically and prints each auto-included bundle: naming `github` also
   installs `forge`, and naming `jira` also installs `issues`.
   Dependencies never choose a provider, and no bundle requires one:
   `forge` installs alone. Name a provider bundle, or record a
   bring-your-own provider (next step), only when the user wants provider
   commands ready in the tree.
1. When the user brings their own provider, write the provider reference
   file with the user. Cover the sections in the forge bundle's provider
   contract (`forge-provider-contract.reference.md`). Record
   `.agents/context/forge.md` with a `reference:` line that names the
   file, and confirm the file exists. Do this before or after the
   install; the helper does not require it.
1. Run the helper with the `install` subcommand in dry-run mode:

   ```bash
   python3 .agents/skills/manage-optional-bundles/manage-optional-bundles.py install --bundle <name> --dry-run
   ```

1. Record the project values the bundle needs in `.agents/context/`, using
   only values the user provides. Follow
   `.agents/references/context-format.reference.md`. The forge bundle
   reads its provider reference from `.agents/context/forge.md`. The issues
   bundle reads it from `.agents/context/issues.md`. A provider bundle such
   as Jira needs its site, cloud ID, project key, and field metadata. Do
   not invent a value.
1. Report the installed files, the recorded `optional.bundles` list, and
   the recorded `optional.tree`.

## Remove workflow

1. Confirm each bundle name with the user. Removing a provider bundle
   needs no replacement: `forge` remains valid alone. Removing `forge`
   requires removing its provider bundle (`github` or `gitlab`) in the
   same run. Removing `issues` requires removing `jira` in the same run. The helper refuses to remove a bundle while a remaining
   bundle depends on it: present each dependent bundle and ask whether
   to remove it in the same run.
1. Run the helper with the `remove` subcommand in dry-run mode:

   ```bash
   python3 .agents/skills/manage-optional-bundles/manage-optional-bundles.py remove --bundle <name> --dry-run
   ```

   The helper deletes only files byte-identical to the recorded bundle
   snapshot. It never deletes a path that the core payload or a
   remaining bundle also provides.

1. Check `.agents/context/` for project values that only the removed
   bundle needed — for example `.agents/context/forge.md` when both
   `forge` and its provider are gone. Present each such file and remove
   it only with the user's approval. The helper never deletes context
   files; they are this repository's own notes.
1. Report the removed files, any kept shared files, and the recorded
   `optional.bundles` list that remains.

## Boundaries

- Run the helper only when the user explicitly asks to install or remove
  named bundles. It writes and deletes files and updates
  `.agents/config.yaml`.
- When the helper refuses — an unknown or unrecorded bundle, a
  dependency still in use, or a file that differs from the recorded
  snapshot — stop. Present the refusal. Resolve a differing file by
  hand or with the `sync-agents` skill. Do not overwrite or delete it
  to force the operation through.
- The bundle `README.md` is documentation. The helper never copies it
  on install.
- Later updates to a recorded bundle go through the `sync-agents`
  skill, not this skill.

## Output expectations

- Install: the named bundles (plus auto-included dependencies) are
  copied into `.agents/` and recorded in `.agents/config.yaml`.
- Remove: the named bundles' files are gone, except paths a remaining
  bundle or the core payload also provides, and the config no longer
  records them.
- The validator passes in strict mode.
