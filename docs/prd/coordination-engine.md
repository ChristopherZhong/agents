# Atomic claims and leases

## Purpose

This document defines the product behavior of the Coordination Engine. It states how a participant obtains an exclusive right to act on a work item, how a lease limits that right, and how the right ends. It is the product contract for the engineering design in `docs/edd/coordination-engine.md`.

A claim is not an owner. Ownership stays on the work item in the Work Graph. A claim is a temporary right to act. The Coordination Engine grants each claim to one participant. One worker holds the claim at a time. A worker is a process, not a person.

## Problem and context

- Two participants can act on one work item at the same time.
- Two workers of one participant can act on one work item at the same time.
- A worker can stop without notice. No other worker can safely take over.
- A stopped worker can resume later and write stale results.
- A team queue has no rule that routes one item to one member.
- A review can exceed the configured number of concurrent reviewers.
- An owner and the participant who must act now are conflated with the worker who acts.

## Goals

- **G-1:** At most one active claim exists for one work item at any time.
- **G-2:** Exactly one of two simultaneous claims on one work item succeeds.
- **G-3:** A claim on a work item whose worker stopped becomes recoverable after lease expiry, with no change of owner.
- **G-4:** A stale worker cannot renew, release, or act under a superseded claim.
- **G-5:** Policy defines each concurrency limit. The Coordination Engine enforces each limit at grant time.
- **G-6:** The acceptance scenarios for vision use cases 2.7 and 2.8 pass end to end.

The acceptance criteria test each goal.

## Non-goals

- Ownership and handoffs. The Work Graph owns both.
- Team-owned actions. The work model forbids them in v1.
- Policy rule definitions. The Policy Engine owns them.
- Authentication. A shared platform front door owns it.
- Team membership records. An identity and team directory owns them.
- Minimum approvals. Policy defines the count. The Workflow Engine tracks progress.
- Workflow transitions, agent execution, and connectors.
- Implementation code. This specification defines behavior only.

## Users and roles

- **Participant:** a human or an authorized agent. A participant can own work and can hold claims.
- **Worker:** a process that acts for one participant. A worker holds at most one active claim.
- **Work item owner:** the participant or team recorded in the Work Graph.
- **Team member:** a participant on the roster of a team.
- **Front door:** the shared platform entry point that authenticates each caller.
- **Policy author:** a person who defines rules and limit values for a team or workflow.

## Functional requirements

### Claim target and scope

- **CE-FR-1:** The Coordination Engine SHALL accept a claim on a task or an action.
- **CE-FR-2:** The Coordination Engine SHALL reject a claim on any other work item kind in v1.
- **CE-FR-3:** WHEN a participant requests a claim, the Coordination Engine SHALL grant the claim for exactly one work item.
- **CE-FR-4:** The Coordination Engine SHALL NOT grant a claim over a queue or over a review slot.
- **CE-FR-5:** WHILE a claim is active, the Coordination Engine SHALL treat the claim as exclusive for its work item.

### Grant and atomicity

- **CE-FR-6:** WHEN a claim request meets every grant condition, the Coordination Engine SHALL create one active claim in one atomic operation.
- **CE-FR-7:** IF two claim requests arrive at the same time for one work item, THEN the Coordination Engine SHALL accept exactly one request and reject each other request.
- **CE-FR-8:** IF a work item is terminal, THEN the Coordination Engine SHALL reject a claim on the work item.
- **CE-FR-9:** IF a work item has an active claim, THEN the Coordination Engine SHALL reject a new claim on the work item.
- **CE-FR-10:** WHEN the Coordination Engine grants a claim, it SHALL record the participant, the worker, the work item, the lease expiry, and a fencing token.
- **CE-FR-11:** WHEN the Coordination Engine grants a claim, it SHALL issue a fencing token higher than each earlier token for the work item.

### Lease, renewal, release, and expiry

