# Foundational work model

| Field         | Value                                                                                                                                                          |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Scope         | Agents platform: Work Graph core                                                                                                                               |
| Doc type      | EDD                                                                                                                                                            |
| Related items | `docs/prd/work-model.md`, `docs/vision.md`, `docs/glossary.md`, `docs/adr/0023-agents-platform-in-same-repository.md`, vision use cases 2.1, 2.3, 2.6, and 2.9 |

## Background

The Agents platform needs one durable model for work. Participants are humans and agents. Work moves between them. The platform must answer three questions at any time:

- What needs action?
- Why is an item blocked?
- Which participant must intervene?

`docs/vision.md` gives the product direction and the use cases. `docs/glossary.md` gives provisional terms. The glossary does not settle the relationship between a task, an action, a workflow instance, and an agent run. This EDD settles the part that the first delivery step needs: work item kinds, states, dependencies, and ownership.

The primary acceptance scenario is use case 2.1, cross-person blockers and handoffs. A developer owns a task. The developer needs a decision from a product manager. The developer creates a blocking action for the product manager. The developer keeps the task owner role. The product manager owns the next action. When the product manager resolves the action, the task can resume.

The EDD also tests the model against the use cases that it can serve. It states the boundary for the use cases that need policy, claims, or workflow instances.

The model is minimal. It has two implemented kinds, four states, one dependency type, and derived views. It does not include policy, claims, leases, connectors, workflow instances, or agent runs.

The first delivery step in the vision is to formalize work items, states, and dependency semantics. This EDD covers that step. It includes the handoff and view behavior that the acceptance scenarios need.

## Current architecture

No platform code exists in this repository yet. The current design is a set of documents:

- `docs/vision.md` describes the Work Graph, the Event System, the Workflow Engine, the Policy Engine, the Coordination Engine, the Agent Runtime, the Personal Workspace, and the Integration Layer.
- `docs/glossary.md` defines provisional terms. Examples are work item, task, action, owner, claim, lease, and attention queue.
- `docs/adr/0023-agents-platform-in-same-repository.md` places the Agents platform in this repository. It keeps the `agents/` payload generic and tool-neutral.

The current design has these constraints:

- Platform code lives outside `agents/`.
- The `agents/` payload does not contain platform assets.
- The repository has no platform code path, storage schema, or service boundary yet.

This EDD defines concepts and contracts. It does not choose a code path or a database.

## Target architecture

### Design principles

- **One record, one kind.** A work item is one record with a kind discriminator.
- **Ownership is explicit.** Each task and action stores its owner. Ownership is not inherited from a parent.
- **Blocked is derived.** Dependencies determine readiness. `blocked` is not a state.
- **Edges are typed.** Containment and dependency are different relations.
- **History is append-only.** Each accepted change writes one event.
- **Views are queries.** The attention queue, waiting list, and ready list are derived. They are not stored.

### V1 scope rule

A concept is in v1 only when each condition is true:

- A named use case or a stated product requirement fails without it.
- It belongs to the work model, not to policy, coordination, execution, or integration.
- It has a testable invariant and one representation, stored or derived.

A concept defers to a later EDD when it needs a policy decision, a claim or lease, an agent execution, an external system, or a workflow definition. A product decision can still exclude a concept that a later EDD could own.

A work-model concept with no exercising scenario is a coverage gap. Add a scenario or remove the concept. Do not defer it as if it were out of scope.

The reserved kinds follow this rule.

### Work item kinds

| Kind                | Definition                                                                         | Owner                          | Parent         | Status in v1 |
| ------------------- | ---------------------------------------------------------------------------------- | ------------------------------ | -------------- | ------------ |
| `task`              | A goal that a participant or a team owns. It can span actions.                     | One participant or team        | None           | Implemented  |
| `action`            | One concrete unit of work. A participant can own, block, hand off, or complete it. | One participant                | Optional task  | Implemented  |
| `workflow_instance` | One execution of a workflow definition. It contains actions and keeps their state. | Deferred                       | None           | Reserved     |
| `agent_run`         | One limited execution of an agent on an action or a task.                          | None. A run does not own work. | Action or task | Reserved     |

The `kind` field accepts `task` and `action` in v1. The platform rejects `workflow_instance` and `agent_run` until a later EDD defines them. The glossary keeps the terms.

A parent-child edge is containment. It is not a dependency. A task can depend on one of its own child actions.

### Ownership: task owner and current action owner

Each task and each action has exactly one `owner`. The meaning depends on the kind:

- **Task owner:** the owner field of a task. This participant or team is accountable for the goal. The task owner changes only by an explicit handoff.
- **Action owner (current action owner):** the owner field of an action. This participant must act now.

The task owner and the action owner are independent. A developer can own a task while a product manager owns its blocking action. An action handoff does not change the task owner. A task handoff does not change an action owner.

The platform derives the current owners of a task. It does not store them:

