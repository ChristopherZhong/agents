# Plan Schema Change Prompt

Plan a database schema change without implementing it.

Workflow reference:

- `.agents/skills/plan-schema-change/SKILL.md`

Requirements:

- Read `.agents/references/database-conventions.reference.md` first.
- Read the engine, schema path, migration tool, and validation commands from
  `.agents/context/` or the user. Do not guess.
- Read the current schema and the latest migrations.
- Cover migration, rollback, backfill, indexes, type updates, and validation.
- Use `.agents/skills/plan-schema-change/schema-change-plan-template.md`.
- Do not run DDL, migrations, backfills, or data deletes, and do not connect to
  production.
- Stop for approval before implementation.

Output format:

1. The plan file path
1. The proposed change and migration shape
1. The rollback or forward-fix recommendation
1. The risks, assumptions, and open questions
1. The recommendation to approve, revise, or reject
1. A statement that the change was not applied