- **CE-FR-12:** The Coordination Engine SHALL set each lease duration from the claim request, subject to the bounds in the lease table.
- **CE-FR-13:** IF a requested lease duration is below the minimum or above the maximum, THEN the Coordination Engine SHALL reject the claim request.
- **CE-FR-14:** IF policy sets a lease cap below the requested duration, THEN the Coordination Engine SHALL reject the claim request.
- **CE-FR-15:** WHEN the holder renews a claim before its lease expiry, the Coordination Engine SHALL set the lease expiry to the renewal time plus the renewal duration.
- **CE-FR-16:** IF a renewal arrives after the lease expiry, THEN the Coordination Engine SHALL reject the renewal.
- **CE-FR-17:** The Coordination Engine SHALL apply no grace period to renewal after lease expiry.
- **CE-FR-18:** WHEN a lease expires, the Coordination Engine SHALL mark the claim as expired and end the exclusive right.
- **CE-FR-19:** WHEN the holder releases a claim, the Coordination Engine SHALL end the exclusive right and record the release.
- **CE-FR-20:** The Coordination Engine SHALL use its own clock as the authoritative time for each lease decision.
- **CE-FR-21:** WHEN a claimed work item becomes terminal, the Coordination Engine SHALL end the active claim on the work item.

| Lease attribute      | Value                                                  |
| -------------------- | ------------------------------------------------------ |
| Default duration     | 15 minutes                                             |
| Minimum duration     | 1 minute                                               |
| Maximum duration     | 8 hours                                                |
| Policy cap           | A policy value below the maximum, when policy sets one |
| Renewal grace period | None                                                   |

### Ownership on expiry and recovery

- **CE-FR-22:** WHEN a claim expires or is released, the Coordination Engine SHALL keep the owner of the work item unchanged.
- **CE-FR-23:** WHEN a claim ends, the Coordination Engine SHALL return the work item to the claimable pool of its owner.
- **CE-FR-24:** WHILE a participant owns a work item, the Coordination Engine SHALL grant a claim on the work item only to that participant.
- **CE-FR-25:** WHILE a team owns a work item, the Coordination Engine SHALL grant a claim on the work item only to a team member whom policy authorizes for the claim.
- **CE-FR-26:** WHEN a participant claims a work item again after expiry, the Coordination Engine SHALL issue a higher fencing token than the expired claim held.

### Eligibility and limits

- **CE-FR-27:** The Coordination Engine SHALL evaluate `eligibility(participant, work item, action)` for each claim request.
- **CE-FR-28:** WHEN the Coordination Engine evaluates eligibility, it SHALL apply the rule definitions that the Policy Engine owns.
- **CE-FR-29:** IF an authenticated context is missing, THEN the Coordination Engine SHALL reject the claim request before eligibility evaluation.
- **CE-FR-30:** IF the requesting worker is not registered to act for the participant, THEN the Coordination Engine SHALL reject the claim request.
- **CE-FR-31:** IF policy denies the claim, THEN the Coordination Engine SHALL reject the claim request.
- **CE-FR-32:** IF policy defines no verdict for the claim, THEN the Coordination Engine SHALL reject the claim request.
- **CE-FR-33:** WHILE claims are active in a policy-defined scope, the Coordination Engine SHALL count the active claims in the scope at grant time.
- **CE-FR-34:** IF the active claim count in a scope reaches the policy limit for the scope, THEN the Coordination Engine SHALL reject a new claim in the scope.
- **CE-FR-35:** The Coordination Engine SHALL NOT count approvals toward any claim limit.

| Limit                                     | Definition owner                              | Enforcement                                              |
| ----------------------------------------- | --------------------------------------------- | -------------------------------------------------------- |
| Maximum concurrent reviewers              | Policy Engine                                 | Coordination Engine counts active claims                 |
| Maximum concurrent deployments in a scope | Policy Engine                                 | Coordination Engine counts active claims                 |
| Maximum active claims per participant     | Policy Engine                                 | Coordination Engine counts active claims per participant |
| Lease duration cap                        | Policy Engine                                 | Coordination Engine validates each request               |
| Minimum approvals                         | Policy Engine defines; Workflow Engine tracks | Coordination Engine does not enforce                     |

### Worker and participant limits

- **CE-FR-36:** WHILE a worker holds an active claim, the Coordination Engine SHALL reject a claim request from the worker for a different work item.
- **CE-FR-37:** WHILE a participant holds active claims, the Coordination Engine SHALL reject a claim request that exceeds the policy cap for the participant.
- **CE-FR-38:** IF policy defines no cap for a participant, THEN the Coordination Engine SHALL apply only the one-claim-per-worker invariant to the participant.