```text
current_owners(task) =
  owners(unsatisfied_blockers(task))   if blocked(task)
  owners(ready_child_actions(task))    otherwise
```

The result is a set. A task can wait on several owners at the same time, including participants and teams. The platform shows the set. It uses the singular term "current action owner" only when the set has one member and that member owns an action. Otherwise it reports the current owners. An entry can be a team when a team-owned task blocks the work. An empty set means that nothing waits. The task owner is responsible for the next step.

Example for use case 2.1:

```text
Task T:   "Implement feature X"     owner = Developer
Action A: "Decide scope question"   owner = Product Manager
Edge:     T depends on A

Result:
  task owner           = Developer
  current action owner = Product Manager
```

A **claim** is not an owner. A claim is a temporary right to act. The Coordination Engine grants a claim to one participant, and one worker holds it. A worker is the process that acts for a participant. It is not a person. The work model records the owner. It does not record the claim.

A team can own a task. A team cannot own an action. A team action queue is out of scope for this model.

An **agent run** is not an owner. The run executes for a participant. The participant stays the owner.

### States and readiness

A task and an action have one state:

| State         | Meaning                     | Terminal |
| ------------- | --------------------------- | -------- |
| `open`        | Created and not started.    | No       |
| `in_progress` | An owner started the work.  | No       |
| `done`        | The work is complete.       | Yes      |
| `cancelled`   | The work will not continue. | Yes      |

Allowed transitions:

| From          | To            | Operation |
| ------------- | ------------- | --------- |
| `open`        | `in_progress` | start     |
| `open`        | `done`        | complete  |
| `open`        | `cancelled`   | cancel    |
| `in_progress` | `done`        | complete  |
| `in_progress` | `cancelled`   | cancel    |

The table is the authoritative contract. The diagram shows the same transitions.

```mermaid
stateDiagram-v2
    [*] --> open
    open --> in_progress: start
    open --> done: complete
    open --> cancelled: cancel
    in_progress --> done: complete
    in_progress --> cancelled: cancel
    done --> [*]
    cancelled --> [*]
```

No other transition is allowed. A terminal item does not change state. A handoff does not change state. A later EDD defines the lifecycle of the reserved kinds.

The platform computes these predicates:

```text
active(dependency) =
  dependency.removed_at is null

satisfied(dependency) =
  active(dependency) and state(dependency.blocker) == done

unsatisfied_blockers(item) =
  { blocker(d) : d is active and state(blocker(d)) != done }

blocked(item) =
  item.state is not terminal and unsatisfied_blockers(item) is not empty

ready(item) =
  item.state is not terminal and not blocked(item)

completable(item) =
  ready(item) and
  (item.kind != task or every child action is terminal)

root_blockers(item) =
  union over b in unsatisfied_blockers(item):
    root_blockers(b)  if unsatisfied_blockers(b) is not empty
    { b }             otherwise
```

`blocked` is a condition, not a state. A task or an action can be `in_progress` and blocked. That case occurs when part of the work is done and a dependency is unsatisfied. A satisfied dependency makes the item ready. It does not change the state. The owner or an authorized agent resumes the work.

The root blockers are the items whose owners can clear the block. A blocker can be blocked by another item. In that case, the owner of the second item owns the next action, not the owner of the first item. The dependency graph is acyclic, so the root blocker set is finite.

A task or an action has one stored `state` and several derived conditions. `blocked` is not the only derived condition:

- `terminal`: the state is `done` or `cancelled`.
- `blocked`: the item is not terminal and has an unsatisfied blocker.
- `ready`: the item is not terminal and is not blocked.
- `completable`: the item is ready and has no non-terminal child action.
- `active`: a dependency is not removed.
- `satisfied`: an active dependency has a `done` blocker.

The platform also derives the `root_blockers` set and the `current_owners` set. Only the fields in the data model are stored. No derived condition is stored as a state value.

A task can enter `done` only when each child action is `done` or `cancelled`. A blocked item cannot enter `done`. A cancelled task cancels each non-terminal child action. A completed child action does not complete its parent task.

A task can be ready but not completable. The ready list shows it, so its owner can continue the work or add the missing action. The completion request is rejected until every child action is terminal.

### Dependencies

A dependency is one directed edge:

```text
dependency {
  dependent_id: work item that waits
  blocker_id:   work item that must finish
}
```

The field names state the direction. The platform does not use an ambiguous `from` and `to`.

Semantics:

- **Required (AND).** Every active dependency of a work item must be satisfied. The platform does not support optional or OR dependencies in v1.
- **Satisfaction.** A dependency is satisfied only when the blocker is `done`.
- **Cancellation.** A cancelled blocker does not satisfy a dependency. A participant must remove the dependency or create a replacement blocker.
- **Multiple blockers.** Each edge is independent. One completed blocker does not unblock a work item that has another unsatisfied blocker.
- **Cycle freedom.** The dependency graph is acyclic. Self-dependencies are invalid.
- **Containment is separate.** Cycle detection uses dependency edges only. A parent-child edge does not count.
- **Removal.** A removed dependency becomes inactive. The record and its event remain.

