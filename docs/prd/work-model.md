# Cross-person work coordination

## Purpose

This document defines the product behavior of the Agents platform work model. It states how a participant owns work, how the next action moves to another participant, how blockers work, and what each participant sees. It is the product contract for the engineering design in `docs/edd/work-model.md`.

## Problem and context

- Work moves between people and agents through chat, tickets, and memory.
- The owner of a goal and the participant who must act next are often conflated.
- A handoff loses its reason and its requested outcome.
- A blocked item has no explicit blocker list, so nobody knows who must intervene.
- Multiple blockers collapse into one "waiting" status.
- Participants work offline and across time zones. Work state must be durable.

## Goals

- **G-1:** A participant hands off the next action and keeps the task owner role.
- **G-2:** A blocked participant sees each blocker, its owner, and each root blocker.
- **G-3:** A satisfied blocker makes work ready without a forced state change.
- **G-4:** A handoff keeps its reason and requested outcome after later changes.
- **G-5:** The acceptance criteria pass end to end.

The acceptance criteria test each goal.

## Non-goals

- Policy authorization and delegation.
- Claims and leases.
- Team-owned action queues.
- Agent runs and workflow definitions.
- Connectors and external systems.
- Notifications outside the platform.
- Replacement of a project management or communication tool.

## Users and roles

- **Participant:** a human or an authorized agent.
- **Task owner:** the participant or team accountable for a goal.
- **Action owner:** the participant who must act now.
- **Team:** a group that can own a task.
- **Unsatisfied blocker:** an active blocker that is not `done`. A blocker is satisfied when it is `done`.

## Functional requirements

- **FR-1:** In v1, the Agents platform SHALL accept only a task or an action as a work item.
- **FR-2:** The Agents platform SHALL give each task exactly one owner, which is a participant or a team.
- **FR-3:** The Agents platform SHALL give each action exactly one owner, which is a participant.
- **FR-4:** WHEN a participant hands off an action to another participant, the Agents platform SHALL keep the parent task owner unchanged.
- **FR-5:** WHEN a participant hands off a task to another owner, the Agents platform SHALL keep each action owner unchanged.
- **FR-6:** WHEN a participant hands off a work item, the Agents platform SHALL record the reason and the requested outcome.
- **FR-7:** IF a handoff has no reason, THEN the Agents platform SHALL reject the handoff.
- **FR-8:** IF a handoff has no requested outcome, THEN the Agents platform SHALL reject the handoff.
- **FR-9:** IF the new owner is the current owner, THEN the Agents platform SHALL reject the handoff.
- **FR-10:** The Agents platform SHALL keep each handoff in the history after a later handoff.
- **FR-11:** The Agents platform SHALL use only `open`, `in_progress`, `done`, and `cancelled` as the lifecycle state of a work item.
- **FR-12:** The Agents platform SHALL derive the blocked condition from the blockers.
- **FR-13:** WHILE a work item is not terminal and has an unsatisfied blocker, the Agents platform SHALL show the work item as blocked.
- **FR-14:** WHILE a work item is not terminal and has no unsatisfied blocker, the Agents platform SHALL show the work item as ready.
- **FR-15:** WHEN the last unsatisfied blocker of a work item becomes satisfied, the Agents platform SHALL keep the lifecycle state unchanged.
- **FR-16:** IF a work item is blocked, THEN the Agents platform SHALL reject a completion request.
- **FR-17:** IF a task has an action in `open` or `in_progress`, THEN the Agents platform SHALL reject a completion request for the task.
- **FR-18:** IF a blocker is `cancelled`, THEN the Agents platform SHALL keep the dependent work item blocked.
- **FR-19:** WHEN a work item is blocked, the Agents platform SHALL show each direct blocker and each root blocker with its owner.
- **FR-20:** WHILE an action is ready and not terminal, the Agents platform SHALL show the action in the attention queue of its owner.
- **FR-21:** The Agents platform SHALL NOT show a terminal or blocked action in an attention queue.
- **FR-22:** WHILE a work item is blocked and not terminal, the Agents platform SHALL show the work item in the waiting list of its owner.
- **FR-23:** WHILE a task is ready and not terminal, the Agents platform SHALL show the task in the ready list of its owner.
- **FR-24:** WHEN a participant cancels a task, the Agents platform SHALL cancel each action that is not terminal.
- **FR-25:** WHEN the Agents platform accepts a change to a work item, it SHALL record the actor and the time in the history.
- **FR-26:** IF an update uses an outdated version of a work item, THEN the Agents platform SHALL reject the update.
- **FR-27:** IF the Agents platform rejects a change, THEN it SHALL NOT record the change in the history.
- **FR-28:** WHEN a participant adds a blocker to a work item, the Agents platform SHALL create a dependency.
- **FR-29:** IF a blocker is the dependent work item itself, THEN the Agents platform SHALL reject the blocker.
- **FR-30:** IF a blocker would create a cycle, THEN the Agents platform SHALL reject the blocker.
- **FR-31:** WHEN a participant removes a blocker from a work item, the Agents platform SHALL mark the dependency inactive.

