# 0021 — Forge needs no provider bundle

**Status:** Accepted · 2026-12-09

## Context

ADR 0017 required a consumer to install `forge/` plus one shipped provider
bundle, and the validator enforced exactly one recorded provider from a
hardcoded set (`github`, `gitlab`). That made the set of usable providers an
upstream decision: a consumer on Bitbucket, or any provider without a shipped
bundle, could not use forge at all until upstream shipped support.

The forge skills do not in fact require a recorded provider bundle. Review
has an explicit local git path for when no provider I/O is available. Create
and update read project values from the profile **or the user**, and stop
before provider writes when no commands are available. Verify-auth is the
only skill that always needs provider commands, and it already allows
skipping on the local path. A missing provider reference narrows the skills;
it does not break them.

## Decision

There is no forge/provider pairing invariant:

1. `forge` alone is a valid recorded set. No provider bundle and no profile
   are required to install or validate it.
1. A shipped provider bundle may be recorded with or without other provider
   bundles. The profile selects the active reference when several exist.
1. A consumer whose provider has no shipped bundle may bring its own
   provider: write a reference file covering the contract sections and point
   the profile `reference:` value at it. No bundle records that file.

Bundle dependencies from the manifest still resolve at install time:
installing `github` also installs `forge`. Removal still refuses to delete a
bundle that a remaining recorded bundle depends on. What disappears is only
the validity pairing: the validator shape-checks the recorded set (known,
sorted, tree present) and enforces no provider requirement in either
direction.

This supersedes the "forge plus one provider bundle" sentence in ADR 0017.
The provider-neutral split itself is unchanged.

## Consequences

- An unshipped provider needs no upstream release: forge alone, plus an
  optional consumer-written reference file.
- `forge` alone gives the full review skill on the local git path, body
  drafting for create and update, and provider writes only when commands
  come from a reference file or the user in session.
- A new shipped provider still needs a bundle and a manifest row. The
  installer needs no code change for it; it derives dependencies from the
  manifest.
- The validator no longer reads `.agents/context/forge.md`. Nothing in the
  recorded config can express a pairing error any more.

## Alternatives rejected

- **Keep exactly one shipped provider:** The rule being replaced. It blocks
  bring-your-own providers and forge-alone use for no functional gain; the
  skills already define their no-provider behavior.
- **Require a bring-your-own profile reference for forge alone:** Still puts
  a file-existence gate in front of a bundle whose review skill works
  without one. The profile stays optional setup, not an install invariant.
- **Auto-select a provider from the consumer's git remote:** Infers the
  platform from the host. It still requires a shipped bundle for that host,
  so it does not help an unshipped provider, and it guesses where the user
  can simply name the provider.
