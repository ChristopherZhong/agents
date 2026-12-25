# Glossary

Provisional definitions for the Agents platform. They are a working agreement, not a settled model. They do not settle the relationship between a task, an action, a workflow, and an agent run.

## Work model

- **Action:** one concrete unit of work. A participant can assign, block, claim, or complete an action. An action is the usual unit in an attention queue.
- **Agent run:** one limited execution of an agent on an action or task. The platform can retry a run. A run does not own the work.
- **Authoritative work state:** the copy of work state that the platform treats as correct when copies disagree.
- **Task:** a goal owned by a participant or a team. A task can span many actions.
- **Work item:** one tracked unit in the Work Graph. Tasks, actions, workflow instances, and agent runs are kinds of work items.
- **Work state:** the current set of work items and their states, held in the Work Graph.
- **Workflow instance:** one execution of a workflow definition. It contains actions and keeps their state.

## Participants

- **Credential:** a secret that identifies a participant or connector to a system.
- **Front door:** the shared platform entry point that authenticates each caller. The front door exists as a shared entry point. Its placement is proposed: a separate component, as the diagram in `docs/vision.md` shows. A deployment can have no front door. In that deployment, each engine authenticates callers at each entry point.
- **Identity and team directory:** one external dependency with two responsibilities. The external identity function owns credentials and worker registration. The external team-directory function owns teams, roster, and membership definition. For the moment, a deployment can source the directory from a single sign-on provider, such as AWS Cognito or Microsoft Entra. Treat this sourcing as provisional.
- **Owner:** the participant or team responsible for a work item. The owner can change while the work item stays the same.
- **Participant:** a human or an authorized agent that can own, act on, or decide about work.
- **Worker:** the process that acts on a work item for a participant. A worker holds the claim and renews its lease. A claim is granted to one participant and held by one worker at a time.

## Personal view

- **Agenda:** the start-of-day view of a participant's attention queue, ready work, waiting work, changes while away, and schedule.
- **Attention queue:** a participant's list of work items that need action. It separates explicit items from inferred items.
- **Client:** an application or device that reads and writes work state for a participant.
- **Personal Workspace:** the component that shows a participant's agenda, attention queue, approvals, waiting work, history, and explanations.

## Coordination

- **Claim:** an exclusive right to act on a work item. A claim expires. The Coordination Engine enforces each claim as one atomic operation.
- **Eligibility:** the result of the evaluation `eligibility(participant, work item, action)`. The Coordination Engine hosts this evaluation for each claim request. The evaluation applies the rule definitions that the Policy Engine owns.
- **Fencing token:** a token that increases with each claim grant for one work item. Only the current token authorizes claim operations on the work item. A superseded token authorizes no operation.
- **Lease:** the limited lifetime of a claim. When a lease expires, another participant can recover the work.

## Governance

- **Automatic mutation:** a mutation that the platform applies without a person performing it.
- **Autonomous action:** an action that an agent decides and performs without human approval.
- **Mutation:** a change to state outside the platform, such as a merge, a deployment, or a sent message.
- **Policy:** a declared rule at the organization, team, project, or workflow level. A policy is a hard constraint, a workflow requirement, or a preference.
- **Policy scope:** a set of work items or claims that policy rules govern. The Policy Engine defines each limit for a scope. The Coordination Engine counts the active claims in each scope at grant time.

## Extensibility

- **Agent harness:** the environment that runs an agent. It reads instructions and executes tool calls. You can replace the harness without replacing the Agent Runtime.
- **Connector:** an adapter to an external system. Examples are GitHub, Slack, Jira, email, and calendars.