### Handoffs

A handoff moves a work item to another owner and keeps the context. The platform records:

| Field               | Meaning                                                                   |
| ------------------- | ------------------------------------------------------------------------- |
| `work_item_id`      | The work item that changes owner.                                         |
| `from_owner_id`     | The previous owner. Null when the handoff sets the first owner.           |
| `to_owner_id`       | The new owner.                                                            |
| `actor_id`          | The participant who performs the handoff. It can differ from both owners. |
| `reason`            | Why the handoff occurs. Required.                                         |
| `requested_outcome` | What the new owner must decide or do. Required.                           |
| `created_at`        | When the handoff occurs.                                                  |

A handoff applies to a task or an action. An action handoff targets a participant. A task handoff can target a participant or a team. The handoff is the only ownership-change mechanism in v1.

The owner change and the handoff record occur in one transaction. A later owner change does not delete an earlier handoff. The history shows each step.

Example context for use case 2.1:

```text
reason:            "The export scope is ambiguous."
requested_outcome: "Decide whether export includes archived records."
```

The handoff history keeps the context after the work item changes owner again. For example, a follow-the-sun handoff records the end-of-day summary, the next action, and the open questions through the reason and the requested outcome.

### Work views

| View            | View owner          | Includes                                                                                                                     |
| --------------- | ------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| Attention queue | Participant or team | Ready actions owned by the view owner that are not terminal.                                                                 |
| Waiting list    | Participant or team | Blocked tasks and actions owned by the view owner, with the unsatisfied blockers and the root blockers, each with its owner. |
| Ready list      | Participant or team | Unblocked tasks owned by the view owner that are not terminal.                                                               |

A personal workspace shows the views of the participant. A team workspace shows the views of the team. Team membership is an identity concern.

The attention queue in v1 contains explicit items only. Inferred items need source links and confidence labels. A later EDD defines them.

### Data model

The model has four entities:

| Entity            | Purpose             | Fields                                                                                                                      |
| ----------------- | ------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `work_item`       | Current state       | `id`, `kind`, `title`, `description`, `state`, `owner_type`, `owner_id`, `parent_id`, `version`, `created_at`, `updated_at` |
| `dependency`      | Blocker edges       | `id`, `dependent_id`, `blocker_id`, `reason`, `created_by`, `created_at`, `removed_at`, `removed_by`                        |
| `handoff`         | Assignment context  | `id`, `work_item_id`, `from_owner_id`, `to_owner_id`, `actor_id`, `reason`, `requested_outcome`, `created_at`               |
| `work_item_event` | Append-only history | `id`, `work_item_id`, `type`, `actor_id`, `version`, `payload`, `occurred_at`                                               |

The event `type` is the operation name. The `payload` holds the operation data, including each changed field with its previous and new value. A projection rebuild reads these values.

The `owner_type` is `participant` or `team`. An action owner is always a participant. A task owner can be a team. An owner ID is unique across participants and teams, so the history needs no separate owner type.

### Operations

| Operation           | Input                                                                     | Effect                                                                                                      |
| ------------------- | ------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| `create_task`       | actor, owner, title, description, handoff context                         | Creates a task in `open`. Records a handoff when the owner differs from the actor.                          |
| `create_action`     | actor, parent task (optional), owner, title, description, handoff context | Creates an action in `open`. Records a handoff when the owner differs from the actor.                       |
| `handoff_item`      | actor, work item, new owner, reason, requested outcome                    | Changes the owner and records a handoff.                                                                    |
| `add_dependency`    | actor, dependent, blocker, reason (optional)                              | Checks for a self-edge and a cycle, then creates the edge.                                                  |
| `remove_dependency` | actor, dependency, reason                                                 | Marks the dependency inactive and records an event.                                                         |
| `start_item`        | actor, work item                                                          | Moves `open` to `in_progress`.                                                                              |
| `complete_item`     | actor, work item                                                          | Moves a completable item to `done`.                                                                         |
| `cancel_item`       | actor, work item, reason                                                  | Moves a non-terminal item to `cancelled`. A task cancels its non-terminal children.                         |
| `get_item`          | work item                                                                 | Returns state, owner, blocked, ready, completable, unsatisfied blockers, root blockers, and current owners. |
| `attention_queue`   | owner                                                                     | Returns the attention queue for the owner.                                                                  |
| `waiting_list`      | owner                                                                     | Returns the waiting list for the owner.                                                                     |
| `ready_list`        | owner                                                                     | Returns the ready list for the owner.                                                                       |

The model does not define who may call an operation. The Policy Engine owns authorization rule definitions. The calling component applies these definitions at the operation boundary. The platform records the actor for each operation. A mutation is an operation that changes work state. A rejected mutation changes no state and writes no event. An actor is the participant that performs the operation. A participant is a human or an authorized agent. The actor can differ from the work item owner. For example, a delegate can hand off an item that the owner still owns. The actor is not the worker. The worker is the process, and the actor is the participant.

