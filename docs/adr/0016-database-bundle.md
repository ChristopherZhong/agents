# 0016 — Database design workflow as an optional bundle

**Status:** Accepted · 2026-11-30

## Context

api-gateway has a `prisma-database-architect` agent. The role is reusable: it
analyzes a schema, plans migrations and rollbacks, reviews indexes, and stops
before implementation. The body is not reusable. It names Prisma, PostgreSQL,
api-gateway domain models, project paths, project commands, and other
api-gateway agents.

Shipping the agent as written in `agents/` would add vendor names and a new
domain to the generic payload. Rejecting it entirely loses a useful plan-only
workflow. The remaining stack assets — NestJS module scaffolding, Prisma data
access, app-startup checks, and e2e checks — depend on project commands and
framework versions.

## Decision

Ship a generalized database design workflow under `optional/`:

- `agents/schema-architect.agent.md`
- `skills/plan-schema-change/`, including a plan template
- `prompts/plan-schema-change.prompt.md`
- `references/database-conventions.reference.md`

The agent and skill name no consumer. Project values — engine, schema path,
migration tool, validation commands, naming, retention, and environments — come
from `.agents/context/` or the user. Prisma and PostgreSQL appear only in the
optional reference as supported-stack notes.

The workflow is plan-only. It does not run DDL, migrations, backfills, or data
deletes, and it stops for approval before implementation.

Framework scaffolding and runtime checks stay consumer-owned. Do not add
`nestjs-module`, `prisma-repository`, `verify-app-startup`, or
`verify-e2e-tests` to the payload or to `optional/`.

## Consequences

- A consumer that uses a database can opt in to a plan-only design workflow
  without receiving framework scaffolding.
- The generic payload gains no vendor name and no new domain.
- The optional reference can carry Prisma and PostgreSQL guidance without
  forcing it on every consumer.
- Project values remain in context, so the bundle does not hard-code a schema
  path, command, or data volume.
- The plan template adds one more support file and one more asset to review.
- Framework scaffolding still requires the consumer to write or adapt its own
  workflow.

## Alternatives rejected

- **Put the Prisma agent in the core payload:** Adds vendor names and
  api-gateway domain modeling to a generic payload.
- **Ship the full stack bundle:** The source assets are tied to project paths,
  aliases, commands, and framework versions. They would need a near-total
  rewrite and would age quickly.
- **Keep every stack asset consumer-owned:** Loses the reusable plan-only
  database workflow.
- **Add a database rule to `agents/rules/`:** A rule is always read. This
  workflow is opt-in and only some tasks need it.
