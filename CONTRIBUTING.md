# Contributing

## What the product is

`agents/` is the core product. `optional/` holds opt-in bundles for a named
platform, stack, or provider. Everything else — `README.md`, `docs/`, `/.agents/`,
`/AGENTS.md` — supports them.

A change that does not affect `agents/` or `optional/` does not reach consumers.

## Prerequisites

- `git`
- Python 3.11 or newer for the validator. The validator uses the standard library only.
- Bun for the Markdown linter. Run `bun install` to install the pinned tools and the Husky pre-commit hook. The hook runs Prettier and markdownlint on staged files.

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

### Python code layout and tests

Python lives in three places, by ownership (see
`docs/adr/0020-python-code-layout.md`):

- `agents/scripts/` — shipped shared code; consumers install it to
  `.agents/scripts/`.
- `agents/skills/<skill>/` — shipped helpers that travel with their skill
  (the optional-bundle manager lives with its skill).
- `tools/` — checkout-only code that runs from a clone of this repository
  and never installs into a consumer tree. Workflow glue lives in
  `tools/ci/`. There is no root `scripts/` directory.

Workflow files contain no inline Python. Call a script under `tools/ci/`
instead, and keep its data template beside the script.

Place each test by the same rule:

- Code under `tools/` is tested by a co-located `test_<name>.py` in the
  same directory.
- Shipped code under `agents/` is tested from the mirrored path
  `tests/agents/<path>/test_<name>.py`, so the test does not ship inside
  the payload.

Run both suites from the repository root:

```bash
python3 -m unittest discover --start-directory tests --verbose
python3 -m unittest discover --start-directory tools --verbose
```

Workflow files contain no inline Python. Workflow glue lives in
`tools/ci/` with a co-located test. A machine-substituted workflow template
is a `<name>.template.md` file beside its renderer (see the Templates
section in `.agents/rules/markdown.rule.md`). The renderer fails closed: a
leftover `$NAME` token with a required name stops the run instead of
posting a half-rendered body.

## Adding or changing an asset

For a core asset:

1. Edit or add files under `agents/`.
1. Run `python3 .agents/scripts/validate.py --strict`.
1. Run `bun run markdownlint-cli2 "**/*.md"`.
1. Commit only the payload change in a payload pull request. Do not update
   `/.agents/` or `/AGENTS.md` in that pull request.
1. Merge the payload pull request into `main`.
1. Find the open follow-up issue titled
   `Self-sync needed: record payload <first-12-of-payload-commit>`. Start the
   self-sync from that issue. Do not start from the merged commit alone. If
   no such issue exists, stop. Wait for the workflow to open it, or dispatch
   the workflow from `main`.
1. From a new branch based on updated `main`, run the `sync-agents` skill to
   refresh `/.agents/` and `/AGENTS.md`. The self-sync records a payload commit
   that is already on `main`.
1. Open and merge a separate self-sync pull request. Put
   `Closes #<follow-up-issue-number>` in the pull request body. The pull
   request addresses the issue. The merge closes the issue. Do not close the
   issue by hand before the merge.

For an optional bundle:

1. Edit or add files under `optional/<bundle>/`.
1. Keep the bundle self-contained. A core asset must not reference it. A neutral
   bundle must not name a provider; a provider bundle supplies a reference.
1. Add or update `optional/<bundle>/README.md` and any dependency edge in
   `optional/bundles.json`. The bundle list comes from the directory tree.
1. Run `python3 .agents/scripts/validate.py --strict`. The validator checks each
   bundle for layout, naming, frontmatter, and references, but skips genericity.
1. Do not self-sync it in this repository. Optional assets are copied and
   recorded by the consumer; later consumer syncs update recorded bundles.
1. Commit the bundle: `feat: add <platform> optional bundle`.

Steps 3-6 for a core asset are deliberately separate. The payload lands first;
the follow-up self-sync records only a payload commit already on `main`. See
`docs/adr/0004-commit-pinned-sync.md` and
`docs/adr/0019-decoupled-self-sync.md`.

### Adding a linting adapter

`linting/` holds the templates sync installs at a consumer's root
(ADR 0024). Version one supports GitHub Actions, Bun, and Husky. To
support another CI platform, package manager, or hook system:

1. Add the template file under `linting/` at its installed path
   (for example `linting/.github/workflows/agents-lint.yml`). Keep
   the genericity rule: no repository-specific text.
1. Add the root counterpart when the template mirrors a file this
   repository carries, byte-identical where the validator checks
   parity (`prettier.config.ts`, `lint-staged.config.ts`,
   `.husky/pre-commit`, devDependencies, markdownlint rules,
   `.prettierignore` lines).
1. Extend every supported-set list together: the detection and file
   sets in `agents/skills/sync-agents/SKILL.md`, the `LINTING_CI_VALUES`
   and `LINTING_PM_VALUES` enums in `agents/scripts/validate.py`, and
   the install table in `README.md`.
1. Add validator tests for the new enum value and the parity rule.
1. Run `python3 agents/scripts/validate.py --strict` and both test
   suites.