### Invariants

| ID   | Invariant                                                              |
| ---- | ---------------------------------------------------------------------- |
| I-1  | Each task and each action has exactly one owner.                       |
| I-2  | Each action owner is a participant.                                    |
| I-3  | A task has no parent. An action has at most one parent task.           |
| I-4  | The dependency graph has no cycle.                                     |
| I-5  | A work item does not depend on itself.                                 |
| I-6  | A terminal work item has no state transition.                          |
| I-7  | A task is `done` only when each child action is `done` or `cancelled`. |
| I-8  | An ownership change occurs only through a recorded operation.          |
| I-9  | Each accepted change to a work item writes one event.                  |
| I-10 | A blocked work item is not `done`.                                     |
| I-11 | The latest handoff of a work item names the current owner.             |

### Decisions

| Decision                    | Choice                                | Alternative rejected     | Reason                                                                |
| --------------------------- | ------------------------------------- | ------------------------ | --------------------------------------------------------------------- |
| Representation of `blocked` | Derived predicate                     | Stored state             | A stored state can disagree with the dependency edges.                |
| Dependency direction        | Named `dependent_id` and `blocker_id` | Generic `from` and `to`  | The names remove direction ambiguity.                                 |
| Dependency combination      | AND only                              | OR or optional edges     | The acceptance scenario needs only AND. Policy can add OR later.      |
| Handoff history             | First-class record plus event         | Event only               | The UI needs the reason and requested outcome without parsing events. |
| Handoff scope               | Task and action                       | Action only              | One ownership mechanism serves both kinds.                            |
| Work item kinds in v1       | Task and action                       | All four glossary kinds  | Workflow instances and agent runs need separate contracts.            |
| Team-owned actions          | Participant owner only                | Team owner               | A team queue needs a claim. This model has no claim.                  |
| State set                   | Four states                           | Separate `blocked` state | Readiness is orthogonal to lifecycle state.                           |

## Requirements

Each requirement is one testable obligation.

### Ownership

- **WM-OWN-1:** The Agents platform SHALL give each task and each action exactly one owner.
- **WM-OWN-2:** The Agents platform SHALL require each action owner to be one participant.
- **WM-OWN-3:** The Agents platform SHALL require each task owner to be one participant or one team.
- **WM-OWN-4:** WHEN a participant hands off an action to a different participant, the Agents platform SHALL keep the owner of the parent task unchanged.
- **WM-OWN-5:** WHEN a participant hands off a task to a different owner, the Agents platform SHALL keep the owner of each child action unchanged.
- **WM-OWN-6:** WHEN the Agents platform accepts an ownership change, it SHALL record the previous owner, the new owner, the actor, the reason, and the time.
- **WM-OWN-7:** The Agents platform SHALL derive the current owners of a task from the owners of its unsatisfied blockers and its ready child actions.

### States

- **WM-ST-1:** The Agents platform SHALL accept only `open`, `in_progress`, `done`, and `cancelled` as task and action states.
- **WM-ST-2:** The Agents platform SHALL treat `done` and `cancelled` as terminal states.
- **WM-ST-3:** WHEN an owner starts an item in `open`, the Agents platform SHALL set the state to `in_progress`.
- **WM-ST-4:** WHEN an owner completes a completable item, the Agents platform SHALL set the state to `done`.
- **WM-ST-5:** WHEN an owner cancels a non-terminal item, the Agents platform SHALL set the state to `cancelled`.
- **WM-ST-6:** IF a state transition is not in the allowed transition table, THEN the Agents platform SHALL reject the transition.
- **WM-ST-7:** The Agents platform SHALL derive the blocked condition from dependencies.
- **WM-ST-8:** WHILE a non-terminal work item has at least one unsatisfied dependency, the Agents platform SHALL report the work item as blocked.
- **WM-ST-9:** WHILE a non-terminal work item has no unsatisfied dependency, the Agents platform SHALL report the work item as ready.
- **WM-ST-10:** WHEN the last unsatisfied dependency of a work item becomes satisfied, the Agents platform SHALL keep the work item state unchanged.
- **WM-ST-11:** IF a work item is blocked, THEN the Agents platform SHALL reject a completion request.
- **WM-ST-12:** IF a task has a child action in `open` or `in_progress`, THEN the Agents platform SHALL reject a completion request for the task.
- **WM-ST-13:** WHEN the Agents platform cancels a task, it SHALL cancel each non-terminal child action.
- **WM-ST-14:** WHEN the last child action of a task becomes terminal, the Agents platform SHALL keep the task state unchanged.

### Dependencies

