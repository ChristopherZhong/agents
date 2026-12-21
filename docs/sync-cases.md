# Sync Case Evidence

Every branch of the classification table was executed against fixtures, not
just reasoned about. This page records what ran and what it produced. The
committed harness under `tests/` now reproduces each case.

The sync procedure is prose, so it cannot be unit-tested directly. What can be
tested is whether the commands it prescribes do what it claims. The tests run
those commands against scratch repositories and assert the result.

## Fixture

A scratch upstream repository and a scratch consumer repository, both real git
repositories.

| Role               | Contents                                                       |
| ------------------ | -------------------------------------------------------------- |
| Upstream, commit A | Eight payload files: `AGENTS.md`, six rules, one skill         |
| Upstream, commit B | Adds two rules, deletes one, modifies three, renames one skill |
| Consumer           | Synced from A, with deliberate local divergence                |
| `config.yaml`      | `commit: A`, `tree: T`, `exclude: [rules/excluded.rule.md]`    |

The consumer diverges in five ways: an edit to a file upstream also edits, a
conflicting edit to a different file, a local file at a path upstream adds, a
deleted file upstream still has, and an excluded path upstream modifies.

## Results

| #   | Case                                  | Expected       | Observed                                   |
| --- | ------------------------------------- | -------------- | ------------------------------------------ |
| 3   | New upstream file                     | create         | created                                    |
| 5   | Collision                             | ask            | ask — collision                            |
| 7   | Removed upstream                      | ask            | ask — delete or exclude                    |
| 8   | Deleted locally                       | ask            | ask — restore or exclude                   |
| 9   | Unchanged both sides                  | no-op          | no-op, twice                               |
| 12  | Both changed, no overlap              | merge          | merged clean, both edits present           |
| 12  | Both changed, overlap                 | ask            | conflict, local file untouched             |
| —   | Rename upstream                       | move and merge | `R073` detected, moved, merged clean       |
| —   | Excluded path                         | silent         | untouched and never reported               |
| —   | Recorded commit missing, tree present | use tree       | base resolved from tree; payload unchanged |

The original run recorded 14 of 14 assertions passed. The committed harness
reproduces these cases; see `## Reproducing` below.

## What the fixtures caught

### A rebase merge broke the recorded commit

A rebase merge rewrites the payload commit but not its tree. The consumer
records both in `.agents/config.yaml`. If the sync trusted the commit alone, the
base would be missing after a rebase merge.

Fixed: the sync uses the commit only when it names the recorded tree, and falls
back to the tree otherwise. To verify, a payload commit was replayed onto a new
base, then cloned with only the replayed history. The recorded commit was
missing; the recorded tree was present. Base resolution selected the tree, and
the payload compared as unchanged.

### Conflict markers were written to the consumer's file

`git merge-file` rewrites its first argument. The skill said "stop without
writing" while passing the local file as that argument, so a conflict would have
left `<<<<<<<` markers in the consumer's tree — the exact opposite of the
promise.

Fixed: merge into a scratch copy, and move it over the local file only when the
exit status is 0.

### Renames left an empty directory

Moving the file carried the content to the new path but left the old directory
on disk. Git does not track empty directories, so nothing reported it.

Fixed: remove the source directory when the move leaves it empty.

### The recorded commit invalidated itself

Found separately, during the first real sync: a sync commit writes only
`.agents/`, which advances HEAD without changing the payload. Recording HEAD
unconditionally made every sync produce a config-only commit, forever.

Fixed: advance the recorded commit only when `git diff --quiet <old> <new> --
agents/` reports a difference.

### A same-PR self-sync recorded a commit that rebase merge rewrote

Found during the first decoupled self-sync: the old workflow committed the
payload and then immediately self-synced it in the same pull request. The
self-sync recorded the feature-branch payload commit. The rebase merge rewrote
that commit, so `main` ended with an installed copy whose recorded commit was
not reachable from `main`. The recorded payload tree still resolved, and a
fresh clone lacked the missing commit object while retaining the tree object.

Fixed: this repository now lands payload and self-sync in separate pull
requests. The payload pull request does not update `/.agents/` or
`/AGENTS.md`. After it merges, a follow-up branch from updated `main` runs
`sync-agents` and records a payload commit already on `main`. The installed
copy is compared with the recorded payload tree, so a stale or missing copy
remains an error while the copy lags the payload on disk. CI verifies that
the recorded commit is reachable from `main`.

This ordering problem is specific to self-sync, where the payload and its
installed copy live in the same repository. A consumer syncs from an
already-published upstream commit, so it does not need the two-pull-request
self-sync sequence. It still needs the payload-tree fallback if its recorded
commit later becomes unreachable.

See `docs/adr/0019-decoupled-self-sync.md`.

## Not covered

- Two upstream files colliding with each other after the mapping.
- A rename whose destination already exists locally.
- An excluded path that is also deleted locally.
- Interrupted writes.

These are listed so the gap is visible rather than implied to be tested.

## Reproducing

The harness is committed under `tests/`. It is repository-only test code
and does not ship in the `agents/` payload. Run it from the repository
root:

```bash
python3 tests/agents/skills/sync-agents/test_sync_cases.py
```

Or run it through `unittest` discovery:

```bash
python3 -m unittest discover --start-directory tests --pattern "test_*.py"
```

Each test creates a scratch upstream repository and a scratch consumer
repository in a temporary directory. It commits a base payload, advances
upstream with an add, a delete, a modify, and a rename, diverges the
consumer locally, and then runs the commands from
`.agents/skills/sync-agents/SKILL.md` against that pair. The tests use
only the Python standard library and `git`.

`tests/agents/skills/sync-agents/sync_classify.py` holds a deterministic prototype of the
deterministic parts of the procedure. It resolves the base tree, loads
`.agents/config.yaml` through the shipped validator's YAML subset
parser, emits one B/H/L action per path for the payload or for one
recorded optional bundle, detects renames, merges into a scratch copy as
Step 7 prescribes, and applies the Step 8 completeness heuristics to a
resolved merge. Every ambiguous outcome keeps an `ask-`
action for a human decision. The prototype is not a CLI and installs
nothing.

Placement is deliberate. ADR 0012 ships one validator,
`agents/scripts/validate.py`; a second shipped script would expand the
consumer surface. `docs/non-goals.md` defers a CLI. The root `tests/`
directory reaches no consumer, because `sync-agents` maps only
`agents/` and recorded optional bundles. The script
`tests/agents/skills/sync-agents/test_sync_cases.py` is executable.
