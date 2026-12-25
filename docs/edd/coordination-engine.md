# Atomic claims and leases

| Field         | Value                                                                                                                                                                                                                  |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Scope         | Agents platform: Coordination Engine                                                                                                                                                                                   |
| Doc type      | EDD                                                                                                                                                                                                                    |
| Related items | `docs/prd/coordination-engine.md`, `docs/prd/work-model.md`, `docs/edd/work-model.md`, `docs/vision.md`, `docs/glossary.md`, `docs/adr/0023-agents-platform-in-same-repository.md`, vision use cases 2.5, 2.7, and 2.8 |

## Background

The Work Graph records work items and owners. It does not record which worker acts on an item now. Two workers can act on one item at the same time. A worker can stop and leave no safe takeover path. A stopped worker can resume and write stale results. A team has no rule that routes one task to one member.

The Coordination Engine solves these problems with claims and leases. A claim is an exclusive, expiring right to act on one work item. The engine grants the claim to one participant. One worker holds the claim. Ownership stays on the work item. The claim never becomes an owner.

The primary acceptance scenarios are vision use case 2.7, incident response with lease recovery, and vision use case 2.8, risk-based release approval. A simultaneous-claim scenario tests atomicity. Vision use case 2.5 tests review concurrency limits.

This EDD is the technical contract for `docs/prd/coordination-engine.md`. It defines claim states, operations, eligibility evaluation, limit enforcement, stale-worker protection, and audit behavior. It defines no code path and no database product.

## Current architecture

The platform has documents, not code. The current state is:

- `docs/vision.md` names the Coordination Engine. It requires atomic claims, lease expiry, release on non-renewal, and protection from stale workers.
- `docs/glossary.md` defines claim, lease, participant, worker, and owner.
- `docs/prd/work-model.md` and `docs/edd/work-model.md` define tasks, actions, owners, handoffs, and the work item version check. The work model forbids team-owned actions and defers claim routing to this specification.
- `docs/vision.md` Section 3 names a shared platform front door as a separate, proposed component. It also names an identity and team directory as one external dependency with two boxes. No specification yet defines the front door authenticated-context contract or the directory query contract. Those contracts remain implementation-plan steps 3 and 4.

Constraints from the current design:

- Platform code lives outside `agents/`, per ADR 0023.
- A claim is not an owner. The Work Graph owns ownership.
- Each work item mutation carries a version check, per the work model EDD.
- Policy defines minimum approvals and maximum concurrent reviewers as separate settings.

## Target architecture

### Design principles

- **One claim, one work item.** Each claim record names exactly one task or action. No slot claim and no queue claim exists.
- **Ownership never moves through a claim.** Grant, renewal, release, and expiry change claim state only.
- **Facts, rules, evaluation, and enforcement stay separate.** The directory owns identity and roster facts. The Policy Engine owns rule definitions. The Coordination Engine evaluates eligibility and enforces the grant atomically.
- **Authentication precedes eligibility.** The shared front door authenticates the caller. The Coordination Engine receives an authenticated context and checks worker binding.
- **Time is explicit.** The server clock decides expiry. No renewal grace period exists.
- **Stale tokens never act.** Each grant issues a higher fencing token. Only the current token authorizes claim operations.
- **History is append-only.** Each grant, renewal, release, expiry, and rejection writes one audit record.

### Responsibility allocation

| Concern                              | Owner                                         | Coordination Engine role                                |
| ------------------------------------ | --------------------------------------------- | ------------------------------------------------------- |
| Work item, owner, state, version     | Work Graph                                    | Reads owner, kind, state, and version at grant time     |
| Credentials and worker registration  | Identity and team directory                   | Receives an authenticated context from the front door   |
| Teams, roster, membership definition | Identity and team directory                   | Queries membership and role facts during evaluation     |
| Authentication of each caller        | Shared platform front door                    | Receives the authenticated participant identity         |
| Rule definitions and limit values    | Policy Engine                                 | Sends synchronous evaluation requests                   |
| Eligibility evaluation               | Coordination Engine                           | Evaluates `eligibility(participant, work item, action)` |
| Claim grant, lease, fencing token    | Coordination Engine                           | Owns the record and the atomic decision                 |
| Claim counts in each scope           | Coordination Engine                           | Derives counts from active claim records                |
| Minimum approvals                    | Policy Engine defines; Workflow Engine tracks | No role                                                 |
| Audit trail for claims               | Coordination Engine                           | Appends one record per operation                        |

```mermaid
flowchart LR
    subgraph Participants["Participants"]
        H["Humans"]
        A["Authorized agents"]
    end
    FD["Shared platform front door<br/>proposed: authentication"]
    PW["Personal Workspace"]
    AR["Agent Runtime"]
    CE["Coordination Engine<br/>owns: claims, leases, fencing,<br/>eligibility evaluation"]
    WG["Work Graph<br/>owns: work items, owners, state"]
    POL["Policy Engine<br/>owns: rule definitions and limits"]
    ID["Identity and team directory<br/>one external dependency:<br/>credentials, roster, roles"]
    ES["Event System<br/>owns: event delivery"]

    H --> FD
    A --> FD
    FD -.->|"authenticated context"| PW
    FD -.->|"authenticated context"| AR
    FD -.->|"validate credentials"| ID
    PW -->|"claim request with authenticated context"| CE
    AR -->|"claim request with authenticated context, worker identity"| CE
    CE -->|"owner, kind, state, version"| WG
    CE -->|"membership and role facts"| ID
    CE -->|"synchronous eligibility and limit evaluation"| POL
    CE -->|"claim events"| ES
    WG -->|"state changes"| ES
```

Diagrams in this document are split by layer. Each diagram is complete for its layer. Diagram 1 above shows ownership and request paths. Claim evaluation is the numbered step list below. Event paths appear in the Audit section.

### Eligibility evaluation

The Coordination Engine hosts eligibility evaluation. The Policy Engine owns each rule definition. Evaluation reads facts and applies the current rules. Evaluation returns allow or deny, with one reason code for a deny.

Evaluation inputs:

| Input                                                   | Source                                                          |
| ------------------------------------------------------- | --------------------------------------------------------------- |
| Authenticated participant identity                      | Front door context                                              |
| Worker registration binding                             | Identity and team directory, checked by the Coordination Engine |
| Work item kind, owner, and state                        | Work Graph                                                      |
| Membership and role facts                               | Identity and team directory                                     |
| Required role, scope limits, participant cap, lease cap | Policy Engine rule definitions                                  |

