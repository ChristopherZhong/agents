---
name: detect-contradictions
description: Use when agents, skills, prompts, or related AI assets may contain logical, behavioral, or format contradictions.
---

# Detect Contradictions

Review AI asset content for instructions that cannot both be true or followed.

## Scope

This skill reports contradictions and recommends resolutions. It does not
decide author intent or modify the target. Ask when context does not establish
which instruction should take precedence. For cross-file precedence, use
`.agents/skills/analyze-composition-conflicts/SKILL.md`.

## Workflow

1. Read the target asset and directly imported or linked assets.
1. Normalize conflicting statements into the same time, scope, and actor.
1. Compare requirements, prohibitions, permissions, formats, output labels, and fallback behavior.
1. Distinguish contradictions from intentional variants or context-specific exceptions.
1. Report the conflicting statements and explain why they conflict.
1. Preserve intent and propose the smallest rewrite that resolves the conflict.

## Output format

- **High:** The asset gives incompatible or impossible requirements.
- **Medium:** The asset conflicts only under a discoverable condition.
- **Low:** The asset uses inconsistent labels or format conventions.

State whether the target passes or needs revision.
