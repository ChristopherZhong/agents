# AI Asset Naming Conventions

This document standardizes naming patterns for agents, skills, and prompts in this repository.

## Skills

Skills use the `<verb>-<noun>` pattern:

```text
<verb>-<noun>
```

**Examples:**

- ✅ `design-agent` — Design new agents
- ✅ `review-prompts` — Review prompts
- ✅ `onboard-contributor` — Onboard contributors
- ✅ `create-issue` — Create issues
- ✅ `validate-ai-assets` — Validate AI asset layout conventions
- ❌ `agent-design` — Wrong: noun-verb order
- ❌ `prompt-review` — Wrong: noun-verb order

**Verb guidelines:**

- Use action verbs: `create`, `review`, `design`, `audit`, `onboard`, `align`, `resolve`, `harden`, `sync`
- Keep it concise and unambiguous

**Noun guidelines:**

- Use singular nouns where possible: `agent`, `prompt`, `skill`, `contributor`
- Use compound nouns when necessary: `pull-request`, `issue-tracker`
- Keep it descriptive of the artifact or role

**Directory structure:**

```text
.agents/skills/<verb>-<noun>/SKILL.md
```

## Agents

Agents use the `<workflow>-<actor>` pattern:

```text
<workflow>-<actor>.agent.md
```

**Examples:**

- ✅ `docs-auditor.agent.md` — Audits documentation
- ✅ `ai-assets-maintainer.agent.md` — Maintains AI assets
- ✅ `question-resolution-maintainer.agent.md` — Maintains question resolutions

**Actor guidelines:**

- Use role descriptors: `-reviewer`, `-auditor`, `-maintainer`, `-designer`, `-creator`, `-author`
- `-reviewer` for validation and quality assessment workflows
- `-maintainer` for ongoing management or maintenance workflows
- `-auditor` for inspection or compliance workflows
- `-designer` or `-creator` for design workflows
- `-author` for authoring workflows

**Directory structure:**

```text
.agents/agents/<workflow>-<actor>.agent.md
```

## Prompts

Prompts use a descriptive name and link to their skill or agent:

**Examples:**

- `review-prompts.prompt.md` → Links to skill `review-prompts`
- `agent-design.prompt.md` → Links to skill `design-agent`
- `align-related-ai-assets.prompt.md` → Links to skill `align-assets`

**Pattern:**

```text
.agents/prompts/<descriptive-name>.prompt.md

# Prompt Title

Workflow reference:
- `.agents/skills/<verb>-<noun>/SKILL.md`
```

## Reference documents

Reference documents use `<topic>.reference.md` under `.agents/references/`:

- ✅ `ears.reference.md` — Requirements syntax standard
- ✅ `asd-ste100.reference.md` — Technical prose standard
- ❌ `reference-ears.md` — Wrong: redundant prefix
- ❌ `ears.md` — Wrong: missing `.reference.md` suffix
- ❌ `EARS.reference.md` — Wrong: not lowercase

Use a reference document for durable standards that a workflow loads on demand.
Do not use it for repository behavior; put rules in `.agents/rules/`.

## Optional bundles

The same patterns apply under `optional/<bundle>/`. An optional asset keeps its
relative path within the bundle when a consumer copies the bundle's asset
directories into `.agents/`. For example, an optional skill keeps its
`skills/<name>/SKILL.md` path. Each bundle has a `README.md` at its root and
mirrors the `.agents/` asset directories.

Do not add a suffix that differs from the core pattern. A bundle directory is
the grouping boundary, not part of the installed path.

## When to Apply These Rules

- **New skills:** Always use `<verb>-<noun>` format and create a corresponding `.agents/rules/` entry if patterns differ
- **New agents:** Always use `<workflow>-<actor>` format
- **New prompts:** Name after the skill or use a descriptive action phrase; always include workflow reference
- **New reference documents:** Use `<topic>.reference.md` and load them only when a workflow needs them
- **Optional assets:** Use the same patterns under `optional/<bundle>/` and keep the bundle-relative path
- **Existing assets:** Migrate to these conventions during refactoring or when renamed for clarity

## Examples

| Asset Type | Name                             | Pattern                |
| ---------- | -------------------------------- | ---------------------- |
| Skill      | `align-assets`                   | `<verb>-<noun>`        |
| Skill      | `design-agent`                   | `<verb>-<noun>`        |
| Skill      | `sync-agents`                    | `<verb>-<noun>`        |
| Agent      | `docs-auditor.agent.md`          | `<workflow>-<actor>`   |
| Agent      | `ai-assets-maintainer.agent.md`  | `<workflow>-<actor>`   |
| Prompt     | `documentation-review.prompt.md` | Descriptive phrase     |
| Rule       | `markdown.rule.md`               | `<topic>.rule.md`      |
| Reference  | `ears.reference.md`              | `<topic>.reference.md` |

The directory itself is the authoritative list. Do not enumerate every asset
in this rule.