### Stale-worker protection

- **CE-FR-39:** WHEN a client acts under a claim, the Coordination Engine SHALL require the current fencing token for the claim.
- **CE-FR-40:** IF an operation presents a fencing token that is not current, THEN the Coordination Engine SHALL reject the operation.
- **CE-FR-41:** IF a renewal or a release presents a fencing token that is not current, THEN the Coordination Engine SHALL reject the renewal or the release.
- **CE-FR-42:** WHEN a client mutates a work item, the Coordination Engine SHALL apply the work item version check that the work model defines.
- **CE-FR-43:** The Coordination Engine SHALL treat a rejected operation as no state change.

### Tasks and actions

- **CE-FR-44:** The Coordination Engine SHALL use the same claim lifecycle for a claim on a task and a claim on an action.
- **CE-FR-45:** WHEN a participant holds a claim on a task, the Coordination Engine SHALL grant no right over a child action from that claim.
- **CE-FR-46:** WHILE a task claim is active, the Coordination Engine SHALL NOT block a claim on a child action of the task.
- **CE-FR-47:** WHEN a participant acts on a child action, the Coordination Engine SHALL require an active claim on that action.
- **CE-FR-48:** WHEN a participant holds a claim on a task owned by a team, the Coordination Engine SHALL record the claiming member as the holder participant.

### Team routing

- **CE-FR-49:** The Coordination Engine SHALL NOT create a team-owned action.
- **CE-FR-50:** WHEN a team owns a task, the Coordination Engine SHALL route execution of the task to the one member who holds the active claim.
- **CE-FR-51:** WHEN a team routes an action to a member, the Coordination Engine SHALL require a handoff to that member before a claim on the action.

### Ownership transitions

- **CE-FR-56:** WHEN the Work Graph accepts a handoff of a claimed work item, the Coordination Engine SHALL release the active claim on the work item.
- **CE-FR-57:** WHILE a work item is blocked, the Coordination Engine SHALL NOT reject a claim on the work item for the blocked condition alone.

### Audit and visibility

- **CE-FR-52:** WHEN the Coordination Engine accepts a claim operation, it SHALL append one audit record with the participant, the worker, the work item, the operation, and the time.
- **CE-FR-53:** WHEN the Coordination Engine rejects a claim operation, it SHALL record the rejection reason in the audit record.
- **CE-FR-54:** WHILE a participant views a claimed work item, the Coordination Engine SHALL show the holder participant, the holder worker, and the lease expiry.
- **CE-FR-55:** The Coordination Engine SHALL keep each audit record append-only.

## Non-functional requirements

- **CE-NFR-1:** WHILE a participant is offline, the Coordination Engine SHALL keep each claim and its lease state across a restart.
- **CE-NFR-2:** WHEN the Coordination Engine restarts, it SHALL recompute each expired claim from the persisted lease expiry.
- **CE-NFR-3:** The Coordination Engine SHALL enforce identity, role, team, and project boundaries for each claim request.
- **CE-NFR-4:** The Coordination Engine SHALL NOT store a participant credential.
- **CE-NFR-5:** WHEN a claim request arrives, the Coordination Engine SHALL complete the grant or rejection as one atomic decision.
- **CE-NFR-6:** The Coordination Engine SHALL keep each claim grant durable before it returns success to the caller.

## Acceptance criteria

