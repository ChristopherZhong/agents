# 0018 — Optional bundle tracking in config

**Status:** Accepted · 2026-12-09

## Context

`sync-agents` installs only the payload in `agents/`. A consumer copied an
optional bundle into `.agents/` by hand, and nothing recorded the opt-in or the
upstream version. Later syncs classified the bundle's files as repository-owned
and ignored them, so an installed bundle silently went stale and a later manual
recopy had no base for a three-way merge.

## Decision

Record the opt-in and the base version in `.agents/config.yaml`:

```yaml
optional:
  bundles: [<bundle>, ...]
  tree: <tree of optional/ at the recorded commit>
```

- The record is tied to the core pin. `optional.tree` is the `optional/` root
  tree at `agents.commit`. It is a fallback for when a rebase merge rewrites
  the commit, the same reason the payload records both `commit` and `tree`.
- Presence of a bundle in `bundles` is the opt-in. Sync updates recorded
  bundles only, under the same classification and merge rules as the payload.
  Unrecorded bundles are never installed automatically.
- One shared snapshot: core and every recorded bundle move together in one
  sync run. `forge` and its provider cannot skew.

## Consequences

- An installed bundle keeps a base for three-way merge and rename detection.
- Between syncs, a manual copy of a newer bundle makes the record approximate
  for that bundle. Sync then asks on ambiguous differences; it never overwrites
  silently.
- The validator checks the `optional:` section shape when it exists and
  tolerates its absence.

## Alternatives rejected

- **Per-bundle trees:** Permits bundles from different snapshots and lets
  `forge` skew from its provider. Only justified by independent bundle
  lifecycles, which this project does not offer.
- **Core commit alone:** `agents.tree` covers `agents/` only, so after a rebase
  merge optional would lose its base. The shared `optional.tree` prevents that.
- **Infer from files on disk or from context:** No base version, so every later
  update degrades to a per-file collision.
- **A separate manifest file:** A second state file that sync must load and
  preserve. `config.yaml` is already the canonical sync state.