Evaluation steps:

1. Reject the request if the authenticated context is missing.
2. Reject the request if the worker is not registered to act for the participant.
3. Reject the request if the work item kind is not `task` or `action`.
4. Reject the request if the work item is terminal.
5. Reject the request if the requester is not eligible for the owner: the owner for a participant-owned item, or an authorized team member for a team-owned item.
6. Reject the request if a policy rule denies the participant, the role, or the project.
7. Reject the request if policy defines no verdict for the request.
8. Reject the request if the worker holds an active claim on a different item.
9. Reject the request if the participant exceeds the policy cap on active claims.
10. Reject the request if the active claim count in the policy scope reaches the policy limit.
11. Reject the request if the requested lease is out of bounds or above the policy cap.
12. Allow the request. Grant the claim in the same atomic operation.

Steps 8 to 11 read dynamic state. The grant transaction rechecks each dynamic condition at commit time. A verdict computed before the transaction does not authorize the grant by itself.

### Claim lifecycle

A claim record has one lifecycle:

```mermaid
stateDiagram-v2
    [*] --> active: grant
    active --> active: renew
    active --> released: release by holder
    active --> expired: lease expiry
    active --> released: work item terminal
    active --> released: ownership handoff accepted
    released --> [*]
    expired --> [*]
```

| From     | To         | Operation | Condition                                               |
| -------- | ---------- | --------- | ------------------------------------------------------- |
| none     | `active`   | grant     | Every grant condition in the eligibility steps passes   |
| `active` | `active`   | renew     | Holder presents the current fencing token before expiry |
| `active` | `released` | release   | Holder presents the current fencing token               |
| `active` | `expired`  | expiry    | Server clock reaches the lease expiry                   |
| `active` | `released` | terminal  | The work item enters `done` or `cancelled`              |
| `active` | `released` | handoff   | The Work Graph accepts a handoff of the work item       |

No other transition exists. A `released` claim and an `expired` claim never return to `active`. A new claim creates a new record with a higher fencing token.

A blocked condition does not change claim state. The Work Graph derives `blocked` from dependencies. The Coordination Engine grants and renews claims on non-terminal items without regard to the blocked condition. Work model rules still reject operations that the blocked condition forbids, such as completion.

### Tasks and actions

One claim protocol serves both kinds. Eligibility reads the work item kind from the Work Graph at grant time. The claim record stores no copy of the kind. Eligibility and rights differ by kind:

| Aspect            | Task claim                                                                                           | Action claim                                           |
| ----------------- | ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| Eligible claimant | Task owner, or an authorized member of the owning team                                               | Action owner                                           |
| Right granted     | Act on the task                                                                                      | Act on the action                                      |
| Child actions     | No rights granted. No claims blocked.                                                                | Not applicable                                         |
| Completion        | The holder completes the task only under work model rules, which require every child action terminal | The holder completes the action under work model rules |

An operation on a child action requires an active claim on that action. A task claim never substitutes for an action claim.

### Team routing

An action owner is always one participant. No team-owned action exists, so the engine routes no team action queue item.

A team can own a task. One authorized member claims the task. The claim routes execution of the task to that member until renewal stops, the member releases the claim, the lease expires, the task becomes terminal, or a handoff is accepted. On expiry or release, the task returns to the team claimable pool.

A team routes an action by handoff. The Work Graph records the handoff to one member. That member then claims the action under the uniform protocol.

### Ownership transitions during a claim

A handoff changes the owner in the Work Graph. Eligibility for a participant-owned item depends on the owner. A claim granted to the previous owner must not survive the handoff.

Contract: when the Work Graph accepts a handoff of a claimed work item, the Coordination Engine releases the active claim in the same logical transaction. The audit trail records the handoff release with the handoff as cause. The new owner claims the item under a new record and a higher fencing token. Expiry and release never cause a handoff. Only a recorded handoff changes an owner.

### Data model

Two entities, plus the existing work model entities. The ERD is complete for the entities this section references. `WORK_ITEM`, `PARTICIPANT`, and `WORKER` are owned by the Work Graph and the identity and team directory. They appear here only as referenced entities.

```mermaid
erDiagram
    WORK_ITEM ||--o{ CLAIM : "claimed by"
    CLAIM |o--o{ CLAIM_EVENT : "recorded as"
    PARTICIPANT ||--o{ CLAIM : "has held"
    PARTICIPANT ||--o{ WORKER : "acts through"
    WORKER ||--o{ CLAIM : "has held"

    WORK_ITEM {
        string id PK
        string kind
        string owner_type
        string owner_id
        string state
        int version
    }
    CLAIM {
        string id PK
        string work_item_id FK
        string participant_id FK
        string worker_id FK
        int fencing_token
        string status
        int lease_duration_seconds
        timestamp granted_at
        timestamp expires_at
        timestamp ended_at
        string ended_reason
    }
    CLAIM_EVENT {
        string id PK
        string claim_id "generated on grant, supplied on renew or release, null for rejected grants"
        string work_item_id "attempted ID, no FK"
        string type
        string participant_id "attempted ID, no FK"
        string worker_id "attempted ID, no FK"
        int fencing_token "nullable"
        string reason_code
        timestamp occurred_at
    }
    PARTICIPANT {
        string id PK "directory owned"
    }
    WORKER {
        string id PK "directory owned"
        string participant_id FK "directory owned"
    }
```

Cardinality notes:

- One work item has zero or more claim records over time. Retained ended claims form the item history.
- One work item can have many claim events, including rejected grant attempts with no claim record.
- One claim can have many claim events: grant, each renewal, and the end event.
- One participant and one worker can appear on many claim records over time. The active-claim constraints in the table below limit concurrent claims.
- All ID columns on `claim_event` are plain values with no FK constraint. The event log stores each ID as it occurred, including attempted IDs that resolve to no record. Referential integrity applies only to `claim`.

| Entity        | Purpose                        | Owner               |
| ------------- | ------------------------------ | ------------------- |
| `claim`       | Current and past claim records | Coordination Engine |
| `claim_event` | Append-only audit history      | Coordination Engine |

Rules for the model:

- `status` is one of `active`, `released`, or `expired`.
- `ended_reason` applies when `status` is not `active`: `released_by_holder`, `lease_expired`, `work_item_terminal`, or `ownership_handoff`.
- A claim record is immutable after it ends. Operations append `claim_event` records. No operation edits a claim record in place except the single transition that ends it or extends its expiry on renewal.
- Rejected grant attempts have no claim record. Each rejected attempt writes one `claim_event` with a null `claim_id` and a reason code.

Constraints:

| Constraint                     | Meaning                                                                   |
| ------------------------------ | ------------------------------------------------------------------------- |
| One active claim per work item | At most one row with `status = active` for one `work_item_id`             |
| One active claim per worker    | At most one row with `status = active` for one `worker_id`                |
| Monotonic fencing token        | `fencing_token` increases strictly per work item across all claim records |
| Claim history retention        | Ended claim records persist for audit. No operation deletes a row.        |

The fencing token sequence is per work item. The engine derives the next token from the highest token in the retained claim history for the item. Retained history makes the sequence recoverable after a restart without a separate counter store.

### Operations

| Operation               | Input                                                                    | Effect                                                                                                                                           |
| ----------------------- | ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| `request_claim`         | Authenticated context, worker ID, work item ID, requested lease duration | Runs expiry processing, evaluates eligibility, then grants or rejects atomically. Returns the claim record, or a rejection with one reason code. |
| `renew_claim`           | Claim ID, fencing token, renewal duration (optional, default 15 minutes) | Extends `expires_at` to now plus the duration, subject to the same bounds and policy cap as a grant. Rejects expired claims and stale tokens.    |
| `release_claim`         | Claim ID, fencing token                                                  | Ends the claim as `released` with reason `released_by_holder`.                                                                                   |
| `get_claim`             | Work item ID                                                             | Returns the active claim, if one exists, with holder participant, holder worker, fencing token, and lease expiry.                                |
| `expire_due_claims`     | None, system invoked                                                     | Marks each claim with `expires_at` at or before now as `expired`. Runs before each grant decision and on a schedule.                             |
| `end_claim_on_terminal` | Work item ID, cause                                                      | Ends the active claim, if one exists, as `released` with reason `work_item_terminal`.                                                            |
| `end_claim_on_handoff`  | Work item ID, cause                                                      | Ends the active claim, if one exists, as `released` with reason `ownership_handoff`.                                                             |

`request_claim` is the only client-facing grant path. Each operation records the authenticated participant and the worker. Renewal and release identify the holder by claim ID plus fencing token. The engine rejects a token that is not the claim’s current token.

An operation under a claim, such as completing the claimed action, goes through the Work Graph operation path. That path presents the claim ID and fencing token. The Coordination Engine validates the token before the Work Graph applies the mutation. The mutation still carries the work item version check.

### Error cases

Each rejection returns exactly one reason code. A rejection changes no claim state and no work item state. Each rejection appends one `claim_event` record.

| Reason code                       | When                                                                                                    | Grant effect                                    |
| --------------------------------- | ------------------------------------------------------------------------------------------------------- | ----------------------------------------------- |
| `unauthenticated_context_missing` | No authenticated context from the front door                                                            | Reject before evaluation                        |
| `worker_not_bound`                | Worker is not registered to act for the participant                                                     | Reject before evaluation                        |
| `work_item_not_found`             | Work item ID does not exist                                                                             | Reject                                          |
| `kind_not_claimable`              | Kind is not `task` or `action`                                                                          | Reject                                          |
| `work_item_terminal`              | Work item is `done` or `cancelled`                                                                      | Reject                                          |
| `already_claimed`                 | An active claim exists for the item                                                                     | Reject                                          |
| `not_eligible_for_owner`          | Requester is not the owner, and not an authorized member of the owning team                             | Reject                                          |
| `policy_denied`                   | A policy rule denies the participant, role, or project                                                  | Reject                                          |
| `policy_undefined`                | Policy defines no verdict for the request                                                               | Reject. Fail closed.                            |
| `worker_already_holding`          | Worker holds an active claim on a different item                                                        | Reject                                          |
| `participant_cap_exceeded`        | Participant holds the policy maximum of active claims                                                   | Reject                                          |
| `scope_limit_exceeded`            | Active claims in the policy scope reach the policy limit                                                | Reject                                          |
| `lease_out_of_bounds`             | Requested lease is below the minimum or above the maximum                                               | Reject                                          |
| `lease_above_policy_cap`          | Requested lease exceeds the policy cap                                                                  | Reject                                          |
| `claim_expired`                   | Renewal arrives at or after `expires_at`                                                                | Reject renewal. The claim is already `expired`. |
| `stale_fencing_token`             | Presented token is not the token of an active claim for the item, including a token from an ended claim | Reject the operation                            |
| `claim_not_found`                 | Claim ID does not exist for renewal or release                                                          | Reject                                          |
| `version_conflict`                | Work item version is not current. The Work Graph returns this code.                                     | Reject the mutation                             |

Expiry uses “at or after.” A renewal that arrives when the server clock equals `expires_at` is late. The engine marks the claim `expired` before evaluation.

### Concurrency

- **Grant:** Eligibility steps that read dynamic state run inside the grant transaction. The transaction serializes per work item, per worker, and per policy scope count. Two simultaneous grants on one item produce one `active` row and one `already_claimed` rejection.
- **Fencing sequence:** The next token is the highest retained token for the item plus one. The transaction commits the token with the claim row. Concurrent grants cannot issue equal tokens.
- **Renewal:** Renewal uses a compare-and-set on claim ID, status `active`, and fencing token. A renewal racing expiry has exactly one outcome: renewed before expiry, or expired. The server clock at commit decides.
- **Expiry processing:** Each grant and renewal first expires due claims that affect its checks. A scheduled sweep expires claims with no traffic. Both paths write the same audit event.
- **Scope counts:** A scope count is a query over `status = active` rows in the scope. No separate counter exists. The grant transaction holds the count stable until commit.

### Audit

Each accepted operation appends one `claim_event` with type `granted`, `renewed`, `released`, `expired`, or `handoff_released`, plus `terminal_released` for terminal-driven release. Each rejection appends one event with type `rejected` and one reason code from the error table.

The claim audit trail is separate from the Work Graph event history. A rejected claim operation writes no Work Graph event. An accepted claim operation changes no work item field, so it writes no Work Graph event either. It writes only the claim record and its `claim_event`.

