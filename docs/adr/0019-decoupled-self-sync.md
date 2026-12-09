# 0019 — Decoupled payload and self-sync pull requests

**Status:** Accepted · 2026-12-09

## Context

This repository previously landed a payload commit and its self-sync commit in
the same pull request. The self-sync recorded the payload commit before that
commit reached `main`. A rebase merge then rewrote the payload commit, leaving
`.agents/config.yaml` pointing at a commit that was not an ancestor of `main`.
The payload tree fallback kept sync usable, but the recorded commit was not
truthful for the self-synced copy.

## Decision

Land payload changes and self-syncs in separate pull requests:

1. A payload pull request changes `agents/`, `optional/`, and supporting
   documentation. It does not update `/.agents/` or `/AGENTS.md`.
1. Merge the payload pull request into `main`.
1. Create a follow-up branch from updated `main`.
1. Run `sync-agents` there and record the payload commit that is already on
   `main`.
1. Merge the self-sync pull request.

Between the payload merge and the self-sync merge, the installed copy matches
the payload tree recorded in `.agents/config.yaml`, which lags the payload on
disk. The validator compares the installed copy against that recorded tree,
so a stale or missing copy is an error at every point. The follow-up
self-sync advances the recorded tree to the payload that reached `main`.

This repository-specific workflow does not change generic consumer sync. A
consumer still records the upstream `HEAD` resolved during its own sync.

## Consequences

- The self-sync pointer in this repository names a commit reachable from
  `main`. CI adds an ancestry step with the follow-up self-sync, separately
  from the file-based validator.
- A payload merge can leave the installed copy behind the payload on disk, but
  it still matches the recorded tree, so validation stays green.
- The payload tree fallback remains necessary for consumer repositories whose
  recorded commit becomes unreachable after a rebase.
- Maintainers must create the follow-up self-sync pull request after every
  payload merge that changes `agents/` or the installed `AGENTS.md` source.
- The worked failure and verification are recorded in
  `docs/sync-cases.md` under “A same-PR self-sync recorded a commit that
  rebase merge rewrote.”

## Alternatives rejected

- **Correct the pointer during the rebase merge:** Keeps one pull request, but
  makes the merge step edit generated state and obscures the payload commit.
- **Leave the tree fallback as the only safeguard:** Preserves the two-commit
  workflow, but allows the self-sync commit to name a commit not on `main`.
- **Separate optional-only state commits:** Splits one upstream snapshot into
  multiple records and permits core and optional state to skew.
