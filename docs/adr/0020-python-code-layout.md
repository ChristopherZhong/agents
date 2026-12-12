# 0020 — Python code layout and test placement

**Status:** Accepted · 2026-12-09

## Context

Python code lived in four places with no stated rule: the shipped payload
(`agents/scripts/`, skill directories), a root `scripts/` directory, a root
`tools/` directory, and inline heredocs inside workflow files. Only the
validator had tests, in one flat `tests/` directory. A flat test directory
does not scale: as Python files appear in more places, a test's target is
recoverable only from its file name. Inline workflow Python had no tests at
all and duplicated the same config parser three times across two workflows.

## Decision

Organize Python by ownership. A file's home states who receives it and who
maintains it. There are three homes:

1. `agents/scripts/` holds shipped shared code. The path is fixed by the
   install mirror: consumers receive it at `.agents/scripts/` (ADR 0011,
   ADR 0012).
1. `agents/skills/<skill>/` holds shipped skill-owned helpers. A helper
   travels with its skill into the consumer's `.agents/skills/` tree. The
   optional-bundle manager is such a helper: its skill fetches the
   upstream recorded in the consumer's config automatically, so consumers
   never clone this repository by hand to run it. Its `remove` subcommand
   deletes only files byte-identical to the recorded snapshot and never a
   path the core payload or a remaining bundle also provides. Installs
   auto-include manifest dependencies; removals refuse while a remaining
   bundle depends on the removed one. Install and remove are one skill
   with two subcommands because they share the manifest, dependency,
   configuration, and fetch infrastructure; keeping that infrastructure in
   two copies would let the two directions drift.
1. `tools/` holds checkout-only code: Python that runs from a clone of this
   repository and is never installed into a consumer's `.agents/` tree.
   Workflow glue lives in `tools/ci/`. There is no root `scripts/`
   directory.

Workflow files contain no inline Python. A workflow calls a script under
`tools/ci/`; a workflow data template, such as the self-sync issue body,
lives beside its renderer.

Tests follow the code they test:

- Checkout-only code is tested by a co-located `test_<name>.py` in the same
  directory.
- Shipped payload code is tested from the mirrored path
  `tests/agents/<path>/test_<name>.py`. The mirror keeps the association
  mechanical while keeping the test out of the payload.

## Consequences

- Every Python file has one predictable test location, and CI discovery
  stays two commands: `tests/` for shipped code, `tools/` for
  checkout-only code.
- A consumer who modifies a shipped script does not receive the upstream
  test suite. That is deliberate. Sync divergence is per hunk: a clean
  three-way merge keeps the consumer's differing lines and applies upstream
  changes elsewhere. The consumer tests only the behavior it changed, in a
  test file beside the installed copy in its own repository. Sync classifies
  that file as repository-owned and never touches it. Only an `exclude`
  entry gives up upstream updates for the whole file; that is an explicit
  choice, not a consequence of a one-line edit.
- New Python files must pick a home by the three rules above before they
  are added. A file that fits none of them does not belong in the
  repository yet.

## Alternatives rejected

- **Physical co-location inside the payload.** A `test_validate.py` beside
  the shipped validator would ship to every consumer. It would also fail
  the validator's genericity scan, because test fixtures contain the
  forbidden terms by design. Exempting test files from the scan would
  weaken a check that exists to keep the payload generic.
- **One flat `tests/` directory.** Association by file name only. It breaks
  down as soon as two directories hold same-named modules, and it already
  forced `test_validate.py` to encode its target's path by hand.
- **Keep root `scripts/` and root `tools/` side by side.** The split had no
  rule: both held only Python, and new contributors could not predict where
  the next file belonged.
