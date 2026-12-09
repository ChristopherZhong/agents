# Changelog

Notable changes to the payload. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

This project does not use semantic versions. Consumers pin a commit; see
`docs/adr/0004-commit-pinned-sync.md`. Dated snapshots are the consumable
stable points. Each snapshot records the payload commit and tree to pin.

## Unreleased

### Added

- Validator tests under `tests/` that exercise the validator on temporary
  fixture trees and temporary git repositories. CI runs them on pushes to
  `main` and pull requests targeting `main`.

### Changed

- The validator reports malformed config and frontmatter lines as errors. It
  requires `optional.bundles` to be sorted and known, and requires a recorded
  `forge` bundle to record with exactly one provider bundle. It reports
  missing `.agents/` references and missing agent `scope`, `inputs`, and
  `outputs` frontmatter as errors.
- `docs/api-gateway-comparison.md` moved to
  `docs/history/api-gateway-comparison.md` with a historical header. The
  document is a dated analysis of one named consumer repository. Its durable
  implementation outcomes are recorded in ADR 0013 through ADR 0019. The
  archive is indexed in `docs/history/README.md`.
- CI now validates on Ubuntu and macOS with Python 3.10 through 3.13 and
  records portability evidence in `docs/support-matrix.md`.
- Payload text no longer assumes this repository's decoupled self-sync
  workflow or the presence of `QUESTIONS.md`/`SUGGESTIONS.md`. `sync-agents`,
  `agent-behavior`, `validate-ai-assets`, and the validator comments state
  the generic recorded-tree rule, the question-resolution workflow
  operates only on files that exist, and the `sync-agents` candidate
  enumeration uses `git ls-tree -r` (`--recursive` is not a valid option).

### Deprecated

### Removed

### Fixed

## Snapshot 2026-12-09

Snapshot cut at base commit `4cb2031` on `main`. Payload commit
`fe345daf0e7d79f94efbde2806e67996a8973740` and payload tree
`5025a6937dad3217e160fe0419d6d97fd89155ae`, as recorded in
`.agents/config.yaml`.

### Added

- Initial payload: 5 rules, 11 skills, 9 prompts, 5 agents, and
  `scripts/validate.py`.
- Documentation standards: `references/ears.reference.md`,
  `references/asd-ste100.reference.md`, `review-ears`, `review-ste100`,
  reviewer agents, and prompts.
- Specification authoring: `create-prd`, `create-edd`, and `create-adr` skills
  with templates, prompts, and agents.
- `review-skill` skill, prompt, and `skill-reviewer` agent.
- Work-state convention: `work-state` rule,
  `references/work-state.reference.md`,
  `references/context-format.reference.md`, `maintain-work-state` skill,
  prompt, and `work-state-maintainer` agent.
- Generic worktree workflow: `create-worktree` skill, prompt, and
  `worktree-creator` agent.
- `references/` as a payload directory, with a validator structure check.
- `sync-agents` skill and `agents-maintainer` agent.
- Governance: `CONTRIBUTING.md`, `SECURITY.md`, `docs/adr/`, support matrix,
  and non-goals.
- ADR 0014 records the work-state layers and the promotion path.
- Validator detects a stale self-sync copy in payload mode.
- Optional bundle directory `optional/` as a root sibling of `agents/`. It is
  not synced and is exempt from payload genericity.
- Jira optional bundle: `jira-specialist`, `verify-jira-auth`,
  `create-jira-issue`, `enrich-jira-issue`, `review-jira-issue`,
  `triage-jira-issue`, a conventions reference, and prompts.
- GitLab optional bundle: a provider reference for `glab`, GitLab MCP, merge
  requests, discussions, inline comments, and pipelines.
- GitHub optional bundle: a provider reference for `gh`, GitHub MCP, pull
  requests, review threads, inline comments, and checks.
- Forge optional bundle: provider-neutral change-request workflow,
  `forge-specialist`, verify, create, update, and review skills, templates,
  conventions, a provider contract, and prompts.
- Database optional bundle: `schema-architect`, `plan-schema-change`, a
  database conventions reference, a schema change plan template, and a prompt.
- ADR 0015 records the optional bundle boundary.
- ADR 0016 records the database bundle and keeps framework scaffolding
  consumer-owned.
- ADR 0017 records the bundle-first optional layout and the forge split.
- ADR 0018 records optional bundle tracking in `.agents/config.yaml`.
- Group A is the Jira, GitLab, and forge bundles. Group C keeps `snyk-renovate`
  dependency-update triage out for now.
