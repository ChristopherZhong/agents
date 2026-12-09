# Contributing

## What the product is

`agents/` is the core product. `optional/` holds opt-in bundles for a named
platform, stack, or provider. Everything else — `README.md`, `docs/`, `/.agents/`,
`/AGENTS.md` — supports them.

A change that does not affect `agents/` or `optional/` does not reach consumers.

## Rules that cannot be broken

### No repository-specific text

Nothing under `agents/` may name a repository, host, organization, product,
technology stack, or directory belonging to one consumer. Write "this
repository", not a name.

`optional/` may name a platform or a stack because the consumer opts in
explicitly. It still must not name a consumer's repository, host, organization,
product, or project key. Write "the project key", not a value.

The validator fails on a denylist for `agents/`. A passing run is necessary, not
sufficient. Review the diff for anything a consumer would find irrelevant.

### One file per rule

Each rule lives in exactly one file under `agents/rules/`. Do not split a rule
across files and do not duplicate it in `AGENTS.md`.

### References use real paths

Skill and agent files reference prompts as `.agents/prompts/<name>.prompt.md`.
The validator checks that referenced paths exist.

### Naming

Follow `.agents/rules/naming-conventions.rule.md`:

- Skills: `<verb>-<noun>`
- Agents: `<workflow>-<actor>.agent.md`
- Prompts: `<descriptive-name>.prompt.md`
- Rules: `<topic>.rule.md`
- Reference documents: `<topic>.reference.md` under `agents/references/`

The same patterns apply under `optional/<bundle>/`. An optional asset keeps its
bundle-relative path when a consumer copies the bundle's asset directories into
`.agents/`.

### No declared state

Do not add a `mode` field, an id, or any other state marker to frontmatter. A
file's state is derived from presence at the recorded commit, at HEAD, and on
disk. The validator rejects `mode`.

## Adding or changing an asset

For a core asset:

1. Edit or add files under `agents/`.
1. Run `python3 .agents/scripts/validate.py --strict`.
1. Commit only the payload change in a payload pull request. Do not update
   `/.agents/` or `/AGENTS.md` in that pull request.
1. Merge the payload pull request into `main`.
1. From a new branch based on updated `main`, run the `sync-agents` skill to
   refresh `/.agents/` and `/AGENTS.md`. The self-sync records a payload commit
   that is already on `main`.
1. Open and merge a separate self-sync pull request.

For an optional bundle:

1. Edit or add files under `optional/<bundle>/`.
1. Keep the bundle self-contained. A core asset must not reference it. A neutral
   bundle must not name a provider; a provider bundle supplies a reference.
1. Add or update `optional/<bundle>/README.md` and the index in
   `optional/README.md`.
1. Run `python3 .agents/scripts/validate.py --strict`. The validator checks each
   bundle for layout, naming, frontmatter, and references, but skips genericity.
1. Do not self-sync it in this repository. Optional assets are copied and
   recorded by the consumer; later consumer syncs update recorded bundles.
1. Commit the bundle: `feat: add <platform> optional bundle`.

Steps 3-6 for a core asset are deliberately separate. The payload lands first;
the follow-up self-sync records only a payload commit already on `main`. See
`docs/adr/0004-commit-pinned-sync.md` and
`docs/adr/0019-decoupled-self-sync.md`.

## Deprecating an asset

Removing a file from `agents/` prompts every consumer to delete or exclude it.
Warn first:

1. Add a `Deprecated` entry to `CHANGELOG.md` naming the asset and the reason.
1. Keep the asset for at least one subsequent merge to `main`.
1. Remove it and add a `Removed` entry.

Never remove an asset and add its replacement in the same merge unless the
replacement has an identical purpose and the changelog says so.

## Commit messages

Conventional Commits. See `.agents/rules/git-workflow.rule.md`.

## Review

Do not merge a payload change without running the validator. Run the separate
self-sync from updated `main` after the payload lands. The installed copy
matches the payload tree recorded in `.agents/config.yaml`; the follow-up
self-sync advances that record. A missing or stale self-synced copy is an
error.

GitHub Actions also runs the strict validator on pushes to `main` and pull
requests targeting `main`.
