---
name: check-persona-consistency
description: Use when an agent or prompt persona shows conflicting personality traits, role boundaries, or tone drift.
---

# Check Persona Consistency

Review an agent or prompt for a stable, coherent persona.

## Scope

This skill reports inconsistencies and recommends wording changes. It does not
define a new persona or modify the target. Ask when the intended role or tone
is not clear from the asset and its related files.

## Workflow

1. Read the target asset and its related skill and prompt.
1. Extract the role, authority, tone, formality, risk posture, and interaction style.
1. Compare the declared persona with imperative language and output requirements.
1. Find contradictory traits, role leakage, tone drift, or inconsistent first-person and second-person style.
1. Keep intended tone variations separate from unintended drift.
1. Propose rewrites that preserve the role and reader context.

## Output format

- Identify each persona trait and conflicting expression.
- Cite the affected lines or sections.
- Provide a minimal tone-preserving rewrite.
- State whether the asset passes persona consistency.