- **WM-DEP-1:** The Agents platform SHALL store each dependency as one directed edge from one dependent work item to one blocker work item.
- **WM-DEP-2:** IF a dependency names the same work item as dependent and blocker, THEN the Agents platform SHALL reject the dependency.
- **WM-DEP-3:** IF a dependency would create a directed cycle in the dependency graph, THEN the Agents platform SHALL reject the dependency.
- **WM-DEP-4:** The Agents platform SHALL evaluate cycle detection on dependency edges only.
- **WM-DEP-5:** The Agents platform SHALL treat a dependency as satisfied only when the blocker is in `done`.
- **WM-DEP-6:** The Agents platform SHALL treat each dependency of one work item as a separate required blocker.
- **WM-DEP-7:** WHEN a work item is blocked, the Agents platform SHALL list each unsatisfied blocker with its owner and state.
- **WM-DEP-8:** WHEN the Agents platform removes a dependency, it SHALL exclude the dependency from readiness.
- **WM-DEP-9:** WHEN the Agents platform removes a dependency, it SHALL keep the removal in the event history.
- **WM-DEP-10:** IF a blocker is `cancelled`, THEN the Agents platform SHALL report the dependency as unsatisfied.
- **WM-DEP-11:** WHEN an unsatisfied blocker is blocked, the Agents platform SHALL list each root blocker with its owner.

### Handoffs

- **WM-HO-1:** WHEN a participant hands off a work item to another owner, the Agents platform SHALL record one handoff with the reason and the requested outcome.
- **WM-HO-2:** IF a handoff has no reason, THEN the Agents platform SHALL reject the handoff.
- **WM-HO-3:** IF a handoff has no requested outcome, THEN the Agents platform SHALL reject the handoff.
- **WM-HO-4:** WHEN the Agents platform accepts a handoff, it SHALL apply the owner change and the handoff record in one transaction.
- **WM-HO-5:** The Agents platform SHALL keep each handoff record after a later owner change.
- **WM-HO-6:** WHEN a handoff moves a ready action, the Agents platform SHALL show the action in the new owner's attention queue.
- **WM-HO-7:** IF the new owner is the current owner, THEN the Agents platform SHALL reject the handoff.
- **WM-HO-8:** The Agents platform SHALL NOT change the state of a work item during a handoff.

### Views

- **WM-VIEW-1:** WHILE an action is non-terminal and ready, the Agents platform SHALL include the action in the attention queue of its owner.
- **WM-VIEW-2:** The Agents platform SHALL NOT include a terminal or blocked action in an attention queue.
- **WM-VIEW-3:** WHILE a work item is non-terminal and blocked, the Agents platform SHALL include the work item in the waiting list of its owner.
- **WM-VIEW-4:** WHILE a task is non-terminal and not blocked, the Agents platform SHALL include the task in the ready list of its owner.

### Concurrency

- **WM-CON-1:** WHEN a client sends a mutation with a work item version that is not current, the Agents platform SHALL reject the mutation.
- **WM-CON-2:** WHEN the Agents platform accepts a mutation, it SHALL increase the work item version by one.

### Audit

- **WM-AUD-1:** WHEN the Agents platform accepts a change to a work item, it SHALL append one event with the actor, the event type, the work item, and the time.
- **WM-AUD-2:** IF a mutation violates an invariant, THEN the Agents platform SHALL reject the mutation.
- **WM-AUD-3:** The Agents platform SHALL keep the event history append-only.
- **WM-AUD-4:** IF the Agents platform rejects a mutation, THEN it SHALL NOT append an event.

### Durability

- **WM-DUR-1:** WHILE a participant is offline, the Agents platform SHALL keep each task and action and its state available across a restart.

## Acceptance scenarios

The scenarios cover the use cases that the v1 model can serve. The table also states the boundary for the other use cases.

| Use case                                  | What it validates                                             | Coverage                                                |
| ----------------------------------------- | ------------------------------------------------------------- | ------------------------------------------------------- |
| 2.1 Cross-person blockers and handoffs    | Task owner, action owner, one blocker, handoff context, views | Scenario 1                                              |
| 2.2 Delegation during leave               | Delegation period, policy limits, audit                       | Out of scope: policy and delegation                     |
| 2.3 Follow-the-sun handoff                | Task handoff, context, owner independence                     | Scenario 4. Durability is a non-functional requirement. |
| 2.4 Start-of-day agenda                   | Attention, waiting, and ready views; inferred items           | Views section. Inferred items are out of scope.         |
| 2.5 Pull request lifecycle                | Multiple reviewers                                            | Scenario 2. Policy limits are out of scope.             |
| 2.6 Multidisciplinary design review       | Multiple independent blockers                                 | Scenario 2. Agent findings are out of scope.            |
| 2.7 Incident response with lease recovery | Owner versus claim and lease                                  | Out of scope: Coordination Engine                       |
| 2.8 Risk-based release approval           | Policy dimensions, claims                                     | Out of scope: Policy Engine and Coordination Engine     |
| 2.9 New-hire onboarding                   | Dependency chain, transitive blockers, multiple participants  | Scenario 5                                              |

