---
name: analyze-semantic-ambiguity
description: Use when terms or instructions in an AI asset allow multiple reasonable interpretations and concrete rewrites are needed.
---

# Analyze Semantic Ambiguity

Find text that allows multiple reasonable interpretations.

## Scope

This skill reports ambiguity and proposes rewrites. It does not infer unstated
intent or modify the target. Ask when context does not resolve the intended
meaning.

## Workflow

1. Read the target asset and its linked definitions.
1. Identify pronouns, vague quantifiers, subjective terms, implicit actors, and unspecified conditions.
1. Identify multiple interpretations that could change behavior.
1. Check whether nearby text resolves the ambiguity.
1. Propose a rewrite with an explicit actor, condition, threshold, or exception.
1. Ask before changing a rewrite when the intended behavior is unknown.

## Output format

- Report the ambiguous phrase and its plausible interpretations.
- Give a concrete before-and-after rewrite.
- State whether the rewrite preserves the documented intent.
