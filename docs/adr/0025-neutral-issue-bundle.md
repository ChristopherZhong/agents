# 0025 — A neutral issue bundle for issue management

**Status:** Accepted · 2026-12-22

## Context

ADR 0017 split change-request work into the provider-neutral `forge` bundle
plus a provider bundle. Issue work never got the same split: the `jira` bundle
owns both the workflow (specialist, create, enrich, triage, review, prompts)
and the Jira provider details (MCP auth, ADF gaps, field discovery, JQL).

Source control and issue management are separate choices. A repository can use
GitHub for code and Jira for issues, or GitHub for both. With issue skills tied
to Jira, a GitHub or GitLab consumer cannot reuse the workflow without Jira.

## Decision

1. A new provider-neutral `issues` bundle owns the issue workflow: an issue
   specialist, shared conventions, a provider contract, and the
   `verify-issue-auth`, `create-issue`, `enrich-issue`, `triage-issue`, and
   `review-issue` skills with their prompts.
1. The `jira` bundle becomes provider only: one `jira.reference.md` and a
   README. The manifest gives it a hard dependency on `issues`.
1. The `github` and `gitlab` bundles keep their existing `forge` dependency
   and do not install `issues`. Extending their provider references to issue
   commands is deferred.
1. A provider is optional, as in ADR 0021. `issues` installs alone and reads
   the provider reference from `.agents/context/issues.md` when one exists.

## Consequences

- A consumer records issue provider values in `.agents/context/issues.md`.
  When one provider serves both workflows, it copies the shared values from
  `.agents/context/forge.md`.
- Installing `jira` also installs `issues`. Removing `issues` requires
  removing `jira` in the same run, like the existing forge/provider pairing.
- A consumer with `jira` recorded must add `issues` in the same run that
  advances the optional tree, because the helper refuses a partial re-install
  at a new tree.
- The validator's known bundle set gains `issues`.
- The installed copies under `.agents/` arrive through a self-sync pull
  request, not a hand edit.

## Alternatives rejected

- **Fold issues into `forge`:** Change requests and issue management have
  different provider commands, skills, and profiles. One bundle would grow
  without a shared workflow.
- **Keep `jira` self-contained:** The current state. It ties the workflow to
  one provider and blocks reuse.
- **Make `github` and `gitlab` install `issues`:** It forces issue management
  on a repository that uses the provider for source control only, and it
  recreates the coupling this decision removes.
- **Split providers into dotted sub-bundles with a virtual umbrella:** It needs
  wildcard expansion in the helper, self-contained provider references, and a
  migration for the recorded provider name. Deferred until the bundle family
  grows.
