# agents

[![License](https://img.shields.io/github/license/ChristopherZhong/agents)](LICENSE)
[![Last commit](https://img.shields.io/github/last-commit/ChristopherZhong/agents)](https://github.com/ChristopherZhong/agents/commits/main)
[![Requires](https://img.shields.io/badge/requires-git%20%2B%20python%203.11%2B-informational)](#requirements)
[![Sync](https://img.shields.io/badge/sync-three--way%20merge-blue)](#how-sync-behaves)

A harness of agent conventions that any repository can sync.

`agents` holds rules, reference standards, skills, prompts, and agent
definitions that are useful in any repository, plus the procedure for
installing and updating them. A repository adopts them by pointing its agent at
this one.

`optional/` holds opt-in bundles for a named platform or stack. A bundle keeps
platform-specific workflows out of the generic payload. The consumer copies a
bundle only when it uses that platform or stack.

## Start here

Paste this into your agent. The copy button is at the top right of the block.

```text
Onboard this repository using the agents harness.

Upstream: https://github.com/ChristopherZhong/agents

1. First run only (no .agents/skills/sync-agents/SKILL.md here): fetch
   upstream objects into a bare temporary repository outside this one.
   Do not clone it and do not check out a working tree:

   git ls-remote <upstream> HEAD
   git init --bare <tmpdir>
   git --git-dir=<tmpdir> fetch --depth=1 <upstream> <head-sha>

   Read the skill from that fetch:
   git --git-dir=<tmpdir> show <head-sha>:agents/skills/sync-agents/SKILL.md

   On an existing sync, read the local .agents/skills/sync-agents/SKILL.md
   instead and skip this step.
1. Follow the sync skill exactly. Reuse the bare repository from step 1 as
   the skill's <tmpdir>. Do not fetch the same commit twice.
1. Stop if any step is ambiguous. The skill creates a dedicated worktree and
   branch. This prompt is approval to commit there and to open a pull request.
   It is not approval to merge.

When you finish, run .agents/scripts/validate.py and report its output, the
files you created or changed, and anything you had to infer.
```

On a repository with no `.agents/` directory, that is a first run: files are
created. On a repository that already syncs, it is an update: changes are
merged. A run that finds the repository in sync does nothing and reports the
recorded state.

The skill is the procedure. There is no binary to install.

## Requirements

- `git` — fetch, diff, and three-way merge.
- Python 3.11 or newer — the validator. The validator uses the standard
  library only.
- Bun — the Markdown linter and formatter. Run `bun install` to install
  the pinned tools.

See `docs/support-matrix.md` for evidence status. CI is configured for Linux
and macOS with Python 3.11 to 3.15. Windows scope is Git Bash or WSL. See that
file for details.

## What gets installed

| From `agents/`            | To the consumer               |
| ------------------------- | ----------------------------- |
| `AGENTS.md`               | `AGENTS.md`                   |
| `rules/`                  | `.agents/rules/`              |
| `skills/`                 | `.agents/skills/`             |
| `prompts/`                | `.agents/prompts/`            |
| `agents/`                 | `.agents/agents/`             |
| `references/`             | `.agents/references/`         |
| `scripts/validate.py`     | `.agents/scripts/validate.py` |
| `linting/` (sibling tree) | Consumer root — see below     |

A consumer's own files in `.agents/` are never touched. Only paths that exist
in the payload are managed.

`optional/` is not part of the payload mapping. Sync does not create an opt-in.
Each bundle lives under `optional/<bundle>/` and mirrors `.agents/` inside that
directory. Copy the bundle's asset directories into `.agents/` by hand, then
record the bundle in `.agents/config.yaml`; later syncs update recorded
bundles.

The payload does not ship `.agents/context/`, `.agents/docs/`, or
`.agents/sessions/`. The work-state convention creates them on demand. Session
notes are not committed.

`linting/` is a second managed tree beside `agents/`. Sync installs its
files at your repository root: `package.json` (merged with yours),
`bun.lock`, `prettier.config.ts`, `.markdownlint-cli2.jsonc`,
`lint-staged.config.ts`, `.prettierignore`, `.husky/pre-commit`, and
`.github/workflows/agents-lint.yml`. Sync detects your CI platform,
package manager, and hook system first (CI files, then your `origin`
remote, then asking). Version one supports GitHub Actions, Bun, and
Husky. Another platform, manager, or hook records `none` for that
component instead of being forced into a wrong fit, and sync offers to
file an upstream issue or hand off a pull-request checklist to add
support. Your edits to these files survive later syncs by three-way
merge. CI checks `AGENTS.md` and `.agents/**`; the hook covers staged
files. See ADR 0024 in `docs/adr/`.

## Core assets

See the [core asset catalog](docs/asset-catalog.md) for a generated map of
the core skills, agents, and prompts. Each skill row shows its trigger and
its linked prompts and agents. Regenerate the catalog with
`python3 tools/generate-asset-catalog.py --root . --output docs/asset-catalog.md`.

## Optional bundles

`optional/` is a sibling of `agents/`. Each bundle is a directory that mirrors
the payload structure with `skills/`, `prompts/`, `agents/`, and `references/`.
It is validated for layout, naming, frontmatter, and references, but it is
exempt from the payload genericity rule. A bundle may name a platform or a stack
because the consumer opts in explicitly.

Available bundles:

| Bundle   | Kind             | Contents                                                                                                     |
| -------- | ---------------- | ------------------------------------------------------------------------------------------------------------ |
| Forge    | Neutral workflow | `forge-specialist`, verify, create, update, and review skills, templates, conventions, and prompts           |
| GitLab   | Provider         | GitLab reference for `glab`, MCP, merge requests, discussions, and pipelines                                 |
| GitHub   | Provider         | GitHub reference for `gh`, MCP, pull requests, review threads, and checks                                    |
| Jira     | Issue tracking   | `jira-specialist`, create, enrich, review, and triage skills, auth check, conventions reference, and prompts |
| Database | Data design      | `schema-architect`, `plan-schema-change`, database conventions reference, plan template, and prompt          |

The forge and provider bundles install as a set. Install `forge` with exactly
one provider bundle. The provider reference supplies commands and terminology;
the forge bundle supplies the workflow.

Deferred bundles:

- Dependency-update merge-request triage (`snyk-renovate`), classified Group C.

Generic orchestration ships as routing guidance in `rules/orchestration.rule.md`.
It does not add a runtime, a mode contract, or a flow runner.

Not shipped:

- Framework scaffolding (`nestjs-module`, `prisma-repository`) and runtime
  checks (`verify-app-startup`, `verify-e2e-tests`). They depend on project
  commands and framework versions, so they stay consumer-owned.

To opt in:

1. Copy the bundle's asset directories into `.agents/`. For a change-request
   workflow, install both bundles:

   ```bash
   cp --recursive optional/forge/agents optional/forge/prompts optional/forge/references optional/forge/skills .agents/
   cp --recursive optional/gitlab/references .agents/
   ```

   Replace `gitlab` with `github` for a GitHub repository.

   For Jira or the database bundle, copy that bundle's `agents/`, `prompts/`,
   `references/`, and `skills/` directories.

1. Record the installed bundles in `.agents/config.yaml` under `optional:`.
   List each bundle name in `bundles`, sorted, and set `tree` to the
   `optional/` tree at the copied commit with
   `git rev-parse <commit>:optional`. Later syncs update only recorded bundles.
1. Record the project values in `.agents/context/` with the format in
   `.agents/references/context-format.reference.md`. The Jira bundle needs the
   site, cloud ID, project key, and field metadata. The forge bundle reads the
   provider reference from `.agents/context/forge.md`.
1. Run `.agents/scripts/validate.py` and confirm the installed tree is valid.

The `manage-optional-bundles` skill performs install and remove
operations for you. Ask your agent to install or remove the named bundles.
The skill runs the shipped helper in
`.agents/skills/manage-optional-bundles/` with an `install` or `remove`
subcommand. The helper fetches the upstream recorded in your
`.agents/config.yaml` into a temporary clone itself — you never clone this
repository by hand. Install copies only the bundle asset directories,
never a bundle `README.md`, and records the sorted bundle names and the
`optional/` tree from `git rev-parse <commit>:optional`. It refuses an
unknown bundle and a destination file that already exists with different
content. The skill runs it with `--dry-run` first and waits for your
approval before any write. The helper adds bundle dependencies
automatically: naming `github` also installs `forge`. It never chooses a
provider for you, and none is required: `forge` installs alone, a provider
bundle or a bring-your-own provider reference (ADR 0021) only adds
ready-made provider commands, so a provider with no shipped bundle needs
no upstream support.

Without an agent, run the installed helper directly after the core sync:

```bash
python3 .agents/skills/manage-optional-bundles/manage-optional-bundles.py install --bundle forge --bundle github --dry-run
python3 .agents/skills/manage-optional-bundles/manage-optional-bundles.py install --bundle forge --bundle github
```

Repeat `--bundle` for each bundle. By default the helper reads
`agents.upstream` and `agents.commit` from your `.agents/config.yaml`.
Pass `--upstream` with a clone path or URL and `--commit` with a full SHA
to install from a different source. Later updates to a recorded bundle
still go through the `sync-agents` skill.

To opt out again, ask your agent to run the same skill's `remove`
operation. It deletes only files that are byte-identical to the recorded
bundle snapshot, keeps paths that the core payload or a remaining bundle
also provides, and refuses a file that differs. It refuses to remove a
bundle while a remaining bundle depends on it. It then unrecords the
bundle. Removing `forge` also removes its provider in the same run:

```bash
python3 .agents/skills/manage-optional-bundles/manage-optional-bundles.py remove --bundle forge --bundle github --dry-run
python3 .agents/skills/manage-optional-bundles/manage-optional-bundles.py remove --bundle forge --bundle github
```

Core assets never reference an optional bundle. An optional asset may reference
a core asset.

## Work state

- `.agents/sessions/` holds active scratch notes. Do not commit them. Add the
  directory to the repository ignore file.
- `.agents/context/` holds durable, verified notes about the repository.
- `.agents/docs/` holds plans for non-trivial work.
- Promote a durable decision that meets the ADR conditions to `docs/adr/`.
- Read `.agents/references/work-state.reference.md` before you create or
  update a work-state file.

## How sync behaves

- Pinned to a payload commit and tree, not a version. The consumer records both
  in `.agents/config.yaml`. The tree keeps the base usable when a rebase merge
  rewrites the commit. Recorded optional bundles share the same commit and one
  `optional/` tree.
- In this repository, payload changes and self-syncs are separate pull
  requests. A self-sync records only a payload commit that is already on
  `main`. The installed copy matches the payload tree recorded in
  `.agents/config.yaml`, which lags the payload on disk between a payload
  merge and its follow-up self-sync.
- Three-way merged. Local edits survive; upstream changes apply around them.
- Never destructive. Ambiguous cases are presented as decisions, not guesses.
- Tooling detected, not assumed. Unsupported CI platforms, package
  managers, and hook systems are recorded as `none` with an upstream
  issue or pull-request handoff, never silently fitted.

## Layout

| Path        | Role                                                                  |
| ----------- | --------------------------------------------------------------------- |
| `agents/`   | The payload — the core product                                        |
| `linting/`  | Lint, format, hook, and CI templates installed at the consumer root   |
| `optional/` | Opt-in platform and stack bundles; sync updates recorded bundles only |
| `.agents/`  | This repository's own copy, produced by self-sync                     |
| `docs/`     | Governance, decisions, support matrix                                 |

## Status

No CLI. No versioned releases and no semantic versions. Consumers pin a
payload commit and tree in `.agents/config.yaml`; commit pinning does
not change. Dated snapshots in `CHANGELOG.md` are the consumable stable
points. Pin the commit and tree that a snapshot records. Diff the
snapshot sections, or the payload commits between snapshots, to review
changes. The procedure is prose plus git.

## License

Apache-2.0 covers this repository. Files copied into another repository are
governed by that repository's own license.