### Scenario 1: one blocker

| Step | Actor           | Operation                                                                           | Expected result                                                                          |
| ---- | --------------- | ----------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| 1    | Developer       | Create task T with owner Developer.                                                 | T.state is `open`. T.owner is Developer.                                                 |
| 2    | Developer       | Create action A under T with owner Product Manager. Reason and outcome are present. | A.state is `open`. A.owner is Product Manager. T.owner is Developer. One handoff exists. |
| 3    | Developer       | Add dependency: T depends on A.                                                     | T is blocked. A is ready. current_owners(T) is the Product Manager.                      |
| 4    | Product Manager | Query the attention queue.                                                          | The queue contains A.                                                                    |
| 5    | Developer       | Query the waiting list.                                                             | The list contains T with blocker A and owner Product Manager.                            |
| 6    | Developer       | Start T.                                                                            | T.state is `in_progress`. T remains blocked.                                             |
| 7    | Developer       | Complete T.                                                                         | The request is rejected.                                                                 |
| 8    | Product Manager | Complete A.                                                                         | A.state is `done`. T is ready. T.state remains `in_progress`.                            |
| 9    | Developer       | Query the ready list.                                                               | The list contains T.                                                                     |
| 10   | Developer       | Complete T.                                                                         | T.state is `done`.                                                                       |

### Scenario 2: multiple blockers

| Step | Actor           | Operation                                                                                                                                     | Expected result                                                         |
| ---- | --------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| 1    | Developer       | Create task T (owner Developer). Create actions A1 (owner Product Manager) and A2 (owner Designer). Add dependencies: T depends on A1 and A2. | T is blocked. The PM queue contains A1. The Designer queue contains A2. |
| 2    | Product Manager | Complete A1.                                                                                                                                  | T remains blocked. The Developer waiting list shows A2 only.            |
| 3    | Designer        | Complete A2.                                                                                                                                  | T is ready.                                                             |

Scenario 2 also matches vision use case 2.6, multidisciplinary design review.

### Scenario 3: invalid edges

| Step | Actor     | Operation                       | Expected result          |
| ---- | --------- | ------------------------------- | ------------------------ |
| 1    | Developer | Create task T and action A.     | T and A exist.           |
| 2    | Developer | Add dependency: A depends on A. | The request is rejected. |
| 3    | Developer | Add dependency: T depends on A. | Accepted.                |
| 4    | Developer | Add dependency: A depends on T. | The request is rejected. |

### Scenario 4: task handoff

| Step | Actor     | Operation                                                              | Expected result                                                                                                     |
| ---- | --------- | ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| 1    | Developer | Create task T (owner Developer) with child action A (owner Developer). | T.owner is Developer. A.owner is Developer.                                                                         |
| 2    | Developer | Hand off T to Reviewer. Reason and requested outcome are present.      | T.owner is Reviewer. A.owner is Developer. T.state is unchanged. One handoff for T exists.                          |
| 3    | Reviewer  | Query the ready list.                                                  | The list contains T.                                                                                                |
| 4    | Reviewer  | Hand off T to Developer.                                               | T.owner is Developer. The history has two handoffs for T. The first handoff keeps its reason and requested outcome. |

### Scenario 5: dependency chain

| Step | Actor     | Operation                                                                                                                                  | Expected result                                                                     |
| ---- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------- |
| 1    | Developer | Create task T (owner Developer). Create actions A1 (owner IT) and A2 (owner Manager). Add dependencies: T depends on A1, A1 depends on A2. | T is blocked. A1 is blocked. A2 is ready. The Manager attention queue contains A2.  |
| 2    | Developer | Query the waiting list.                                                                                                                    | The T entry shows direct blocker A1 (owner IT) and root blocker A2 (owner Manager). |
| 3    | IT        | Query the waiting list.                                                                                                                    | The list contains A1 with blocker A2 (owner Manager).                               |
| 4    | Manager   | Complete A2.                                                                                                                               | A1 is ready. T remains blocked.                                                     |
| 5    | IT        | Complete A1.                                                                                                                               | T is ready.                                                                         |

### Scenario 6: cancellation and cascade

| Step | Actor           | Operation                                                                    | Expected result                                                                               |
| ---- | --------------- | ---------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| 1    | Developer       | Create task T (owner Developer) with child action A (owner Product Manager). | A is in the Product Manager attention queue.                                                  |
| 2    | Product Manager | Start A.                                                                     | A.state is `in_progress`.                                                                     |
| 3    | Developer       | Cancel T.                                                                    | T.state is `cancelled`. A.state is `cancelled`. The Product Manager queue does not contain A. |
| 4    | Product Manager | Start A.                                                                     | The request is rejected. A.state remains `cancelled`.                                         |

### Scenario 7: cancelled blocker and dependency removal