Event paths for this specification, complete for the event layer:

```mermaid
flowchart LR
    WG["Work Graph"]
    WF["Workflow Engine"]
    CE["Coordination Engine"]
    INT["Integration Layer"]
    ES["Event System"]
    PW["Personal Workspace"]
    AR["Agent Runtime"]
    WG -->|"state changes, terminal, handoff"| ES
    WF -->|"transition events"| ES
    CE -->|"claim events"| ES
    INT -->|"mapped external events"| ES
    ES -->|"updates"| PW
    ES -->|"deliver to resume"| WF
    ES -->|"terminal and handoff causes"| CE
    ES -->|"new work events"| AR
```

The Policy Engine publishes no work events and subscribes to none in this flow. It receives synchronous eligibility and limit evaluation requests from the Coordination Engine. The front door and the directory publish no work events in this flow.

### Durability

Claim rows and claim events persist before the engine returns success. After a restart, the engine rebuilds active state from rows with `status = active`. A restart does not extend any lease. `expire_due_claims` runs at startup and marks each overdue claim `expired` before the first grant decision.

### Invariants

| ID   | Invariant                                                                                    |
| ---- | -------------------------------------------------------------------------------------------- |
| I-1  | At most one `active` claim exists per work item.                                             |
| I-2  | At most one `active` claim exists per worker.                                                |
| I-3  | Each fencing token is strictly greater than each earlier token for the same work item.       |
| I-4  | A claim grant, renewal, release, or expiry never changes a work item owner.                  |
| I-5  | An active claim exists only on a non-terminal task or action.                                |
| I-6  | An operation under a claim succeeds only with the current fencing token.                     |
| I-7  | An `expired` or `released` claim has no transition out of its state.                         |
| I-8  | Scope counts and participant counts derive from active claim rows. No stored counter exists. |
| I-9  | Each accepted claim operation appends exactly one claim event.                               |
| I-10 | A task claim grants no right over any child action and blocks no child action claim.         |

## Requirements

Each requirement is one testable obligation. `CE-FR-n` references point to `docs/prd/coordination-engine.md`.

### Claims

- **CE-CLM-1:** The Coordination Engine SHALL grant each claim for exactly one task or action. (CE-FR-1, CE-FR-3)
- **CE-CLM-2:** IF a claim names a kind other than task or action, THEN the Coordination Engine SHALL reject the claim. (CE-FR-2)
- **CE-CLM-3:** WHEN a claim request passes every grant condition, the Coordination Engine SHALL create one active claim in one atomic operation. (CE-FR-6)
- **CE-CLM-4:** IF two claim requests arrive at the same time for one work item, THEN the Coordination Engine SHALL accept exactly one request. (CE-FR-7)
- **CE-CLM-5:** IF a work item is terminal, THEN the Coordination Engine SHALL reject a claim on the work item. (CE-FR-8)
- **CE-CLM-6:** IF a work item has an active claim, THEN the Coordination Engine SHALL reject a new claim on the work item. (CE-FR-9)
- **CE-CLM-7:** WHEN the Coordination Engine grants a claim, it SHALL record the participant, the worker, the work item, the lease expiry, and a fencing token. (CE-FR-10)
- **CE-CLM-8:** WHEN the Coordination Engine grants a claim, it SHALL issue a fencing token higher than each earlier token for the work item. (CE-FR-11, CE-FR-26)

### Leases

- **CE-LEASE-1:** The Coordination Engine SHALL set each lease duration from the claim request, subject to a 1 minute minimum and an 8 hour maximum. (CE-FR-12, CE-FR-13)
- **CE-LEASE-2:** WHEN a claim request omits the lease duration, the Coordination Engine SHALL apply a default duration of 15 minutes. (CE-FR-12)
- **CE-LEASE-3:** IF a requested lease exceeds a policy cap, THEN the Coordination Engine SHALL reject the claim request. (CE-FR-14)
- **CE-LEASE-4:** WHEN the holder renews a claim before its lease expiry with the current fencing token, the Coordination Engine SHALL set the lease expiry to the renewal time plus the renewal duration. (CE-FR-15)
- **CE-LEASE-5:** IF a renewal arrives at or after the lease expiry, THEN the Coordination Engine SHALL reject the renewal. (CE-FR-16, CE-FR-17)
- **CE-LEASE-6:** WHEN a lease expires, the Coordination Engine SHALL mark the claim as expired and end the exclusive right. (CE-FR-18)
- **CE-LEASE-7:** WHEN the holder releases a claim with the current fencing token, the Coordination Engine SHALL end the exclusive right. (CE-FR-19)
- **CE-LEASE-8:** The Coordination Engine SHALL use its own clock for each lease decision. (CE-FR-20)
- **CE-LEASE-9:** WHEN a claimed work item becomes terminal, the Coordination Engine SHALL end the active claim on the work item. (CE-FR-21)

### Ownership and recovery

- **CE-OWN-1:** WHEN a claim expires or is released, the Coordination Engine SHALL keep the work item owner unchanged. (CE-FR-22)
- **CE-OWN-2:** WHEN a claim ends, the Coordination Engine SHALL return the work item to the claimable pool of its owner. (CE-FR-23)
- **CE-OWN-3:** WHILE a participant owns a work item, the Coordination Engine SHALL grant a claim on the work item only to that participant. (CE-FR-24)
- **CE-OWN-4:** WHILE a team owns a work item, the Coordination Engine SHALL grant a claim on the work item only to a team member whom policy authorizes. (CE-FR-25)
- **CE-OWN-5:** WHEN the Work Graph accepts a handoff of a claimed work item, the Coordination Engine SHALL release the active claim with reason `ownership_handoff`. (CE-FR-56)
- **CE-OWN-6:** WHILE a work item is blocked, the Coordination Engine SHALL NOT reject a claim on the work item for the blocked condition alone. (CE-FR-57)

### Eligibility and limits

