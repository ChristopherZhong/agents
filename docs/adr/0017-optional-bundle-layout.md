# 0017 — Optional bundle layout and the forge split

**Status:** Accepted · 2026-12-06

## Context

`optional/` grew from two bundles to three while mirroring the payload layout.
Assets from different bundles shared `optional/skills/`, `optional/agents/`, and
`optional/references/`. Nothing in the path said which files belonged together.

Adding GitHub would repeat most of the GitLab bundle. Review judgment, the
create and update flow, the specialist role, templates, and shared body rules
are provider-neutral. Only commands, terminology, authentication, and MCP notes
are provider-specific.

## Decision

Organize `optional/` by bundle:

```text
optional/
  README.md
  <bundle>/
    README.md
    agents/
    skills/
    prompts/
    references/
```

Each bundle mirrors `.agents/` inside its directory. A consumer copies the
bundle's asset directories into `.agents/`. The top-level `optional/README.md`
is the index.

Split provider I/O into two kinds of bundle:

- `forge/` is provider-neutral. It holds the change-request workflow, the
  specialist, templates, shared conventions, and the provider contract.
- A provider bundle such as `gitlab/` or `github/` holds one provider
  reference. The reference supplies commands, terminology, authorization, and
  MCP notes.

A consumer installs `forge/` plus one provider bundle.

The provider reference is selected by the project profile in `.agents/context/`.
The neutral skills do not name a provider and do not hard-code a provider path.

## Consequences

- Bundle membership is visible in the path.
- Adding a provider adds one reference file, not a copy of the workflow.
- A consumer installs two bundles for change requests: `forge/` and one
  provider.
- The validator treats each bundle as an asset root and resolves references
  within the bundle, then in the core payload.
- The naming rule changes: a bundle-relative path replaces the flat
  payload-relative path.
- ADR 0015's flat layout is superseded; its opt-in boundary remains.

## Alternatives rejected

- **Manifest over the flat layout:** Membership would live away from the files,
  and renames would need manifest edits.
- **Category-first directories:** Adds a second taxonomy that must be
  maintained.
- **Self-contained provider bundles:** Duplicates the neutral workflow and lets
  providers drift.
- **One combined git-host bundle:** Makes a consumer carry an unused provider
  and pushes provider selection into every skill.
