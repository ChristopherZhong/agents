# agents

[![License](https://img.shields.io/github/license/ChristopherZhong/agents)](LICENSE)
[![Last commit](https://img.shields.io/github/last-commit/ChristopherZhong/agents)](https://github.com/ChristopherZhong/agents/commits/main)
[![Requires](https://img.shields.io/badge/requires-git%20%2B%20python%203.10%2B-informational)](#requirements)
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

1. Clone the upstream repository into a temporary directory outside this one.
2. Read agents/skills/sync-agents/SKILL.md and follow it exactly.
3. Ask me before writing any file. Stop if any step is ambiguous.

Do not commit anything.

When you finish, run .agents/scripts/validate.py and report its output, the
files you created or changed, and anything you had to infer.
```

On a repository with no `.agents/` directory, that is a first run: files are
created. On a repository that already syncs, it is an update: changes are
merged.

The skill is the procedure. There is no binary to install.

## Requirements

- `git` — clone, diff, and three-way merge.
- Python 3.10 or newer — the validator. The validator uses the standard
  library only.
- Bun — the Markdown linter and formatter. Run `bun install` to install
  the pinned tools.

See `docs/support-matrix.md` for evidence status. CI is configured for Linux
and macOS with Python 3.10 to 3.13. Windows scope is Git Bash or WSL. See that
file for details.

## What gets installed

| From `agents/`        | To the consumer               |
| --------------------- | ----------------------------- |
| `AGENTS.md`           | `AGENTS.md`                   |
| `rules/`              | `.agents/rules/`              |
| `skills/`             | `.agents/skills/`             |
| `prompts/`            | `.agents/prompts/`            |
| `agents/`             | `.agents/agents/`             |
| `references/`         | `.agents/references/`         |
| `scripts/validate.py` | `.agents/scripts/validate.py` |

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

A repo-local helper performs the copy and recording steps for you. Run it
from a clone of this repository, with your own repository as `--target`.
It copies only the bundle asset directories, never a bundle `README.md`.
It records the sorted bundle names and the `optional/` tree from
`git rev-parse <commit>:optional`. It refuses an unknown bundle, a forge
bundle without exactly one provider bundle, and a destination file that
already exists with different content. Run it with `--dry-run` first to
see the plan without writes:

```bash
python3 scripts/install-optional-bundle.py --target /path/to/consumer --bundle forge --bundle github --dry-run
python3 scripts/install-optional-bundle.py --target /path/to/consumer --bundle forge --bundle github
```

Repeat `--bundle` for each bundle. Pass `--upstream` and `--commit` to
install from a specific clone and commit; `--commit` defaults to `HEAD`
in the clone that holds `scripts/install-optional-bundle.py`. The helper
is not installed into your `.agents/` tree. Later updates to a recorded
bundle still go through the `sync-agents` skill.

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

## Layout

| Path        | Role                                                                  |
| ----------- | --------------------------------------------------------------------- |
| `agents/`   | The payload — the core product                                        |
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