- **CE-ELIG-1:** IF an authenticated context is missing, THEN the Coordination Engine SHALL reject the claim request before eligibility evaluation. (CE-FR-29)
- **CE-ELIG-2:** IF the requesting worker is not registered to act for the participant, THEN the Coordination Engine SHALL reject the claim request. (CE-FR-30)
- **CE-ELIG-3:** The Coordination Engine SHALL evaluate `eligibility(participant, work item, action)` for each claim request. (CE-FR-27)
- **CE-ELIG-4:** WHEN the Coordination Engine evaluates eligibility, it SHALL apply the rule definitions that the Policy Engine owns. (CE-FR-28)
- **CE-ELIG-5:** IF policy denies the claim, THEN the Coordination Engine SHALL reject the claim request. (CE-FR-31)
- **CE-ELIG-6:** IF policy defines no verdict for the claim, THEN the Coordination Engine SHALL reject the claim request. (CE-FR-32)
- **CE-LIM-1:** WHILE claims are active in a policy-defined scope, the Coordination Engine SHALL count the active claims in the scope at grant time. (CE-FR-33)
- **CE-LIM-2:** IF the active claim count in a scope reaches the policy limit for the scope, THEN the Coordination Engine SHALL reject a new claim in the scope. (CE-FR-34)
- **CE-LIM-3:** The Coordination Engine SHALL NOT count approvals toward any claim limit. (CE-FR-35)

### Worker and participant limits

- **CE-WORK-1:** WHILE a worker holds an active claim, the Coordination Engine SHALL reject a claim request from the worker for a different work item. (CE-FR-36)
- **CE-WORK-2:** WHILE a participant holds active claims, the Coordination Engine SHALL reject a claim request that exceeds the policy cap for the participant. (CE-FR-37)

### Stale-worker protection

- **CE-FENCE-1:** WHEN a client acts under a claim, the Coordination Engine SHALL require the current fencing token for the claim. (CE-FR-39)
- **CE-FENCE-2:** IF an operation presents a fencing token that is not current, THEN the Coordination Engine SHALL reject the operation. (CE-FR-40)
- **CE-FENCE-3:** IF a renewal or a release presents a fencing token that is not current, THEN the Coordination Engine SHALL reject the renewal or the release. (CE-FR-41)
- **CE-FENCE-4:** WHEN a client mutates a work item, the Coordination Engine SHALL apply the work item version check that the work model defines. (CE-FR-42)

### Tasks, actions, and teams

- **CE-TASK-1:** The Coordination Engine SHALL use the same claim lifecycle for a claim on a task and a claim on an action. (CE-FR-44)
- **CE-TASK-2:** WHEN a participant holds a claim on a task, the Coordination Engine SHALL grant no right over a child action from that claim. (CE-FR-45)
- **CE-TASK-3:** WHILE a task claim is active, the Coordination Engine SHALL NOT block a claim on a child action of the task. (CE-FR-46)
- **CE-TASK-4:** WHEN a participant acts on a child action, the Coordination Engine SHALL require an active claim on that action. (CE-FR-47)
- **CE-TEAM-1:** The Coordination Engine SHALL NOT create a team-owned action. (CE-FR-49)
- **CE-TEAM-2:** WHEN a team owns a task, the Coordination Engine SHALL route execution of the task to the one member who holds the active claim. (CE-FR-50)
- **CE-TEAM-3:** WHEN a team routes an action to a member, the Coordination Engine SHALL require a handoff to that member before a claim on the action. (CE-FR-51)

### Audit and durability

- **CE-AUD-1:** WHEN the Coordination Engine accepts a claim operation, it SHALL append one audit record with the participant, the worker, the work item, the operation, and the time. (CE-FR-52)
- **CE-AUD-2:** WHEN the Coordination Engine rejects a claim operation, it SHALL record the rejection reason in the audit record. (CE-FR-53)
- **CE-AUD-3:** The Coordination Engine SHALL keep each audit record append-only. (CE-FR-55)
- **CE-DUR-1:** WHILE a participant is offline, the Coordination Engine SHALL keep each claim and its lease state across a restart. (CE-NFR-1)
- **CE-DUR-2:** WHEN the Coordination Engine restarts, it SHALL expire each overdue claim before the first grant decision. (CE-NFR-2)

### Visibility

- **CE-VIEW-1:** WHILE a participant views a claimed work item, the Coordination Engine SHALL show the holder participant, the holder worker, and the lease expiry. (CE-FR-54)

## Acceptance scenarios

| Use case                                  | What it validates                                                       | Coverage          |
| ----------------------------------------- | ----------------------------------------------------------------------- | ----------------- |
| 2.5 Pull request lifecycle                | Maximum concurrent reviewers; minimum approvals outside the engine      | Scenario 5        |
| 2.7 Incident response with lease recovery | Expiry, recovery, stale worker, owner unchanged                         | Scenarios 1 and 4 |
| 2.8 Risk-based release approval           | Deployment claim held; scope limit of one; approvals outside the engine | Scenario 2        |
| Simultaneous claims                       | Atomicity: exactly one grant                                            | Scenario 3        |
| Team-owned task                           | Routing to one member; return to the team pool                          | Scenario 6        |
| Lease bounds                              | Default, minimum, maximum, policy cap, no grace                         | Scenario 7        |
| Ownership handoff during a claim          | Claim released on handoff; new owner claims with a higher token         | Scenario 8        |

### Scenario 1: incident lease recovery (2.7)

Setup: Incident task T is owned by the Incident Responders team. Policy authorizes team members to claim T. Policy scope limit for production incidents is 3 concurrent claims. No participant cap applies beyond one claim per worker.

| Step | Actor                       | Operation                                    | Expected result                                                                                              |
| ---- | --------------------------- | -------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| 1    | On-call engineer, worker W1 | Request a claim on T with a 15 minute lease  | Granted. Token 1. `expires_at` is 15 minutes after grant. T.owner is the team.                               |
| 2    | On-call engineer, worker W1 | Renew at minute 10 with token 1              | Accepted. `expires_at` moves 15 minutes past the renewal time.                                               |
| 3    | On-call engineer, worker W1 | Go offline. Send no renewal.                 | The lease expires at `expires_at`. The claim is `expired` with reason `lease_expired`. T.owner is unchanged. |
| 4    | Second responder, worker W2 | Request a claim on T at expiry plus 1 minute | Granted. Token 2. T.owner is unchanged.                                                                      |
| 5    | On-call engineer, worker W1 | Send an action with token 1                  | Rejected with `stale_fencing_token`.                                                                         |

### Scenario 2: risk-based release approval (2.8)

Setup: Deployment action D1 and deployment action D2 are each owned by a database administrator. Policy scope `production-deployment` allows 1 concurrent claim. Policy requires 2 approvals for D1 and D2. The Workflow Engine tracks approvals. Neither approval count is a claim count.

