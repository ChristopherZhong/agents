# Agents: Product Vision and Architecture

**Repository:** [ChristopherZhong/agents](https://github.com/ChristopherZhong/agents)
**Status:** Draft concept and proposed architecture
**Owner:** Christopher Zhong
**Updated:** 2026-12-21

This document states the product direction and the proposed architecture. It is a draft. Sections 4 and 5 state binding requirements with `SHALL`. Other sections use `should` for a recommendation, `can` for a capability, and `could` for an unvalidated possibility. The document describes the intended product in the present tense.

## 1. Vision

The Agents platform is a distributed, policy-driven system for multi-agent work. Humans and AI agents collaborate across tools, machines, teams, and time zones. The platform keeps durable context about work, dependencies, responsibilities, and policies. People and agents can then act on the items that need their attention. They do not track each handoff by hand.

The goal is not only orchestration between agents. People are participants in the workflow too. A person can own work, act on it, make decisions, and hand off work, as an agent can. Policy can give a person final authority over a decision. Technical and nontechnical people can use the same workflow.

### Core principles

- **Work-centric:** model the state of work independently of any agent or application.
- **Human and agent collaboration:** people and authorized agents can hand off work to each other.
- **Durable and distributed:** the platform tracks work while participants are offline or use another device.
- **Policy-driven:** teams configure the rules for collaboration and autonomy. The rules are not fixed in code.
- **Personalized:** each participant sees the shared work through a personal view.
- **Transparent:** show source evidence and an audit trail for each action and recommendation.
- **Extensible:** you can replace models, agent harnesses, connectors, and runtimes.

### Terminology

The [glossary](glossary.md) defines the terms in this document. The definitions are provisional.

## 2. Key use cases

These use cases are examples, not commitments. They move from ownership and handoffs to the personal view, review workflows, coordination, and a multi-party lifecycle.

### 2.1 Cross-person blockers and handoffs

A developer implements a feature and needs a decision from the product manager. The developer creates a blocking action and assigns it to the product manager. The developer continues with other tasks. The developer still owns the task. The next action belongs to the product manager. When the product manager opens the platform, the clarification appears in **Needs your attention**. When the product manager resolves the clarification, the dependency changes state. The developer then sees that work can resume.

Key design details:

- Distinguish the **task owner** from the **current action owner**.
- Represent each dependency explicitly, including multiple blockers at the same time.
- A completed dependency unblocks a task only when the task also meets the other required conditions.
- Preserve the context and the reason for the handoff.

### 2.2 Delegation during leave

A person delegates their attention queue to a teammate for two weeks. Policy sets what the teammate can do and what stays with the owner. For example, the teammate can approve routine requests but cannot make a hiring decision. When the owner returns, the platform returns open items to the owner. The owner sees what was decided, what is waiting, and what needs the owner again. The delegate's decisions remain in effect, and the platform records the delegate as the actor. Policy can require the owner to re-approve a high-risk decision. The platform shows a conflict when the owner and the delegate both changed the same item.

Key design details:

- Record the delegation period and the delegate.
- Keep the original owner visible on each work item.
- Audit each action that the delegate performs.
- Show the delegate's decisions in the owner's history.

### 2.3 Follow-the-sun handoff

At the end of the day, a participant hands off an open task with context. A participant in the next time zone continues the work. The platform tracks the task while everyone is offline.

Key design details:

- Summarize the state, the next action, and the open questions in the handoff.
- Keep the task owner and the current action owner separate.
- Show the handoff in the next participant's attention queue.

### 2.4 Start-of-day personal agenda

Before a participant starts work, authorized agents collect changes from Slack, email, the calendar, Jira, and other connected systems. They select the changes that relate to the participant's work. The participant sees:

- **Needs your attention:** explicit requests, approvals, replies, and decisions.
- **Ready to continue:** tasks whose blockers are resolved.
- **Waiting on others:** work that needs no action from the participant now.
- **While you were away:** changes across time zones, linked to their sources.
- **Schedule:** meetings, deadlines, and upcoming commitments.

The attention queue separates explicit facts and assignments from inferred suggestions. A participant can inspect why an item appears.

### 2.5 Pull request lifecycle with AI assistance

1. A developer opens a pull request.
1. Authorized AI agents examine the pull request. They propose or apply fixes when policy allows.
1. Tests and checks run. Feedback can start another cycle of review and fixes.
1. When the task meets the configured readiness conditions, the workflow requests a human review.
1. The author's task enters the waiting-for-review state.
1. Reviewers see the requests that need action in their own workspaces.
1. An approval or a request for changes updates the workflow. The pull request can then return to an authorized agent or to its author.
1. The process repeats until the work meets the completion requirements.

**Important policy requirement:** minimum approvals and maximum concurrent reviewers are separate settings. Each team configures both settings. They are not universal rules.

- Team A can allow at most one reviewer at a time and require one approval.
- Team B can require two approvals.
- Team C can allow at most one reviewer at a time and require two approvals in sequence.

### 2.6 Multidisciplinary design review

A product manager writes a product requirements document. An agent reviews it for requirement quality. The workflow assigns blocking actions to a designer and an engineer. The task unblocks only when the designer and the engineer approve and the agent has no open issue.

Key design details:

- Track each reviewer as a separate blocker.
- Show the agent findings as recommendations, not approvals.
- Require a human decision for each disputed finding.

### 2.7 Incident response with lease recovery

A production alert opens an incident. The on-call engineer claims the incident. If the engineer goes offline and does not renew the lease, the lease expires. Another responder can then claim the incident. Policy decides which agent actions run autonomously and which need human approval. For example, an agent can collect logs without approval. A rollback or a customer notice needs approval from a responder.

Key design details:

- Link each action to the alert and to the audit log.
- Show the current owner and the claim expiry in the incident view.
- Keep the incident open until the completion conditions are met, not only until the alert clears.

### 2.8 Risk-based release approval

A release workflow gathers checks and evidence. Policy sets the approval rules for each risk level. For example, a low-risk change needs one approver. A production database migration needs a database administrator. Policy can limit deployment to one at a time. Policy can let agents prepare the release, but not approve it.

Key design details:

- Treat minimum approvals, maximum concurrent reviewers, and required roles as separate policy dimensions.
- Record why the workflow required each approver.
- Hold the deployment claim until the release finishes or the lease expires.

### 2.9 New-hire onboarding

A new hire joins a team. One workflow instance spans the new hire, the manager, the information technology team, and an agent. The dependencies are explicit: a laptop, then accounts, then access, then the first task. Access policy limits what each participant can see. The new hire sees the next step and who owns it.

Key design details:

- Model each provisioning step as an action with an owner.
- Block the first task until all required access is in place.
- Do not show private manager notes to the new hire.

## 3. Proposed architecture

These components are recommendations. They are not implementation commitments.

The diagrams in this section use three layers. Each diagram is complete for its layer. No diagram borrows an edge from another layer. Message sequence detail belongs in the component EDDs.

### Architecture diagrams

#### Ownership layer

This diagram shows the owner of each responsibility. It shows no request path and no event path. The shared platform front door is a separate component. A dashed outline marks the front door as proposed. The identity and team directory is one external boundary with two boxes.

```mermaid
flowchart LR
    subgraph Participants["Entry surfaces"]
        PW["Personal Workspace<br/>owns: agenda and attention-queue presentation"]
        AR["Agent Runtime<br/>owns: agent execution through a replaceable harness"]
    end
    FD["Shared platform front door<br/>proposed<br/>owns: authentication"]
    subgraph Core["Platform components"]
        WG["Work Graph<br/>owns: work items, owners, and state"]
        ES["Event System<br/>owns: event delivery, deduplication, and retry"]
        WF["Workflow Engine<br/>owns: durable transitions and lifecycle"]
        POL["Policy Engine<br/>owns: rule definitions and limit values"]
        CE["Coordination Engine<br/>owns: eligibility evaluation, claims, leases, and fencing"]
        INT["Integration Layer<br/>owns: connectors and external event mapping"]
    end
    subgraph Directory["Identity and team directory - one external dependency"]
        ID["Identity<br/>owns: credentials and worker registration"]
        TEAM["Team directory<br/>owns: teams, roster, and membership definition"]
    end
    style FD stroke-dasharray:5,5
```

The Work Graph owns each work item and each owner. The Policy Engine owns each rule definition. The Coordination Engine hosts eligibility evaluation. The Coordination Engine enforces each claim atomically. The Event System delivers events to the components that need them.

Revisit the front door placement if a deployment has no front door. In that deployment, each engine authenticates callers at each entry point. Revisit the directory boundary if a deployment needs separate identity and team components. For the moment, a deployment can source the identity and team directory from a single sign-on provider, such as AWS Cognito or Microsoft Entra.

#### Synchronous requests layer

This diagram shows each synchronous request path at vision level. It shows no event path. The Event System has no synchronous request path in this layer.

```mermaid
flowchart LR
    H["Participant"]
    FD["Shared platform front door<br/>proposed: authentication"]
    PW["Personal Workspace"]
    AR["Agent Runtime"]
    CE["Coordination Engine"]
    WG["Work Graph"]
    WF["Workflow Engine"]
    POL["Policy Engine"]
    ID["Identity"]
    TEAM["Team directory"]
    INT["Integration Layer"]
    EXT["External systems"]
    H --> FD
    FD -.->|"authenticated context"| PW
    FD -.->|"authenticated context"| AR
    FD -.->|"validate credentials"| ID
    PW -->|"claim request with authenticated context"| CE
    AR -->|"claim request with worker identity"| CE
    PW -->|"query views and mutate work items"| WG
    PW -->|"approval decisions"| WF
    AR -->|"read work; submit results under a claim"| WG
    AR -->|"authorization check for an agent action"| POL
    CE -->|"owner, kind, state, and version"| WG
    CE -->|"worker registration binding"| ID
    CE -->|"membership and role facts"| TEAM
    CE -->|"synchronous eligibility and limit evaluation"| POL
    WG -->|"validate fencing token"| CE
    WF -->|"verified state; apply transitions"| WG
    WF -->|"synchronous transition evaluation"| POL
    INT -->|"scoped credentials for connectors"| ID
    INT <-->|"connectors with scoped permissions"| EXT
    style FD stroke-dasharray:5,5
```

The Coordination Engine sends each eligibility request to the Policy Engine synchronously. This vision decision supersedes the configuration wording in `docs/edd/coordination-engine.md`. Revise that EDD to match this diagram. Revisit synchronous delivery if evaluation latency or rule divergence forces configuration delivery or a separate eligibility component.

#### Events layer

This diagram shows each publisher and each subscriber of work events. It shows no synchronous request path. The Event System is the delivery hub in this layer.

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
    ES -->|"deliveries to resume"| WF
    ES -->|"terminal and handoff causes"| CE
    ES -->|"new work events"| AR
```

The Work Graph, the Workflow Engine, the Coordination Engine, and the Integration Layer publish events. The Personal Workspace, the Workflow Engine, the Coordination Engine, and the Agent Runtime subscribe to events. The Policy Engine, the front door, and both directory boxes publish no work events and subscribe to no work events.

### Work Graph

The Work Graph records tasks, actions, owners, dependencies, blockers, external resources, and state transitions. It answers three questions: what needs action, why an item is blocked, and which participant must intervene.

### Event System

The Event System receives work events from the Work Graph, the Workflow Engine, the Coordination Engine, and the Integration Layer. It delivers each event to the components that need it. It removes duplicate events, retries failed delivery, and reconciles state with external systems.

### Workflow Engine

The Workflow Engine manages durable transitions, pauses, resumptions, retries, and lifecycle rules. It evaluates each transition against policy and verified state.

### Policy Engine

The Policy Engine owns rule definitions at the organization, team, project, and workflow levels. It separates enforceable constraints, workflow requirements, and preferences. It applies explicit precedence to decide which rule can be overridden. Other components apply these rules. The Coordination Engine hosts eligibility evaluation for claims, and enforces each claim atomically.

### Coordination Engine

The Coordination Engine provides atomic claims, leases, concurrency limits, and protection from stale workers. It does not own ownership. The Work Graph owns each work item owner, and each ownership change. A claim is exclusive and expires. The engine enforces each claim as one atomic operation, so two simultaneous requests cannot both succeed.

### Agent Runtime

The Agent Runtime executes the agent tasks, tool calls, analyses, and recommendations that policy permits. It runs agents through an agent harness. You can replace the model provider and the agent harness.

### Personal Workspace

The Personal Workspace shows a participant's agenda, pending approvals, waiting work, history, and explanations. Technical and nontechnical participants use the same work state through different interfaces.

### Integration Layer

The Integration Layer connects systems such as GitHub, Slack, Jira, email, and calendars. It uses approved identities and scoped permissions. It maps integration events to internal work concepts, so an external system is not the only source of business logic.

## 4. Policy semantics

Minimum approvals, maximum concurrent reviewers, allowed autonomous actions, and assignment permissions are independent dimensions. A team can permit at most three concurrent reviewers and require two approvals. Another team can permit at most one concurrent reviewer and require two approvals in sequence.

Example policy configuration:

```yaml
organization:
  constraints:
    autonomous_merge_allowed: false
teams:
  alpha:
    pull_request:
      minimum_approvals: 1
      maximum_concurrent_reviewers: 1
  beta:
    pull_request:
      minimum_approvals: 2
      maximum_concurrent_reviewers: 3
```

A policy can cover task delegation, external communications, code modification, escalation, review, and deployment. The Agents platform SHALL enforce each hard constraint in trusted code. The Agents platform SHALL NOT leave a hard constraint to a large language model's interpretation. The Agents platform SHALL make each decision auditable and explainable.

## 5. Reliability and security requirements

- WHEN a workflow instance or agent run is interrupted by a restart, the Agents platform SHALL resume it from the last durable state.
- WHILE a participant is offline, the Agents platform SHALL keep each work item durable.
- IF the Agents platform receives a duplicate event, THEN the Agents platform SHALL process the event once.
- WHEN a connected system reports state that differs from the Work Graph, the Agents platform SHALL reconcile the difference according to policy.
- The Agents platform SHALL grant each claim to one participant at a time.
- The Agents platform SHALL expire a claim when the claim's lease ends.
- IF a worker does not renew its lease, THEN the Agents platform SHALL release the worker's claim.
- The Agents platform SHALL enforce identity, role, team, and project boundaries for each request.
- The Agents platform SHALL scope each credential to one participant.
- The Agents platform SHALL grant each participant the minimum permissions that the participant's work needs.
- WHEN an agent requests an action, the Agents platform SHALL check that policy authorizes the action before the action runs.
- The Agents platform SHALL keep personal private context separate from team-shared work state.
- The Agents platform SHALL record each human action and each agent action in the audit log.
- The Agents platform SHALL record whether an agent action was autonomous in the audit log.
- The Agents platform SHALL attach a source link to each inferred work item.
- The Agents platform SHALL attach a confidence label to each inferred work item.
- WHEN policy classifies a mutation as risky or consequential, the Agents platform SHALL require approval before the platform applies the mutation.

## 6. Initial delivery roadmap (proposed)

1. Formalize work items, states, and dependency semantics.
1. Implement shared work state for two participants, including handoffs, delegation, and personal attention queues.
1. Add durable events and workflow transitions.
1. Establish configurable policies and auditable authorization.
1. Add atomic claims and coordination leases.
1. Integrate an agent runtime with tool execution that policy permits.
1. Connect GitHub and implement the pull request feedback and review lifecycle.
1. Add Slack, Jira, email, and calendar connectors.
1. Build the personal daily agenda from connected sources.
1. When the core workflow is validated, explore managed team deployment and commercial features.

The use cases in Section 2 validate these steps. They are not separate milestones.

## Product non-goals

- The platform is not a project management suite. It coordinates work and handoffs, and it connects to issue tracking instead of replacing it.
- The platform is not a communication tool. It does not replace Slack, email, or a calendar. It reads from them and links to their sources.
- The platform is not a fully autonomous organization. Agents act under policy. A person remains accountable for the decisions that policy assigns to them.
- The platform is not an agent framework or a model provider. The Agent Runtime is a component, and the model provider and agent harness are replaceable.
- The platform is not only a hosted service. The core is open source. The managed offering is one way to run it.

## 7. Potential business model (unvalidated)

An open-source core for personal use could build trust and adoption. A managed team offering could charge for hosted shared work state, coordination between participants, and administration for large organizations. Higher tiers could add centralized policy, single sign-on, advanced audit, and support. Pricing and packaging require real customer validation. Software as a service would need active operation at the start.

## 8. Open questions

1. Is the authoritative work state centralized, federated, or hybrid, given that participants and devices are distributed?
1. When do workflow instances and agent runs enter the work model, and how do they relate to tasks and actions?
1. How do clients reconcile conflicting updates after an offline period?
1. What is the model for policy inheritance and conflict resolution?
1. How can teams define custom workflows without weakening the safety guarantees?
1. Which data is local and private, and which data is shared with a team?
1. Which system is authoritative when external state and Work Graph state conflict?
1. Where is the boundary between an agent recommendation and an automatic mutation?
1. What belongs in the open-source core, and what belongs in a managed offering?
1. Where does the shared platform front door sit: as a separate component, or hosted at the Personal Workspace and Agent Runtime entry points?
1. Is single sign-on sourced identity a core deployment option, or a managed-tier feature?
1. Which components own private-context separation, inferred-item source and confidence labels, and workflow instance and agent run resumption in v1?
1. Which component owns external tool calls and connector actions: the Agent Runtime, or the Integration Layer?

## Summary

**The Agents platform should know what work must happen next and who or what must do it. It should also know which dependencies and policies govern the work, and how responsibility moves between humans and AI agents.**
