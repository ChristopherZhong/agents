---
name: validate-ai-assets
description: Use when the repository's agent, prompt, skill, and rule asset layout conventions need validation.
---

# Validate AI Assets

Use this skill when you need to verify that the repository's AI asset layout follows the documented conventions.

User-facing prompt reference:

- `.agents/prompts/validate-ai-assets.prompt.md`

## Scope

This skill checks asset layout and naming conventions. It does not review asset
content or semantics.

## Inputs to inspect

- `.agents/agents`
- `.agents/prompts`
- `.agents/skills`
- `.agents/rules`
- `AGENTS.md`
- `optional/`, when present

## Workflow

1. Review the repository asset directories and confirm the expected naming
   conventions.
1. Run the validator script at `.agents/scripts/validate.py --strict`. In
   payload mode — when this repository also carries the upstream payload —
   missing or stale installed copies are errors: the installed copy must
   match the payload tree recorded in `.agents/config.yaml`, which may lag
   the payload on disk until the next sync.
1. If `optional/` exists, confirm each bundle has a `README.md` and at least
   one asset directory. The validator scans each bundle for naming,
   frontmatter, and references. Optional bundles are exempt from genericity.
1. If validation reports an error, fix the reported issue before reporting
   completion.
1. Re-run the validator and confirm it passes.

## Output expectations

- The repository AI asset layout is verified.
- Any naming or placement issues are reported clearly and fixed.