## Non-functional requirements

- **NFR-1:** WHILE a participant is offline, the Agents platform SHALL keep each work item and its state available across a restart.
- **NFR-2:** The Agents platform SHALL record each action by a participant in the audit log.
- **NFR-3:** The Agents platform SHALL keep the audit log append-only.

## Acceptance criteria

- [ ] **AC-1:** WHEN a developer creates a blocking action for a product manager, the Agents platform SHALL keep the developer as the task owner and show the product manager as the action owner.
- [ ] **AC-2:** WHEN the product manager opens the platform, the Agents platform SHALL show the blocking action in the product manager attention queue.
- [ ] **AC-3:** WHEN the product manager completes the blocking action, the Agents platform SHALL show the task in the developer ready list.
- [ ] **AC-4:** WHEN the product manager completes the blocking action, the Agents platform SHALL keep the task state unchanged.
- [ ] **AC-5:** WHEN a task has two blockers and one blocker completes, the Agents platform SHALL keep the task blocked.
- [ ] **AC-6:** WHEN a participant hands off a task, the Agents platform SHALL keep each action owner unchanged.
- [ ] **AC-7:** WHEN a participant hands off a task, the Agents platform SHALL keep the task state unchanged.
- [ ] **AC-8:** WHEN a blocker is itself blocked, the Agents platform SHALL show each root blocker with its owner.
- [ ] **AC-9:** WHEN a participant completes a blocked work item, the Agents platform SHALL reject the request.
- [ ] **AC-10:** WHEN a participant cancels a task, the Agents platform SHALL cancel each non-terminal action.
- [ ] **AC-11:** WHEN two clients update one work item from the same version, the Agents platform SHALL accept one update and reject the other.
- [ ] **AC-12:** WHEN a handoff has no reason, the Agents platform SHALL reject it.
- [ ] **AC-13:** WHEN a participant hands off a work item a second time, the Agents platform SHALL keep the reason and requested outcome of the first handoff in the history.
- [ ] **AC-14:** WHEN a work item is blocked, the Agents platform SHALL show each direct blocker with its owner.
- [ ] **AC-15:** WHEN a team owns a ready task, the Agents platform SHALL show the task in the team ready list.
- [ ] **AC-16:** WHEN the Agents platform restarts while a participant is offline, the Agents platform SHALL keep each work item and its state.
- [ ] **AC-17:** WHEN a participant performs an operation, the Agents platform SHALL record the participant as the actor in the audit log.
- [ ] **AC-18:** The Agents platform SHALL NOT change or delete an existing audit log entry.
- [ ] **AC-19:** WHEN a participant adds a blocker that would create a cycle, the Agents platform SHALL reject it.
- [ ] **AC-20:** WHEN a participant removes the last blocker of a work item, the Agents platform SHALL show the work item as ready.

## Product decisions

| Decision            | Choice                 | Rationale                                                                  |
| ------------------- | ---------------------- | -------------------------------------------------------------------------- |
| Blocked             | Condition, not a state | A blocked item can be in progress. Unblocking must not force a transition. |
| Blocker combination | AND, all required      | The acceptance scenarios need all blockers. OR needs policy.               |
| Cancelled blocker   | Does not satisfy       | Cancellation is not completion. A person must remove or replace it.        |
| Handoff scope       | Task and action        | 2.3 needs a task handoff. Two mechanisms would be worse.                   |
| Attention queue     | Actions only           | A task is a container. The next action is the unit of attention.           |
| Ready list          | All unblocked tasks    | A handed-off task must be visible before it has a blocker.                 |
| Team-owned actions  | No                     | A team queue without a claim invites duplicate work.                       |
| Reopen              | No                     | The acceptance scenarios do not need it.                                   |

### Blocked is a condition, not a state

