# Orchestration

Use this rule when one request spans more than one skill or agent.

## When to orchestrate

- The request names more than one deliverable.
- No single skill covers the request.
- The request needs a sequence of steps with different owners.

When one skill covers the request, use it directly. Do not orchestrate.

## Workflow

1. Classify the request. State the outcome, the constraints, and the asset
   that owns each part.
1. Write an ordered plan. Name one owner per step: a skill, an agent, or the
   user.
1. List missing inputs and open decisions. Ask before the first step.
1. Present the plan. Get approval before work starts.
1. Work through the plan in order. Report each result.
1. Stop and ask when a step fails, the scope changes, or two assets conflict.
1. Report the result with the evidence that proves it.

## Boundaries

- Do not invent a skill or agent. If no owner exists, say so and ask.
- Do not restate a skill's workflow. Reference the owning skill.
- Do not start without an approved plan.
- Do not run steps in parallel when they share files or state.
- This rule is routing guidance only. It does not add a runtime, a mode
  contract, or a flow runner.
