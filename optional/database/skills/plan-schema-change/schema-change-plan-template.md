# Schema Change Plan: `<title>`

Use this template to write a plan. Do not apply the change from this file.

## Context

- Problem:
- Requested change:
- Engine and version:
- Environments:
- Data volume and growth:
- Downtime tolerance:

## Current schema

- Affected tables or models:
- Relationships and constraints:
- Indexes:
- Recent migrations:

## Proposed change

- Schema change:
- Change shape: additive, expand-and-contract, or destructive
- Application impact:

## Migration steps

1. ...
1. ...

- Deploy order across application and database:

## Rollback or forward fix

- Recommendation:
- Steps:
- Data risk:

## Backfill

- Scope:
- Batch key and size:
- Idempotency:
- Progress check:

## Indexes

| Index | Query or constraint | Type | Write cost |
| ----- | ------------------- | ---- | ---------- |
|       |                     |      |            |

## Type and DTO updates

- Generated client:
- DTOs and validation:
- Hand-written types:

## Validation

- Disposable database:
- Lint:
- Test:
- Build:
- Startup or e2e:
- Query plan:

## Risks and assumptions

- ...

## Open questions

- ...

## Recommendation

- Approve, revise, or reject:
- Reason:

## Approval

- [ ] The user approved implementation.
- [ ] The plan was not applied during planning.