1. Land the change through the same payload-first, self-sync-second
   sequence above. The self-sync records the new `linting` tree.

### Self-sync follow-up automation

`.github/workflows/self-sync.yml` is specific to this repository. It ships
nowhere: the payload under `agents/` has no `.github/` directory.

The workflow triggers on a push to `main` that touches `agents/` or
`linting/`, and on
manual dispatch from `main`. It compares the payload tree recorded in
`.agents/config.yaml` with the payload tree at `HEAD`. When the recorded
tree lags, it opens one follow-up issue. The issue names the payload
commit already on `main`, the recorded tree, and the exact manual steps
and checklist for Steps 3-6 in this file.

The workflow does not run `sync-agents`, open the self-sync pull request,
or merge anything. `sync-agents` Step 6 needs a human to classify each
difference, and Step 8 checks merge completeness by hand. `SECURITY.md`
keeps sync write-only: no job executes fetched content. ADR 0019 keeps a
human review between the payload merge and the self-sync merge. The
workflow therefore holds only `contents: read` and `issues: write`: no
contents write permission and no pull-requests permission.

A maintainer starts from the follow-up issue and follows its checklist:
create the follow-up branch from updated `main`, run `sync-agents`, run the
validator, stage only the sync paths, and open the separate self-sync pull
request. The pull request body contains `Closes #<issue-number>`. The merge
then closes the issue. Do not create the branch or the pull request before
you find the issue.

## Deprecating an asset

Removing a file from `agents/` prompts every consumer to delete or exclude it.
Warn first:

1. Add a `Deprecated` entry to `CHANGELOG.md` naming the asset and the reason.
1. Keep the asset for at least one subsequent merge to `main`, and
   preferably through the next dated snapshot after the deprecation.
1. Remove it and add a `Removed` entry.

Never remove an asset and add its replacement in the same merge unless the
replacement has an identical purpose and the changelog says so.

## Dated snapshots

This project does not use semantic versions, version numbers, or a
release process. Consumers pin a payload commit and tree; see
`docs/adr/0004-commit-pinned-sync.md`. A dated snapshot is a stable
point in `CHANGELOG.md`. A consumer can pin the commit and tree that a
snapshot records.

Cut a snapshot when `main` is a stable point for consumers. Cut a
snapshot when `Unreleased` holds enough notable payload changes that a
consumer cannot review the changes against a stable point. Do not cut a
snapshot for each merge.

A snapshot contains the notable payload changes since the previous
snapshot. Write each change under `Added`, `Changed`, `Deprecated`,
`Removed`, or `Fixed` in `Unreleased` before you cut the snapshot. The
snapshot records the payload commit and tree for the `agents/` payload
at that point. Record optional bundle changes in the snapshot when a
bundle change affects a consumer that installed the bundle.

To cut a snapshot:

1. Run `python3 .agents/scripts/validate.py --strict` on `main`.
1. Move each entry from `Unreleased` to a new `## Snapshot YYYY-MM-DD`
   section. Use the date on which you cut the snapshot. Keep the
   `Added`, `Changed`, `Deprecated`, `Removed`, and `Fixed` grouping.
1. Leave an empty `Unreleased` section on top. Keep the five headings
   under `Unreleased`.
1. Record the payload commit and payload tree in the snapshot section.
   Use the full commit SHA. Use the `agents/` tree for that commit, for
   example `git rev-parse <commit>:agents`. When `.agents/config.yaml`
   names that commit, you can use `agents.commit` and `agents.tree`
   from that file.
1. Optionally tag the snapshot as `snapshot-YYYY-MM-DD`. A maintainer
   creates the tag at release time, after the snapshot merge. Do not
   create the tag in the pull request that cuts the snapshot. The tag
   is a bookmark only. The tag is not a semantic version. The recorded
   commit and tree remain the pin.
1. Open a pull request with only the `CHANGELOG.md` change for the
   snapshot cut. Merge the pull request into `main`.

Consumers diff snapshots in two ways:

1. Read the snapshot sections in `CHANGELOG.md`. The later snapshot
   lists the notable changes since the earlier snapshot.
1. Run `git diff <old-commit> <new-commit> -- agents/` to review the
   payload files. Run `git log --oneline <old-commit>..<new-commit>`
   to review the commits between the snapshots. Substitute the payload
   commit that each snapshot records for `<old-commit>` and
   `<new-commit>`.

Consumers pin a snapshot by recording its payload commit and tree in
`.agents/config.yaml`, as ADR 0004 defines. Commit pinning does not
change.

## Commit messages

Conventional Commits. See `.agents/rules/git-workflow.rule.md`.

## Review

Do not merge a payload change without running the validator. Run the separate
self-sync from updated `main` after the payload lands. The installed copy
matches the payload tree recorded in `.agents/config.yaml`; the follow-up
self-sync advances that record. A missing or stale self-synced copy is an
error.

GitHub Actions also runs the strict validator on pushes to `main` and pull
requests targeting `main`. The CI matrix is configured for `ubuntu-latest` and
`macos-latest` with Python 3.11 to 3.15. See `docs/support-matrix.md` for the
evidence status and the Windows scope (Git Bash or WSL).