- AI asset reviews: six focused semantic checks, a combined review workflow,
  and a dedicated reviewer agent and prompt.
- `orchestration` rule as routing guidance for requests that span more than one
  skill or agent. It adds no runtime, mode contract, or flow runner.
- GitHub Actions validates AI assets on pushes to `main` and pull requests
  targeting `main`.
- `sync-agents` summary and upstream handoff templates in the sync skill
  directory, for a plain-language end-of-sync report and for handing sync
  findings back upstream.

### Changed

- The validator treats each `optional/` bundle as an asset root and scans it for
  layout, naming, frontmatter, lists, references, and secrets, but skips
  genericity and self-sync.
- Optional bundles now live in `optional/<bundle>/` directories with a bundle
  `README.md` and a top-level index.
- The GitLab change-request workflow splits into a provider-neutral `forge`
  bundle and a thin `gitlab` provider reference.
- `sync-agents` records both the payload commit and the payload tree. It uses
  the commit when it names the recorded tree and falls back to the tree after a
  rebase merge rewrites the commit.
- `sync-agents` states that `optional/` is not installed automatically and
  describes the bundle layout.
- `sync-agents` records installed optional bundles and a shared `optional/`
  tree in `.agents/config.yaml`. Later syncs update recorded bundles only under
  the same classification, merge, and ambiguity rules as the payload.
- The validator checks the shape of the optional tracking record when it is
  present and tolerates its absence.
- Payload and self-sync changes are decoupled in this repository. A payload
  pull request does not update the installed copy; the follow-up self-sync
  records only a payload commit already on `main`. The installed copy matches
  the recorded payload tree, so stale and missing copies remain errors.
- The validator proves in payload mode that `agents.tree` and
  `optional.tree` come from `agents.commit`. CI adds a reachable-from-`main`
  ancestry check with the follow-up self-sync.
- `sync-agents` guards merges with a completeness check (now Step 8, with
  later steps renumbered) and states that the validator checks layout only,
  so a pass does not prove merge completeness.
- `CONTRIBUTING.md`, `README.md`, and the naming rule document the bundle-first
  optional layout.

- `markdown.rule.md` now points at the canonical standards instead of repeating
  them.
- `conduct-interview` now supports specification review, repository grounding,
  agreed-text recast, and durable decisions.
- `git-workflow.rule.md` now routes worktree work to the `create-worktree`
  skill. It keeps task work in worktrees and the primary checkout on the
  default branch.
- `create-worktree` resolves configurable worktree locations, uses a global
  default when no setting exists, and supports issue-associated or
  description-only branch names.
- AGENTS and README now document the context, plan, and session layers.
- Prompt references now use the `.prompt.md` suffix everywhere.
- Agent and skill names now match their directories.
- Shell command examples no longer contain repository-specific commands.
- Core asset conventions are tightened: prompts use one structure with no
  frontmatter, agent frontmatter uses `scope`, `inputs`, and `outputs`, the
  naming rule adds the `-author` actor, and `rename-files`, `review-skill`,
  `sync-docs`, and `validate-ai-assets` are clarified.

### Deprecated

### Removed

- `mode` from frontmatter. Three-way merge provides create-once semantics.

### Fixed

- A merge conflict no longer leaves conflict markers in the consumer's file.
- A rename removes the source directory when the move leaves it empty.
- The recorded commit advances only when the payload changes, so a sync commit
  can no longer invalidate the commit it just recorded.
- This repository's self-sync no longer records a pre-merge payload commit.
  It runs from updated `main` and records a payload commit already on `main`.
- The sync skill states where the upstream URL comes from on a first run, skips
  the base check when there is no base, and defines the candidate path set as
  the union of payload and on-disk paths.
- Second core review fixes: `rename-files` refuses a dirty tree, creates
  destination parents, stages only affected paths, and replaces references with
  word boundaries; `sync-agents` aligns its safety contract with its workflow
  and stages without committing; `review-ai-assets` uses resolvable references;
  `agent-behavior` no longer calls the self-synced tree canonical in the
  harness; and `create-worktree` uses the valid `-b` flag.
- The self-sync pointer now records a payload commit reachable from `main`.
- The self-sync base remains usable after a rebase merge because
  `.agents/config.yaml` now keeps a payload tree hash.
