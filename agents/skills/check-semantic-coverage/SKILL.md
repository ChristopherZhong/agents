---
name: check-semantic-coverage
description: Identifies missing intent paths, error paths, and edge cases in agents, skills, and prompts.
---

# Check Semantic Coverage

Map stated intent to the behaviors needed to handle normal and exceptional cases.

## Scope

This skill reports coverage gaps and recommends bounded additions. It does not
invent product policy or modify the target. Ask when the required behavior
cannot be inferred from approved requirements or related assets.

## Workflow

1. Extract the asset's user intents, prerequisites, and expected outcomes.
1. Separate normal paths, rejected inputs, missing dependencies, ambiguous input, and partial failure.
1. Compare the workflow with directly related assets and repository conventions.
1. Identify missing branches, unanswered errors, success-only behavior, and uncovered fallback paths.
1. Report each gap with a concrete triggering example.
1. Recommend a bounded behavior. Do not invent product policy.

## Output format

- List each intent or input class and the behavior currently defined.
- Mark normal, ambiguous, failure, and recovery coverage.
- Report missing error paths and suggested additions.
- State whether coverage is adequate or incomplete.
