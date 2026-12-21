---
name: plan-schema-change
description: Plans a database schema change with migration, rollback, backfill, index, and validation steps. Use for schema design review or migration planning; never implements or applies the change.
---

# Plan schema change

Plan a database schema change. Do not implement it. The plan is a review
artifact, not an execution step.

This skill is part of an optional database bundle. Install the bundle only when
the repository uses a database.

## Who runs this skill

The `schema-architect` agent, or the user manually. A coordinator can delegate
the work to `schema-architect`.

## When to use

- The user asks to add, remove, or change a table, column, relation, constraint,
  or index.
- The user asks for a migration, rollback, backfill, or zero-downtime plan.
- The user asks to review an existing schema or migration.

## When not to use

- The user asks to apply the change or run the migration. Stop. This skill never
  applies the change; implementation needs separate approval.
- The user asks for a query or a one-off data fix with no schema change.
- The repository has no schema file and no database. Ask before you continue.

## Prerequisites

- Read `.agents/references/database-conventions.reference.md`.
- Read the engine, schema path, migration tool, validation commands, and
  environment boundaries from `.agents/context/` or the user. Do not guess.
- Read the current schema and the latest migrations.
- Ask for the data volume, downtime tolerance, and retention rule when they
  affect the plan.

## Workflow

1. Restate the requested change and the problem it solves.
1. Read the current schema, relationships, constraints, indexes, and recent
   migrations.
1. Identify the affected tables, queries, and application types.
1. Choose the change shape: additive, expand-and-contract, or destructive with
   an explicit approval gate.
1. Plan the schema change:
   - columns, types, nullability, defaults, and generated values
   - keys, foreign keys, unique constraints, and cascade behavior
   - naming, audit fields, soft delete, and tenancy
1. Plan the migration:
   - ordered forward steps
   - generated SQL review
   - locking and expected downtime
   - batching and backfill
   - idempotency and retry
1. Plan rollback or a forward fix. State which one you recommend and why.
1. Plan index changes. Justify each index with a query or a constraint.
1. Plan type, DTO, and ORM updates.
1. Plan validation:
   - migration on a disposable database
   - project lint, test, and build gates
   - startup or e2e checks when the project requires them
   - query plan before and after an index change
1. Write the plan to
   `.agents/docs/plans/schema-change-YYYYMMDD-HHMMSS.plan.md` unless the user
   names another path. Use
   `.agents/skills/plan-schema-change/schema-change-plan-template.md`.
1. List the risks, assumptions, and open questions.
1. Stop. Ask for approval before implementation.

## Safety

- Never run DDL, a migration, a backfill, or a data delete.
- Never connect to production.
- Do not start a service without explicit permission.
- Do not guess a command, a schema path, or a data volume.
- Do not put a secret, credential, or connection string in the plan.
- Treat a destructive change as a separate approval gate.

## Output

Report:

- The plan file path.
- The proposed change and migration shape.
- The rollback or forward-fix recommendation.
- The risks, assumptions, and open questions.
- A recommendation to approve, revise, or reject.
- A clear statement that the change was not applied.

## Related

- `.agents/references/database-conventions.reference.md`
- `.agents/skills/plan-schema-change/schema-change-plan-template.md`
- `.agents/agents/schema-architect.agent.md`
- `.agents/prompts/plan-schema-change.prompt.md`
- `.agents/skills/create-adr/SKILL.md` for a hard-to-reverse schema decision
