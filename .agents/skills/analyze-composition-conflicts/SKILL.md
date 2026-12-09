---
name: analyze-composition-conflicts
description: Use when an AI asset and its linked skill, prompt, agent, rule, or reference files may conflict, so cross-file precedence and alignment can be checked.
---

# Analyze Composition Conflicts

Review composed AI behavior for conflicts across Markdown imports and links.

## Scope

This skill reports conflicts across repository assets and recommends
alignment. It does not choose between conflicting author decisions or modify
the assets. Ask when precedence is not documented. Composition owns cross-file
precedence; `.agents/skills/detect-contradictions/SKILL.md` owns within-file
logic.

## Workflow

1. Read the target asset and recursively follow repository Markdown links and inline-code path references that participate in its workflow.
1. Track visited files to avoid revisiting cycles.
1. Record each asset's requirements, permissions, prohibitions, formats, and fallback behavior.
1. Compare statements that apply to the same intent, input, or output.
1. Detect precedence conflicts, contradictory gates, duplicate authorities, and incompatible formats.
1. Treat a missing or broken link or path reference as a composition defect.
1. Identify the procedural source of truth and propose the smallest set of aligned changes.

## Output format

- Name the target asset and each linked asset involved.
- Explain the conflicting behavior.
- Identify which asset should own the procedure.
- Recommend prompt, skill, agent, or reference rewrites.
- State whether the composition passes or needs revision.
- Tag each finding High, Medium, or Low using the definitions in
  `.agents/skills/detect-contradictions/SKILL.md`.
