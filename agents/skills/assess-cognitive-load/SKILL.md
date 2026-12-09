---
name: assess-cognitive-load
description: Use when AI asset instructions may be too complex, contain excessive nested conditions, or are likely to be misapplied.
---

# Assess Cognitive Load

Warn about instructions that future agents are likely to misapply.

## Scope

This skill identifies complexity risks and recommends simplifications. It does
not remove required behavior or modify the target. Ask when simplification
could change a requirement, safety rule, or fallback.

## Workflow

1. Read the target asset and imported procedures.
1. Identify deeply nested conditions, compound exceptions, repeated decisions, and dense imperative sequences.
1. Measure whether each step can be understood without keeping too many alternatives in memory.
1. Look for branching that can become a table or decision rule.
1. Prefer short active steps and one decision rule per condition.
1. Preserve required safety and fallback behavior in rewrites.

## Output format

- Report each complexity hotspot and its likely failure mode.
- Recommend a rewrite that is easier to follow.
- State whether the cognitive load is acceptable or excessive.
