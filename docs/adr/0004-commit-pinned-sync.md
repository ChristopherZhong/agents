# 0004 — Commit-pinned, versionless sync

**Status:** Accepted · 2026-11-22

## Context

A file cannot contain the hash of the commit that contains it. Semantic versions
require tags, a release process, and an immutable-tag policy.

## Decision

There are no versions and no tags. A consumer records the upstream commit it
last synced from in `.agents/config.yaml`. Update detection compares that commit
to upstream HEAD.

## Consequences

- No release ceremony, no tag immutability governance, no stamping.
- "What changed" is answered by `git log <commit>..HEAD`.
- A broken upstream HEAD reaches consumers immediately; upstream must stay green.

## Alternatives rejected

Semantic versions with tags. A two-commit stamp-then-tag dance.

## Addendum — 2026-12-05

The config also records the payload tree hash in `agents.tree`. The sync uses
`agents.commit` when it names the recorded tree, and falls back to `agents.tree`
otherwise. A rebase merge rewrites the commit but not the tree, so the recorded
base stays usable after a rebase merge.

## Addendum — 2026-12-09

This repository now lands payload and self-sync changes in separate pull
requests. A self-sync records only a payload commit already on `main`. See ADR 0019. The generic consumer sync contract above is unchanged.