- [ ] **CE-AC-1:** WHEN two workers request a claim on one work item at the same time, the Coordination Engine SHALL accept exactly one request and reject each other request.
- [ ] **CE-AC-2:** WHEN a worker does not renew a lease, the Coordination Engine SHALL expire the claim at the lease expiry and keep the work item owner unchanged.
- [ ] **CE-AC-3:** WHEN a claim expires on an incident task, the Coordination Engine SHALL grant a claim on the task to another authorized responder with a higher fencing token. This criterion tests vision use case 2.7.
- [ ] **CE-AC-4:** WHILE a deployment claim is active, the Coordination Engine SHALL reject a second deployment claim in the same policy scope. This criterion tests vision use case 2.8.
- [ ] **CE-AC-5:** WHEN a stale worker presents a superseded fencing token, the Coordination Engine SHALL reject the operation.
- [ ] **CE-AC-6:** WHEN a worker holding one active claim requests a claim on a different work item, the Coordination Engine SHALL reject the second request.
- [ ] **CE-AC-7:** WHEN active claims in a review scope reach the policy limit, the Coordination Engine SHALL reject a new claim in the scope. This criterion tests vision use case 2.5.
- [ ] **CE-AC-8:** WHEN a claim ends on a team-owned task, the Coordination Engine SHALL return the task to the team claimable pool with the team as owner.
- [ ] **CE-AC-9:** WHEN a participant releases a claim, the Coordination Engine SHALL permit a new claim on the work item.
- [ ] **CE-AC-10:** WHEN the Coordination Engine accepts or rejects a claim operation, it SHALL append an audit record for the operation.

## Acceptance scenarios

Scenario details, steps, and expected results are in `docs/edd/coordination-engine.md`.

| Scenario                    | Vision use case     | What it validates                                                                                |
| --------------------------- | ------------------- | ------------------------------------------------------------------------------------------------ |
| Incident lease recovery     | 2.7                 | Expiry, owner unchanged, recovery claim, higher fencing token                                    |
| Risk-based release approval | 2.8                 | Deployment claim held to completion, second claim rejected, minimum approvals outside the engine |
| Simultaneous claims         | New                 | Exactly one of two simultaneous claims succeeds                                                  |
| Stale worker                | 2.7                 | Superseded fencing token rejected for renewal and for action                                     |
| Review concurrency          | 2.5                 | Policy limit on concurrent reviewers enforced by claim count                                     |
| Team task routing           | Work model deferral | One member holds a team-owned task; expiry returns it to the team pool                           |
| Lease bounds                | 2.7 and 2.8         | Default, minimum, maximum, policy cap, and no-grace renewal                                      |
| Handoff during a claim      | Work model          | Claim released on handoff; new owner claims with a higher token                                  |

## Coverage

| Vision use case                           | Coordination Engine coverage                                                                                                                                          |
| ----------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2.1 Cross-person blockers and handoffs    | Out of scope. The Work Graph owns blockers and handoffs. Claims do not change either.                                                                                 |
| 2.2 Delegation during leave               | Partial. Eligibility applies policy rules. Delegation records and periods are out of scope.                                                                           |
| 2.3 Follow-the-sun handoff                | Partial. A claim gives one worker exclusive action. Handoff context stays in the Work Graph.                                                                          |
| 2.4 Start-of-day personal agenda          | Out of scope. Views belong to the Personal Workspace and the Work Graph.                                                                                              |
| 2.5 Pull request lifecycle                | Partial. Maximum concurrent reviewers is enforced here. Minimum approvals and review workflow are not.                                                                |
| 2.6 Multidisciplinary design review       | Partial. Each reviewer action is separately claimable. Blocker semantics stay in the Work Graph.                                                                      |
| 2.7 Incident response with lease recovery | In scope. Claim, lease, expiry, recovery, and stale-worker rejection.                                                                                                 |
| 2.8 Risk-based release approval           | Partial. The deployment claim and its scope limit are in scope. Risk classification, required roles as rules, and minimum approvals are Policy and Workflow concerns. |
| 2.9 New-hire onboarding                   | Partial. Each provisioning action is separately claimable by its owner. Dependencies stay in the Work Graph.                                                          |

## Product decisions