| Step | Actor                               | Operation                                                  | Expected result                                                                                        |
| ---- | ----------------------------------- | ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| 1    | Database administrator A, worker W1 | Request a claim on D1                                      | Granted. Token 1 for D1. Scope `production-deployment` count is 1.                                     |
| 2    | Database administrator B, worker W2 | Request a claim on D2                                      | Rejected with `scope_limit_exceeded`. D2 has no active claim.                                          |
| 3    | Approvers, via Workflow Engine      | Record approval 1 and approval 2 for D1                    | Approval progress is 2 of 2. Claim state for D1 is unchanged.                                          |
| 4    | Database administrator A, worker W1 | Complete D1 with token 1 and the current work item version | D1 is `done`. The claim ends as `released` with reason `work_item_terminal`. Scope count returns to 0. |
| 5    | Database administrator B, worker W2 | Request a claim on D2                                      | Granted. Token 1 for D2.                                                                               |

### Scenario 3: simultaneous claims

Setup: Action A is owned by Participant P. Workers W1 and W2 both act for P. Both requests carry an authenticated context for P and a valid worker binding.

| Step | Actor     | Operation                             | Expected result                                                                                                           |
| ---- | --------- | ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| 1    | Worker W1 | Request a claim on A                  | One of step 1 and step 2 is granted. The granted claim is the only `active` row for A.                                    |
| 2    | Worker W2 | Request a claim on A at the same time | The other request is rejected with `already_claimed`. Exactly one request succeeds.                                       |
| 3    | Observer  | Read claim state for A                | One active claim exists. Its token is the only token issued for A. Two audit events exist: one `granted`, one `rejected`. |

### Scenario 4: stale worker

Setup: Action A is owned by Participant P. Worker W1 holds claim token 1. The lease expires. Worker W2, also for P, claims A and receives token 2.

| Step | Actor     | Operation                                                 | Expected result                                                  |
| ---- | --------- | --------------------------------------------------------- | ---------------------------------------------------------------- |
| 1    | Worker W1 | Renew claim token 1 after expiry                          | Rejected with `claim_expired`. The claim record stays `expired`. |
| 2    | Worker W1 | Complete A with token 1 and the current work item version | Rejected with `stale_fencing_token`. A.state is unchanged.       |
| 3    | Worker W2 | Complete A with token 2 and the current work item version | Accepted, subject to work model rules.                           |

### Scenario 5: review concurrency (2.5)

Setup: Review actions R1 and R2 are each owned by one reviewer. Policy scope `pull-request-review` allows 1 concurrent claim. Policy requires 2 approvals for the pull request. The Workflow Engine tracks approvals.

| Step | Actor      | Operation                            | Expected result                                                                                                                     |
| ---- | ---------- | ------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------- |
| 1    | Reviewer 1 | Claim R1                             | Granted. Scope count is 1.                                                                                                          |
| 2    | Reviewer 2 | Claim R2                             | Rejected with `scope_limit_exceeded`.                                                                                               |
| 3    | Reviewer 1 | Release R1 after submitting a review | Claim ends. Scope count returns to 0. Approval progress advances in the Workflow Engine. The release does not count as an approval. |
| 4    | Reviewer 2 | Claim R2                             | Granted.                                                                                                                            |

### Scenario 6: team task routing

Setup: Task T is owned by Team Alpha. Members M1 and M2 are authorized by policy to claim T.

| Step | Actor         | Operation                     | Expected result                                                                 |
| ---- | ------------- | ----------------------------- | ------------------------------------------------------------------------------- |
| 1    | M1, worker W1 | Claim T                       | Granted. Token 1. T.owner is Team Alpha.                                        |
| 2    | M2, worker W2 | Claim T                       | Rejected with `already_claimed`. M2 is eligible but the item is claimed.        |
| 3    | System clock  | Lease expires with no renewal | Claim is `expired`. T returns to the team claimable pool. T.owner is unchanged. |
| 4    | M2, worker W2 | Claim T                       | Granted. Token 2.                                                               |

### Scenario 7: lease bounds

Setup: Action A is owned by Participant P. Policy sets a lease cap of 60 minutes.

| Step | Actor     | Operation                                                                               | Expected result                                               |
| ---- | --------- | --------------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| 1    | Worker W1 | Request a claim with no duration                                                        | Granted with a 15 minute lease.                               |
| 2    | Worker W1 | Release the claim, then request a 30 second lease                                       | Rejected with `lease_out_of_bounds`. No claim is created.     |
| 3    | Worker W1 | Request a 2 hour lease                                                                  | Rejected with `lease_above_policy_cap`.                       |
| 4    | Worker W1 | Request a 9 hour lease                                                                  | Rejected with `lease_out_of_bounds`.                          |
| 5    | Worker W1 | Claim with a 15 minute lease. Renew at expiry minus 1 second with a 15 minute duration. | Renewal accepted. New expiry is 15 minutes after the renewal. |
| 6    | Worker W1 | Renew at the new expiry exactly                                                         | Rejected with `claim_expired`. No grace applies.              |

### Scenario 8: handoff during a claim

Setup: Action A is owned by Participant P. Worker W1 holds claim token 1 for P.

| Step | Actor                    | Operation                                                         | Expected result                                                             |
| ---- | ------------------------ | ----------------------------------------------------------------- | --------------------------------------------------------------------------- |
| 1    | Participant P            | Hand off A to Participant Q with a reason and a requested outcome | A.owner is Q. The claim ends as `released` with reason `ownership_handoff`. |
| 2    | Worker W1                | Act on A with token 1                                             | Rejected with `stale_fencing_token`.                                        |
| 3    | Participant Q, worker W2 | Claim A                                                           | Granted with token 2.                                                       |

In every scenario, each accepted claim operation appends one claim event, and each rejected claim operation appends one rejection event and changes no claim state.

## Implementation plan

This specification defines no code. A future implementation follows these steps:

1. Review this EDD and the companion PRD. Approve the claim lifecycle and the error codes.
2. Choose the platform code location outside `agents/` and record it in the repository.
3. Define the front door authenticated-context contract, so each engine receives the same participant context.
4. Define the identity and team directory query contract for worker binding, membership, and role facts.
5. Define the synchronous rule-definition contract with the Policy Engine for scopes, limits, caps, and required roles.
6. Implement claim records, claim events, and the constraints in the data model.
7. Implement `request_claim` with expiry processing and atomic grant.
8. Implement renewal, release, terminal release, and handoff release.
9. Add the unit tests, concurrency tests, and scenario tests from the testing strategy.
10. Add metrics derived from claim records and claim events.
11. Update `docs/glossary.md` with the terms this specification fixes, after approval.
12. Update the vision architecture with diagrams that show the front door, the directory, and event paths. This step is done in `docs/vision.md` Section 3, as a separate change. This revision of the EDD records the synchronous policy-delivery decision from that update.

## Testing strategy

- **Unit tests:** one test for each CE requirement and one test for each invariant I-1 to I-10.
- **Lifecycle tests:** grant, renew, release, expiry, terminal release, handoff release, and each rejected transition.
- **Atomicity tests:** two simultaneous grants on one item produce one success and one `already_claimed` rejection. Concurrent grants issue distinct fencing tokens.
- **Lease tests:** default duration, minimum, maximum, policy cap, renewal before expiry, renewal at expiry, and no grace.
- **Eligibility tests:** missing context, unbound worker, wrong owner, unauthorized team member, policy deny, and policy undefined.
- **Limit tests:** participant cap, worker invariant, scope limit for reviewers, and scope limit for deployments.
- **Fencing tests:** stale token on renewal, on release, and on an action. Current version with a stale token still fails.
- **Version tests:** a mutation with a stale work item version fails even with a current fencing token.
- **Task and action tests:** a task claim grants no child rights, blocks no child claim, and a child action requires its own claim.
- **Property tests:** for each work item, at most one active claim exists. Fencing tokens per item are strictly increasing. Owner fields change only through handoff operations.
- **Scenario tests:** the eight scenarios above, run against the operations interface.
- **Durability tests:** restart the engine with active and overdue claims. Active claims keep their expiry. Overdue claims become `expired` before the first grant.
- **Contract tests:** each rejection returns one reason code, changes no state, and appends one rejection event.

## Observability and operations

### Metrics

- `claims_active`
  - Type: gauge.
  - Meaning: the number of claims with status `active`, labeled by work item kind and policy scope.
  - Why: it shows current coordination load and detects claim leaks after expiry failures.
  - Source: claim records with `status = active`.
- `claim_grants_total`
  - Type: counter.
  - Meaning: the number of grant attempts, labeled by outcome and reason code.
  - Why: it separates normal contention from eligibility or limit misconfiguration. A rise in `already_claimed` shows contention. A rise in `policy_undefined` shows a rule gap.
  - Source: claim events of type `granted` and `rejected`.
- `claim_expiries_total`
  - Type: counter.
  - Meaning: the number of claims ended by lease expiry, labeled by work item kind.
  - Why: it shows recovery load and workers that stop renewing.
  - Source: claim events of type `expired`.
- `stale_token_rejections_total`
  - Type: counter.
  - Meaning: the number of operations rejected with `stale_fencing_token`.
  - Why: it detects stopped workers that resume and write stale results.
  - Source: claim events with reason code `stale_fencing_token`.
- `claim_hold_seconds`
  - Type: histogram.
  - Meaning: the duration from grant to claim end, for ended claims.
  - Why: it shows whether leases match real work durations. Long tails indicate leases that are too long or workers that forget to release.
  - Source: claim records with `granted_at` and `ended_at`.

Metric rules:

- Derive each metric from claim records or claim events. Do not keep a second counter that can drift.
- Keep high-cardinality values such as work item IDs and worker IDs out of metric labels. Use events and traces for them.
- A gauge is a current value. Aggregations are query-time operations. Use `rate` or `increase` for a counter in dashboards and alerts.

### Logs and alerts

- Logs: one entry for each rejected claim operation with the reason code, participant, and worker.
- Alerts: none in v1. Add an alert when a deployed service exists. Candidate alerts: a spike in `policy_undefined`, a spike in stale token rejections, or active claims with expiry in the past.

### Runbook

- To explain who holds an item, read the active claim for the work item and its lease expiry.
- To explain a rejection, read the latest claim event for the work item and its reason code.
- To explain a missing claim after expiry, read the `expired` event and the lease expiry it records.
- To rebuild claim state, replay claim records and claim events in grant order per work item.

## Risks and mitigations

| Risk                                                    | Impact                                         | Mitigation                                                                                                                                                         |
| ------------------------------------------------------- | ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Eligibility evaluation diverges from policy definitions | A claim is granted under a stale rule          | Read rule definitions at evaluation time. Version each rule set. CE-ELIG-4 tests the current version.                                                              |
| Policy verdict goes stale before the grant commits      | Two grants pass evaluation; one must fail      | Recheck dynamic conditions inside the grant transaction. CE-CLM-3, CE-CLM-4.                                                                                       |
| Clock skew expires a live lease                         | Recovery claim interrupts active work          | Server clock is authoritative. Clients renew at half the lease. Fencing tokens reject the displaced worker safely. Revisit the no-grace rule with deployment data. |
| Claim hoarding starves a team                           | One participant holds many leases              | One claim per worker invariant. Policy participant cap. CE-WORK-1, CE-WORK-2.                                                                                      |
| A stopped worker resumes and writes                     | Stale results overwrite recovery work          | Fencing token on each claim operation. CE-FENCE-1 to CE-FENCE-3.                                                                                                   |
| Handoff during a claim strands the new owner            | The new owner waits for expiry                 | Handoff releases the claim. CE-OWN-5, Scenario 8.                                                                                                                  |
| The front door and directory are undesigned components  | Authentication and roster contracts stay vague | This EDD names the responsibilities and owners. The contracts are implementation-plan steps 3 and 4.                                                               |
| Scope limits are misconfigured                          | Reviews serialize or deployments collide       | Policy defines each limit. Claim events record each `scope_limit_exceeded` rejection for diagnosis.                                                                |

## Definition of done