Decision: the lifecycle state of a work item is `open`, `in_progress`, `done`, or `cancelled`. The Agents platform derives `blocked` from the active blockers.

Reasons:

- **Orthogonality.** A work item can be in progress and blocked at the same time. A state would force a composite state or lose one fact.
- **One source of truth.** The dependency edges are the cause. A stored flag can disagree with them.
- **No forced transition.** A satisfied blocker makes the item ready. The owner decides when to resume.
- **Correct with many blockers.** The item unblocks only when the last blocker becomes satisfied. Derivation handles that edge without a special trigger.
- **Replayable.** The platform recomputes the condition after a restart, a duplicate event, or a reconciliation.
- **Testable.** The invariant is `blocked(item)` exactly when an active blocker is not `done`.

Alternatives rejected:

- **A `blocked` state.** It competes with `in_progress` and needs a transition on the last blocker.
- **A stored boolean.** It is cheaper to query but can drift from the edges.

Revisit only if `blocked` needs its own lifecycle, such as acknowledgement, escalation, or an SLA timer. In that case, attach the lifecycle to the blocker or to a read projection. Do not replace the derived condition.

### AND blocker combinations only

Decision: every active blocker of a work item is required. The Agents platform does not support optional or OR blockers in v1.

Reasons:

- **Conservative default.** A missed blocker keeps work blocked. A flat OR can let work proceed before the author intended it.
- **Scenario fit.** The 2.1 and 2.6 scenarios require every blocker.
- **OR needs groups.** Real rules mix `(A or B) and C`, or "two of three". That needs nested groups and an evaluation mode, not a per-edge flag.
- **Explainability.** "Blocked by A and B" is a complete answer. An OR group needs a group state and a branch explanation.
- **Policy boundary.** A waiver, an alternative approver, or a quorum is a workflow rule. The Policy Engine owns it.
- **Clear extension path.** Add dependency groups with modes `all`, `any`, and `at least N`.

Alternatives rejected:

- **A per-edge `optional` flag.** It cannot express nested alternatives or a quorum.
- **A flat OR across all blockers.** It changes the meaning of every edge and cannot mix with AND.

Cost: no any-of approval, no quorum, and no optional blockers. A team can use one action such as "get approval from A or B", but that hides the structure.

Revisit only if a use case needs any-of, quorum, or optional blockers. Then add explicit dependency groups. Do not add a per-edge flag.

### A cancelled blocker does not resolve its dependency

Decision: a dependency is satisfied only when the blocker is `done`. If the blocker is `cancelled`, the dependent stays blocked until a participant removes or replaces the dependency.

Reasons:

- **Cancellation is not completion.** The expected work did not happen. It is not evidence that the dependent can proceed.
- **No silent approval.** Automatic resolution would turn an abandoned review into an approval.
- **One decision at a time.** Cancelling the blocker answers "will this work happen?" Removing the dependency answers "do we still need it?" The two decisions can have different owners and reasons.
- **Clear history.** The dependency, the cancellation, and the later removal stay in the record.
- **Multiple blockers stay correct.** Auto-removal would change the required set without an owner's decision.
- **Policy input.** A future policy can decide whether a cancellation is a waiver.

Alternatives rejected:

- **Auto-remove on cancellation.** It unblocks silently and conflates abandonment with completion.
- **Auto-satisfy on cancellation.** It treats an abandoned blocker as done.

Revisit only if a policy explicitly permits a waiver, with a recorded reason and an authorized actor. Do not make cancellation satisfy a dependency by default.

### Team-owned actions are not in the work model

Decision: an action owner is a participant. A team can own a task, but not an action.

Reasons:

- **Duplicate work.** Two team members can act on one action. The work model has no claim to prevent that.
- **Attention routing.** A team queue is not one person's queue. Routing an item to one member needs a claim.
- **Clean ownership.** Team ownership plus a temporary claim is a coordination concern, not a work-model concern.
- **Minimal and testable.** Participant-only ownership has one accountable actor and one invariant.

A team can still route work by handing off an action to one member.

Do not revisit without a new product decision and a claim model that can route a team queue item to one member.

## Links

- `docs/vision.md`
- `docs/glossary.md`
- `docs/adr/0023-agents-platform-in-same-repository.md`
- `docs/edd/work-model.md`
- Vision use cases 2.1, 2.3, 2.6, and 2.9

---

_Original request (preserved):_ The user asked whether going straight to the EDD and skipping the PRD was a good thing. The user then approved a PRD drafted from the decisions already in the EDD.
