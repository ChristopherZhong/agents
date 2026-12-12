# Database Conventions

Reusable database design and migration conventions for the optional database
bundle. Load this file before you plan a schema change.

This file does not name a repository, a database instance, or a host. The
repository supplies those values.

## Project values

Read the repository project profile from `.agents/context/` when it exists. Ask
the user when a value is missing. Do not guess.

| Value                        | Used for                                              |
| ---------------------------- | ----------------------------------------------------- |
| Database engine and version  | Type, index, and locking decisions                    |
| Schema file                  | Current model and relationship review                 |
| Migration tool and directory | Migration steps and generated SQL                     |
| Validation commands          | Lint, test, build, and migration checks               |
| Naming and audit conventions | Column, table, and timestamp rules                    |
| Data retention and residency | Backfill, archive, and delete rules                   |
| Environments                 | Development, test, staging, and production boundaries |

Record these values once in a durable context note. Do not repeat them in every
plan.

## Plan-only boundary

This workflow plans. It does not apply a change.

- Do not run DDL, migrations, backfills, or data deletes.
- Do not connect to production.
- Do not start a service without explicit permission.
- Do not guess a command or a schema path.
- Do not put a secret, credential, or connection string in a plan.

## Schema review

Check:

- Tables or models, primary keys, foreign keys, and unique constraints.
- Nullability, defaults, and generated values.
- Relationship cardinality and cascade behavior.
- Naming, audit fields, soft-delete fields, and tenancy keys.
- Existing indexes and the queries they serve.
- Data volume, growth rate, and retention.
- Type choices, precision, and time zone handling.

Flag a missing constraint before you propose a new column. A schema change that
adds data without a constraint often hides a data-quality problem.

## Migration safety

Plan these parts:

1. Forward steps in order.
1. Generated SQL review.
1. Locking and expected downtime.
1. Backfill and batching.
1. Idempotency and retry behavior.
1. Rollback or forward fix.
1. Deploy order across application and database.
1. Validation after each step.

Prefer an expand-and-contract sequence for a breaking change:

1. Add the new column or table.
1. Write to both shapes.
1. Backfill.
1. Switch reads.
1. Remove the old shape in a later release.

Do not combine a destructive step with the first deploy. Do not run an
unbounded update on a large table. Batch by a stable key and record progress.

## Index review

Justify every index with a query or a constraint.

- Put the equality columns first in a composite index.
- Use a partial index for a filtered query.
- Use a covering index only when the read gain exceeds the write cost.
- Use a concurrent index build on a large table when the engine supports it.
- Remove an index that no query uses.
- Check the query plan before and after the change.

## Prisma and PostgreSQL notes

These notes apply when the project uses Prisma and PostgreSQL.

Use these notes to plan. Do not run a migration or DDL during planning.

- The Prisma schema is usually `prisma/schema.prisma`.
- `npx prisma migrate dev` creates and applies a development migration.
- `npx prisma migrate deploy` applies migrations in a shared environment.
- `npx prisma generate` regenerates the client after a schema change.
- Review the generated SQL. Do not accept a migration you did not read.
- Do not run `prisma migrate reset` or `prisma db push` on shared data.
- Use `CREATE INDEX CONCURRENTLY` for a large table when a normal build would
  block writes. Prisma may require a manual migration for this.
- Use `EXPLAIN (ANALYZE, BUFFERS)` to check a query plan.
- Map a camelCase field to a snake_case column with `@map` when the project
  does.
- Use `@@index` and `@@unique` for table-level constraints.
- Store a timestamp in a type that matches the project convention. Do not
  change an existing timestamp type without a backfill plan.

## Type and DTO updates

When the project generates or hand-writes types from the schema:

- List the generated client, DTO, and validation changes.
- Keep the schema change and the type change in the same plan.
- Do not hand-edit a generated file.
- Check the project's naming and validation rules.

## Validation

Use the commands the project documents. Do not invent one.

List these checks in the plan. Do not run them during planning.

- The migration check on a disposable database.
- The project lint, test, and build gates.
- The startup or e2e check when the project requires it for a schema change.
- The query plan for a new or changed index.
- The commands to run and the commands that stay out of scope.

## Related standards

- Write the plan in ASD-STE100. Read `.agents/references/asd-ste100.reference.md`.
- Use `.agents/skills/plan-schema-change/SKILL.md` for the workflow.