- [ ] Each CE requirement has at least one test. (CE-CLM-1 to CE-VIEW-1)
- [ ] WHEN two workers request a claim on one work item at the same time, the Coordination Engine SHALL accept exactly one request.
- [ ] WHEN a worker does not renew a lease, the Coordination Engine SHALL expire the claim and keep the work item owner unchanged.
- [ ] WHEN a claim expires on an incident task, the Coordination Engine SHALL grant a claim on the task to an authorized responder with a higher fencing token.
- [ ] WHILE a deployment claim is active in a scope with a limit of one, the Coordination Engine SHALL reject a second deployment claim in the scope.
- [ ] WHEN a stale worker presents a superseded fencing token, the Coordination Engine SHALL reject the operation.
- [ ] WHEN active claims in a review scope reach the policy limit, the Coordination Engine SHALL reject a new claim in the scope.
- [ ] WHEN the Work Graph accepts a handoff of a claimed work item, the Coordination Engine SHALL release the active claim.
- [ ] Markdown lint passes.
- [ ] A human reviewer approves the design.

## Coverage trace

| PRD item             | EDD contract                                 | Scenario         |
| -------------------- | -------------------------------------------- | ---------------- |
| CE-FR-1 to CE-FR-5   | CE-CLM-1, CE-CLM-2, invariants I-1, I-5      | 1, 6             |
| CE-FR-6 to CE-FR-11  | CE-CLM-3 to CE-CLM-8                         | 3                |
| CE-FR-12 to CE-FR-21 | CE-LEASE-1 to CE-LEASE-9                     | 1, 7             |
| CE-FR-22 to CE-FR-26 | CE-OWN-1 to CE-OWN-4                         | 1, 4, 6          |
| CE-FR-27 to CE-FR-35 | CE-ELIG-1 to CE-ELIG-6, CE-LIM-1 to CE-LIM-3 | 2, 5             |
| CE-FR-36 to CE-FR-38 | CE-WORK-1, CE-WORK-2, invariant I-2          | 3, 6             |
| CE-FR-39 to CE-FR-43 | CE-FENCE-1 to CE-FENCE-4                     | 4                |
| CE-FR-44 to CE-FR-48 | CE-TASK-1 to CE-TASK-4, invariant I-10       | 1, 2             |
| CE-FR-49 to CE-FR-51 | CE-TEAM-1 to CE-TEAM-3                       | 6                |
| CE-FR-56, CE-FR-57   | CE-OWN-5, CE-OWN-6, claim lifecycle section  | 8                |
| CE-FR-52 to CE-FR-55 | CE-AUD-1 to CE-AUD-3                         | 3                |
| CE-NFR-1 to CE-NFR-6 | CE-DUR-1, CE-DUR-2, concurrency section      | Durability tests |
| CE-AC-1 to CE-AC-10  | Requirements and scenarios above             | 1 to 8           |

## Decisions

| Decision               | Choice                                                           | Alternative rejected                                         | Reason                                                                         | Revisit condition                    |
| ---------------------- | ---------------------------------------------------------------- | ------------------------------------------------------------ | ------------------------------------------------------------------------------ | ------------------------------------ |
| Claimable kinds        | Task and action                                                  | Actions only; any kind                                       | 2.7 and 2.8 claim container-level items. `agent_run` never owns work.          | A new kind gains a claim contract    |
| Claim scope            | One work item                                                    | Review slot; whole queue                                     | Counting active claims enforces limits without a second resource type.         | Fairness needs slot claims           |
| Lease bounds           | 15 minute default; 1 minute to 8 hours; policy cap               | Fixed duration; unbounded                                    | Recovery speed versus renewal traffic. Work varies by item.                    | Operational data                     |
| Renewal grace          | None                                                             | Grace window                                                 | A grace window delays recovery and complicates the expiry instant.             | Clock skew data                      |
| Owner after expiry     | Unchanged                                                        | Clear owner; transfer owner                                  | Expiry is a claim event, not a handoff. Owner invariant I-1 in the work model. | A use case needs expiry transfer     |
| Eligibility hosting    | Coordination Engine evaluates; Policy Engine defines rules       | Policy Engine evaluates; separate component                  | Evaluation sits in the claim path. Rules stay with one owner.                  | Divergence or latency data           |
| Authentication         | Shared front door                                                | Coordination Engine verifies per claim                       | One authentication implementation serves all engines.                          | No front door in a deployment        |
| Team-owned actions     | None                                                             | Team owner plus member claim                                 | Work model decision. A team routes actions by handoff.                         | Work model reverses                  |
| Stale protection       | Fencing token plus work item version                             | Either one alone                                             | Each guards a failure the other misses.                                        | Incident data                        |
| Claims per participant | One per worker; policy cap per participant; no universal default | Global one per participant; unlimited; universal default cap | The worker is the execution unit. Attention load is policy.                    | Hoarding or starvation data          |
| Task claim cascade     | None. Exact item only.                                           | Umbrella claim over children                                 | Delegation must stay possible under a container claim.                         | Atomic child reservation requirement |
| Handoff during claim   | Releases the claim                                               | Claim survives handoff; handoff rejected                     | Eligibility depends on the owner. Stranding the new owner is worse.            | Handoff-during-claim frequency data  |

## Open questions

1. Resolved by the vision diagram follow-up: the shared platform front door is a separate, proposed component in `docs/vision.md` Section 3. The authenticated-context contract remains implementation-plan step 3.
2. Who owns delegation records and periods? Vision use case 2.2 needs them. Eligibility can apply delegation rules only after an owner exists. Defer to a delegation specification.
3. Who owns the unified audit trail? The Work Graph event history, the claim audit records, and Event System delivery are three mechanisms. Vision Section 5 requires one audit log for each human action and each agent action. Define the owner and the join between these records in a later specification.
4. How does a deployment map a single sign-on provider to teams, roster, and membership? Vision Section 3 permits provisional sourcing from a provider such as AWS Cognito or Microsoft Entra. A provider supplies credentials and group claims. It does not supply worker registration. Define the mapping and the worker registration owner in the directory contract (implementation-plan step 4).
5. How does a handoff or terminal cause reach the Coordination Engine? This EDD requires claim release in the same logical transaction as the accepted handoff. The event flow delivers the cause through the Event System. Define the delivery transaction in the implementation, or revise the atomicity contract.
6. Which path does Event System reconciliation use? Vision requires reconciliation when connected-system state differs from the Work Graph. No event path yet connects the Event System to the Integration Layer for this duty. Define the path in an Event System specification.

---

_Original request (preserved in `docs/prd/coordination-engine.md`):_ Draft the Coordination Engine PRD and EDD from interview decisions. Cover claims, leases, limits, and stale-worker protection. Prove scenarios 2.7, 2.8, and simultaneous claims.