| Step | Actor           | Operation                                                                                             | Expected result                                                                               |
| ---- | --------------- | ----------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| 1    | Developer       | Create task T (owner Developer) and action A (owner Product Manager). Add dependency: T depends on A. | T is blocked.                                                                                 |
| 2    | Product Manager | Cancel A.                                                                                             | A.state is `cancelled`. T remains blocked. The Developer waiting list shows A as `cancelled`. |
| 3    | Developer       | Remove the dependency.                                                                                | T is ready. The removal event exists.                                                         |

### Scenario 8: task completion guard

| Step | Actor           | Operation                                                                              | Expected result                          |
| ---- | --------------- | -------------------------------------------------------------------------------------- | ---------------------------------------- |
| 1    | Developer       | Create task T (owner Developer) with child action A (owner Product Manager) in `open`. | T is not blocked.                        |
| 2    | Developer       | Complete T.                                                                            | The request is rejected.                 |
| 3    | Product Manager | Complete A.                                                                            | A.state is `done`. T.state is unchanged. |
| 4    | Developer       | Complete T.                                                                            | T.state is `done`.                       |

### Scenario 9: concurrent update

| Step | Actor     | Operation                              | Expected result                                |
| ---- | --------- | -------------------------------------- | ---------------------------------------------- |
| 1    | Developer | Create task T (owner Developer).       | T.version is n.                                |
| 2    | Developer | Hand off T to Reviewer with version n. | Accepted. T.owner is Reviewer. Version is n+1. |
| 3    | Designer  | Hand off T to Designer with version n. | Rejected. T.owner is Reviewer. Version is n+1. |

Each handoff in Scenario 9 includes a reason and a requested outcome.

### Scenario 10: team-owned task

| Step | Actor           | Operation                                                                                    | Expected result                                             |
| ---- | --------------- | -------------------------------------------------------------------------------------------- | ----------------------------------------------------------- |
| 1    | Developer       | Create task T (owner Team X) and task T2 (owner Developer). Add dependency: T2 depends on T. | T2 is blocked. current_owners(T2) is Team X.                |
| 2    | Team member     | Query the ready list for Team X.                                                             | The list contains T.                                        |
| 3    | Developer       | Create action A (owner Product Manager). Add dependency: T depends on A.                     | T is blocked.                                               |
| 4    | Team member     | Query the waiting list for Team X.                                                           | The list contains T with blocker A (owner Product Manager). |
| 5    | Product Manager | Complete A.                                                                                  | T is ready. T2 remains blocked.                             |
| 6    | Team member     | Query the ready list for Team X.                                                             | The list contains T.                                        |
| 7    | Team member     | Complete T.                                                                                  | T is done. T2 is ready.                                     |

### Scenario 11: invalid handoffs

| Step | Actor     | Operation                                                                     | Expected result                       |
| ---- | --------- | ----------------------------------------------------------------------------- | ------------------------------------- |
| 1    | Developer | Create task T (owner Developer) and action A under T (owner Product Manager). | A.owner is Product Manager.           |
| 2    | Developer | Hand off A to Designer with no reason.                                        | Rejected. A.owner is Product Manager. |
| 3    | Developer | Hand off A to Designer with a reason and no requested outcome.                | Rejected. A.owner is Product Manager. |
| 4    | Developer | Hand off A to Product Manager with a reason and a requested outcome.          | Rejected. A.owner is Product Manager. |
| 5    | Developer | Hand off A to Designer with a reason and a requested outcome.                 | Accepted. A.owner is Designer.        |

In every scenario, each accepted change to a work item adds one event, and each rejected operation adds no event.

## Implementation plan

1. Review this EDD and approve the model.
1. Choose the platform code location outside `agents/` and record it in the repository.
1. Update `docs/glossary.md` with the terms that this EDD fixes, after approval.
1. Implement the four entities and the invariants with an in-memory adapter.
1. Implement the operations and the three views.
1. Add the event log and a projection rebuild.
1. Add the unit tests and the property tests.
1. Run the acceptance scenarios.
1. Add a storage adapter and the version check.
1. Connect policy evaluation at the operation boundary.

## Testing strategy

- **Unit tests:** one test for each invariant and one test for each requirement.
- **State transition tests:** all five allowed transitions and several rejected transitions.
- **Dependency tests:** self-edge, two-node cycle, longer cycle, AND semantics, cancelled blocker, removed dependency, and root blocker chain.
- **Ownership tests:** action handoff does not change the task owner. Task handoff does not change action owners.
- **Handoff tests:** missing reason, missing requested outcome, same-owner handoff, task handoff, and history after a second handoff.
- **Property tests:** for random acyclic graphs and every non-terminal item, `ready(item)` is true exactly when every active blocker is `done`. No operation creates a cycle. Owner fields change only through ownership operations.
- **Scenario tests:** the eleven scenarios above.
- **Contract tests:** the attention queue returns only ready, non-terminal actions for the owner. The event history is append-only.
- **Concurrency tests:** two mutations with the same version. One succeeds and one is rejected.
- **Atomicity tests:** after a simulated failure during a handoff, the current owner and the latest handoff agree.
- **Durability tests:** restart the platform and compare each work item and its state.