| Decision                    | Choice                                                                                                    | Revisit condition                                                           |
| --------------------------- | --------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| Claimable kinds             | Task and action in v1                                                                                     | A new kind gains a claim contract in its own specification                  |
| Claim scope                 | One work item per claim                                                                                   | A use case needs slot or queue claims with fairness rules                   |
| Lease duration              | Default 15 minutes; range 1 minute to 8 hours; policy cap allowed                                         | Operational data shows the range blocks a named use case                    |
| Renewal grace               | None. Server clock is authoritative.                                                                      | Clock skew causes material false expiries in deployment data                |
| Owner after expiry          | Unchanged. Item returns to the owner pool.                                                                | A use case needs expiry to transfer ownership, with a recorded handoff      |
| Team-owned actions          | None. The engine cannot route a team-owned action.                                                        | The work model reverses its decision and defines team-owned actions         |
| Team-owned tasks            | An authorized member claims the task.                                                                     | Team claim fairness needs a queue claim                                     |
| Identity and team directory | One external dependency, two logical responsibilities                                                     | A deployment needs separate identity and team components                    |
| Membership definition       | Directory owns roster and definition. Policy owns the verdict rule.                                       | Membership semantics move into policy configuration                         |
| Eligibility hosting         | Coordination Engine evaluates. Policy Engine defines rules.                                               | Evaluation latency or divergence forces a separate component                |
| Authentication              | Shared platform front door. Coordination Engine checks worker binding only.                               | A deployment has no front door and engines authenticate at each entry point |
| Limits                      | Policy defines values. Coordination Engine enforces counts atomically.                                    | A limit needs enforcement in a component other than the claim path          |
| Minimum approvals           | Outside the Coordination Engine                                                                           | Approval counting must become atomic with a claim                           |
| Stale-worker protection     | Fencing token for claim operations; work item version for mutations                                       | A third mechanism proves necessary in incident data                         |
| Claims per participant      | One per worker invariant; policy cap per participant                                                      | Usage data shows hoarding or starvation under the cap model                 |
| Task and action claims      | One protocol. Kind-specific eligibility and effects. A task claim neither grants nor blocks child claims. | A container claim must reserve or delegate child actions atomically         |
| Handoff during a claim      | Releases the active claim                                                                                 | Handoff-during-claim frequency data shows stranding or churn                |

### Team-owned actions stay out of scope

The work model forbids team-owned actions in v1. Each action owner is one participant. This specification keeps that decision. Consequently, the Coordination Engine cannot route a team-owned action to one member. No such work item exists.

The engine routes execution at the task level instead. A team owns a task. One authorized member claims the task. The claim routes execution to that member for the lease period. For an action, the team hands the action off to one member. That member then claims the action.

Revisit only if the work model defines team-owned actions. A claim by one member would then route the action without an ownership transfer. Do not create team-owned actions in the Coordination Engine alone.

### Minimum approvals stay outside the engine

Vision use cases 2.5 and 2.8 require teams to configure minimum approvals and maximum concurrent reviewers as separate settings. Only the second belongs here.

- Maximum concurrent reviewers limits simultaneous claims. The Coordination Engine counts active claims in the scope and rejects claims over the limit.
- Minimum approvals counts completed approval decisions over time. The Workflow Engine tracks that progress. A claim is a right to act, not an approval.

Revisit only if an approval must be atomic with a claim, so that granting the claim and recording the approval are one operation.

### A task claim does not cascade to child actions

A claim covers exactly one work item. A task claim therefore grants rights over the task only. It grants no right over a child action, and it blocks no claim on a child action.

This keeps delegation intact. An incident lead claims the incident task. Responders and agents claim their own actions. An author claims the pull request task. Reviewers claim their review actions.

Revisit only if a use case needs a container claim to reserve each child action, or to delegate claim rights to children, atomically.

## Links

- `docs/vision.md`
- `docs/glossary.md`
- `docs/adr/0023-agents-platform-in-same-repository.md`
- `docs/prd/work-model.md`
- `docs/edd/work-model.md`
- `docs/edd/coordination-engine.md`
- Vision use cases 2.5, 2.7, and 2.8

---

_Original request (preserved):_ Work on the Agents platform Coordination Engine specification. Produce a Coordination Engine PRD and EDD, with no implementation code. Interview one question at a time before drafting. Cover atomic claims, leases, ownership transitions, concurrency limits, and stale-worker protection. Use vision use cases 2.7 and 2.8 as acceptance scenarios, plus a simultaneous-claim scenario in which exactly one claim succeeds. Decide what is claimable, claim scope, lease terms, ownership after expiry, team-owned queue routing, the Policy and Coordination Engine limit split, stale-worker protection, multiple claims per participant, and whether task claims differ from action claims.
