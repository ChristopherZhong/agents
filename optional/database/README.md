# Database Bundle

Plan-only database schema design for repositories that use a database.

## Contents

| Path                                           | Role                               |
| ---------------------------------------------- | ---------------------------------- |
| `agents/schema-architect.agent.md`             | Plan-only schema architect         |
| `references/database-conventions.reference.md` | Schema, migration, and index rules |
| `skills/plan-schema-change/`                   | Plan skill and template            |
| `prompts/plan-schema-change.prompt.md`         | Short invocation                   |

## Install

```bash
cp --recursive optional/database/agents optional/database/prompts optional/database/references optional/database/skills .agents/
```

## Project values

Record the engine, schema path, migration tool, validation commands, and
environment boundaries in `.agents/context/`. The reference lists the values.

## Boundary

The bundle plans. It does not run DDL, migrations, backfills, or data deletes.