## Observability and operations

The event history is the audit trail. It records the actor and the time for each change.

### Metrics

- `work_items_blocked`
  - Type: gauge.
  - Meaning: the number of non-terminal work items with at least one unsatisfied blocker.
  - Why: it shows the current blocked load. A sudden rise can indicate a dependency outage or a stuck workflow.
  - Source: the dependency state of each work item.
- `blocked_duration_seconds`
  - Type: histogram.
  - Meaning: for each blocking episode, the time from the first unsatisfied blocker to readiness or termination.
  - Why: it shows how long participants wait. It separates a normal cross-time-zone wait from a stuck blocker.
  - Source: the timestamps in the event history.
- `handoffs_total`
  - Type: counter.
  - Meaning: the number of accepted handoffs, labeled by work item kind and new owner type.
  - Why: it shows ownership movement and handoff adoption. A high rate can indicate churn or unclear ownership.
  - Source: the handoff records.
- `attention_queue_size`
  - Type: gauge.
  - Meaning: the number of ready, non-terminal actions for each participant.
  - Why: it shows personal load and detects an empty or overloaded queue.
  - Source: the attention queue query.
- `mutations_rejected_total`
  - Type: counter.
  - Meaning: the number of rejected mutations, labeled by rule ID and operation.
  - Why: it detects invalid clients, race conditions, and model violations. A spike after a release is a signal.
  - Source: the rejection log.

Metric rules:

- Derive each metric from stored state or the event history. Do not keep a second counter that can drift.
- Keep high-cardinality values such as work item IDs out of metric labels. Use the event log and traces for them.
- A gauge is a current value. Aggregations such as `sum`, `avg`, `min`, `max`, and `max_over_time` are query-time operations. Use `rate` or `increase` for a counter, and `avg`, `min`, `max`, or `last` for a gauge. Write the intended query when a dashboard or alert depends on it.
- Remove a metric when no decision uses it.

### Logs and alerts

- Logs: one entry for each rejected mutation with the rule ID and the actor.
- Alerts: none in v1. Add an alert when a deployed service exists.

### Runbook

- To explain a blocked item, read its active dependencies and the owner and state of each blocker.
- To rebuild a view, replay the events in version order for each work item.

## Risks and mitigations

| Risk                                                  | Impact                                                   | Mitigation                                                                                         |
| ----------------------------------------------------- | -------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| The model conflates task owner and action owner.      | The wrong participant acts, or a handoff stalls.         | Separate fields. WM-OWN-4 and WM-OWN-5 test the independence.                                      |
| A stored `blocked` state disagrees with dependencies. | A task stays blocked or resumes early.                   | Derive readiness. WM-ST-7.                                                                         |
| A dependency cycle makes readiness unstable.          | Deadlock or infinite recursion.                          | Reject cycles at write time. WM-DEP-3.                                                             |
| AND-only semantics limit real workflows.              | Teams need OR or optional blockers.                      | Keep v1 small. Add a policy-defined dependency group later.                                        |
| A cancelled blocker leaves its dependent blocked.     | The dependent waits forever.                             | The dependent owner must remove or replace the dependency. WM-DEP-10 shows it in the waiting list. |
| A parent edge is treated as a dependency.             | A valid task-to-child dependency is rejected as a cycle. | WM-DEP-4.                                                                                          |
| Two clients update one item at the same time.         | Lost update.                                             | Version check. WM-CON-1.                                                                           |
| The attention queue grows without limit.              | Participants miss work.                                  | Views are per owner. Add priority and grouping in a later EDD.                                     |

## Definition of done

- [ ] Each WM requirement has at least one test.
- [ ] WHEN the one-blocker acceptance scenario runs, the Agents platform SHALL produce each expected result in the table.
- [ ] WHEN a task has two blockers and one blocker completes, the Agents platform SHALL keep the task blocked.
- [ ] WHEN a dependency would create a cycle, the Agents platform SHALL reject it.
- [ ] WHEN an action is handed off to another participant, the Agents platform SHALL keep the task owner unchanged.
- [ ] WHEN a task is handed off, the Agents platform SHALL keep each child action owner unchanged.
- [ ] WHEN a blocker is itself blocked, the Agents platform SHALL list each root blocker with its owner.
- [ ] Markdown lint passes.
- [ ] A human reviewer approves the model.

---

_Original request (preserved):_ "Design the foundational work model for the Agents platform. Use docs/vision.md, docs/glossary.md, and docs/adr/0023-agents-platform-in-same-repository.md as context. Use use case 2.1 (cross-person blockers and handoffs) as the acceptance scenario. Deliver an EDD that defines work item kinds, states, dependency semantics, and the distinction between task owner and current action owner. Keep the model minimal and testable."
