# Plan: extract a neutral issue-management bundle

Issue: N/A. Design request from the maintainer.

## Problem

- `forge` owns the provider-neutral change-request workflow. `github` and
  `gitlab` supply provider commands for it.
- Issue work has no neutral owner. The `jira` bundle owns the workflow and the
  Jira provider at the same time.
- A repository can use GitHub for source control and Jira for issues. The
  current layout ties every issue skill to Jira.
- Source control and issue management are separate choices. Do not couple them.

## Requirements

EARS syntax. A provider is a system that supplies issue commands, such as
GitHub, GitLab, or Jira.

- FR-1: The optional index SHALL list an `issues` bundle whose "Install with"
  value is `a provider`.
- FR-2: The `issues` bundle SHALL own the provider-neutral issue workflow:
  specialist, conventions, provider contract, skills, and prompts.
- FR-3: The `jira` bundle SHALL contain only Jira provider content: one
  provider reference and a README.
- FR-4: WHEN a user installs `jira`, the helper SHALL also install `issues`.
- FR-5: The `github` and `gitlab` bundles SHALL NOT install `issues`
  automatically.
- FR-6: The neutral issue skills SHALL read provider commands from the
  provider reference named in the project profile.
- FR-7: The validator SHALL accept `issues` as a known optional bundle.

## Design

The split follows the forge pattern in ADR 0017 and ADR 0021: one neutral
bundle owns the workflow, and a provider bundle supplies commands,
terminology, and authorization.

### 1. New `optional/issues/` bundle

| Path                                              | Role                               |
| ------------------------------------------------- | ---------------------------------- |
| `agents/issue-specialist.agent.md`                | Provider I/O specialist            |
| `references/issue-conventions.reference.md`       | Shared workflow rules              |
| `references/issue-provider-contract.reference.md` | What a provider reference supplies |
| `skills/verify-issue-auth/`                       | Authorization check                |
| `skills/create-issue/`                            | Create an issue                    |
| `skills/enrich-issue/`                            | Expand an issue into a PRD or EDD  |
| `skills/triage-issue/`                            | Size and readiness                 |
| `skills/review-issue/`                            | Review judgment and I/O            |
| `prompts/`                                        | Short invocations for the skills   |

- `issue-conventions.reference.md` takes the provider-neutral content from
  `jira-conventions.reference.md`: project profile keys, authorization, label
  merge discipline, document types, readiness gate, issue keys in branches,
  and the related standards.
- `issue-provider-contract.reference.md` mirrors the forge contract. It lists
  the profile keys and the required provider sections: identity and project
  values; authorization through MCP and CLI; terminology for an issue, its
  key or number, comments, labels, and states; create, fetch, update, search,
  comment, and label commands; field metadata discovery; formatted-body
  support and converter gaps; duplicate detection; and MCP notes.
- The skills are renamed from the Jira skills: `create-issue`,
  `enrich-issue`, `triage-issue`, `review-issue`, and `verify-issue-auth`.
  Replace each Jira command with "the command from the provider reference".
- `issue-specialist.agent.md` is the neutral rewrite of
  `jira-specialist.agent.md`. It reads the provider reference from the
  project profile.

### 2. `optional/jira/` becomes provider only

- Rename `references/jira-conventions.reference.md` to
  `references/jira.reference.md`.
- Keep the Jira mechanics: site and cloud ID, Atlassian MCP resource
  discovery, the ADF converter gap table, field discovery from issue-type
  metadata, JQL, label replacement semantics, issue-type mapping, CLI limits,
  and authorization commands.
- Point to the neutral conventions and the provider contract instead of
  restating them.
- Delete the specialist, the skills, and the prompts. Update the README.

### 3. Provider references (deferred)

Do not change `optional/github/references/github.reference.md` or
`optional/gitlab/references/gitlab.reference.md` in this change. See
Deferred.

### 4. Project profile

The issue conventions define the keys for `.agents/context/issues.md`:

- `provider`, `reference`, `host`, `project`
- Issue type names
- Document labels (`PRD`, `EDD`) and the readiness label
- Any provider-specific field IDs

When the same provider serves forge and issues, copy the provider, reference,
host, and project values from `.agents/context/forge.md`. Do not guess a
value.

### 5. Index, helper, and validator

- `optional/README.md`:
  - Add `issues`: kind `Issue management`, install with `a provider`.
  - Change `jira` to kind `Provider`, install with `issues`.
  - Note in the `github` and `gitlab` rows that they serve change requests
    and issues.
- The helper needs no code change. The single `issues` dependency of `jira`
  fits the one-value manifest model.
- Add `issues` to `KNOWN_OPTIONAL_BUNDLES` in `agents/scripts/validate.py`.
- Update each bundle list: the `manage-optional-bundles` skill description,
  the test fixtures, and `ALL_BUNDLES` in the sync onboarding test.

### 6. Records and documentation

- Add ADR 0025: a neutral issue bundle, and the rejection of a hard coupling
  from `github` and `gitlab` to `issues`.
- Update the ADR index in `docs/adr/README.md`.
- Add a `CHANGELOG.md` entry under `Unreleased`.
- Regenerate `docs/asset-catalog.md` with
  `python3 tools/generate-asset-catalog.py`.
- Update the bundle READMEs and any other document that enumerates the
  bundles.

### 7. Migration

A consumer that has `jira` recorded must add `issues` in the same run that
advances the optional tree. The helper refuses a partial re-install at a new
tree, so the run re-installs every recorded bundle. Record this in the ADR and
in the `jira` README.

## Work split

- Branch: `feature/neutral-issue-bundle`.
- Pull request 1, in the task worktree: the payload changes in `optional/` and
  `agents/`, the tests, the ADR, the documents, and the changelog.
- Pull request 2, a self-sync: the payload copy into `.agents/`. Do not edit
  `.agents/` by hand. No bundle install is needed unless the maintainer wants
  `issues` in this repository.

## Verification

1. Run `python3 -m unittest discover --start-directory tests --verbose`.
1. Run `python3 -m unittest discover --start-directory tools --verbose`.
1. Run `python3 agents/scripts/validate.py --strict`.
1. Run `bun run markdownlint-cli2 "**/*.md"`.
1. Add a helper test with the real index: `jira` depends on `issues`, and
   `github` does not.
1. Run an install dry run against the task branch in a scratch consumer. It
   shows `include issues (dependency)` for `jira` and no `issues` for
   `github`.
1. After the self-sync, run `python3 .agents/scripts/validate.py --strict`.

## Deferred

Issue sections in the `github` and `gitlab` provider references. Cover the
contract sections when they are added: terminology, create, view, edit, list,
comment, label, close, search, field metadata, and auth reuse.

A dotted provider split (`github.forge`, `github.issues`, and a virtual
`github` that expands to `github.*`) was discussed. It needs wildcard
expansion in the helper, self-contained provider references, and a migration
for the recorded `github` name. Revisit it after this change merges.

## Decisions

- `jira` has a hard dependency on `issues`. Jira is an issue tracker, so the
  pairing is natural.
- `github` and `gitlab` keep their single `forge` dependency. A repository may
  use them for source control only.
- The `issues` bundle installs alone, like `forge`. A provider reference is
  optional until a provider command is needed.
- The bundle name is `issues`, the domain name, not a skill name.
