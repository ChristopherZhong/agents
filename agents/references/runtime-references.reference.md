# Runtime References

This reference describes the runtime reference chain for agent assets. A
runtime reference occurs when an agent reads or runs a second asset while it
executes a first asset. The type of an asset comes from its suffix or
directory.

## Asset types

| Type           | Path form                            | Role                                      |
| -------------- | ------------------------------------ | ----------------------------------------- |
| Entry document | `AGENTS.md`                          | Always loaded. Routes to rules.           |
| Rule           | `*.rule.md` under `rules/`           | Binding behavior. Authority source.       |
| Prompt         | `*.prompt.md` under `prompts/`       | Short invocation. Entry point.            |
| Agent          | `*.agent.md` under `agents/`         | Delegated executor. Entry point.          |
| Skill          | `skills/<name>/SKILL.md`             | Procedure. Entry point and executed step. |
| Template       | `*.template.md` under a skill        | Output shape. Data leaf.                  |
| Reference      | `*.reference.md` under `references/` | Durable standard. Read on demand.         |
| Data           | `context/`, `docs/`, `sessions/`     | Consumer state. Never an entry point.     |
| Script         | `scripts/`                           | Tool invoked by a skill, hook, or CI.     |

## Entry points

Any entry point may start a run. No layer must start first.

- A user or coordinator request may invoke a skill directly.
- A prompt may invoke its linked skill.
- An agent definition may route work to skills and prompts.
- `AGENTS.md` and `.agents/rules/` load before task work starts.
- A hook or CI job may run a script.

## Runtime reference chain

The chain follows the execution order, not a fixed start layer.

1. Entry loads rules, then routes to a prompt, an agent, or a skill.
1. A prompt loads its skill. A skill may point back to its prompt for
   discovery only.
1. An agent may delegate to a skill, or load a reference and a rule.
1. A skill may run a prerequisite skill. A skill reads references, rules,
   context, and templates as inputs.
1. A reference may cite a rule, a skill, or a second reference.
1. A rule may route a task to a skill or a reference.
1. Templates, context, and scripts consume data. Templates do not route
   work.

Dynamic edges do not use a fixed path. A skill may select a provider
reference from the project profile in `.agents/context/`. The selected
reference then supplies commands, terminology, and authorization steps.

## Edge classes

| Class     | Meaning                                                                                                                                                                                                              | Cycle rule                                              |
| --------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------- |
| Discovery | Helps a reader find the paired asset. Example: prompt to skill and skill to prompt. This is a product convention for discoverability, not a functional requirement. No asset needs a discovery back-link to execute. | A direct prompt and skill pair may cycle by convention. |
| Mandatory | The executor must read or run the target. Example: a skill runs a prerequisite skill.                                                                                                                                | Must not cycle.                                         |
| Authority | The target owns the binding decision. Example: a reference defers to a rule.                                                                                                                                         | Must not cycle.                                         |
| Data      | The executor reads or writes state. Example: a skill reads context.                                                                                                                                                  | Must not cycle back.                                    |

## Observed type edges

The payload uses these runtime edges today.

| From           | To                                           |
| -------------- | -------------------------------------------- |
| entry document | rules, prompts, references, skills, scripts  |
| agent          | agent, prompt, skill, reference              |
| prompt         | skill, reference                             |
| skill          | prompt, skill, reference, rule, script, data |
| reference      | skill, reference                             |
| rule           | skill, reference, rule                       |

## Cycle rules

- Keep mandatory edges acyclic. A directed cycle in mandatory edges can
  loop delegation or block completion.
- Keep authority edges acyclic. A cycle hides the owner of a decision.
- Allow a direct prompt and skill pair to cycle for discovery by
  convention only. Execute the link in one direction only. The back-link
  from skill to prompt is not functionally required.
- Do not add a back-link from a mandatory reference to the skill that
  must read it. Put routing in an entry asset instead: a prompt, an
  agent, or `AGENTS.md`.
- Name an authority in prose when a path link back creates a cycle. The
  work-state references name the work-state rule without a path link for
  this reason.
- Treat a mutual reference pair as accepted only when a human reviews
  the pair and records the reason in the validator.

## Future direction

A future change may replace discovery cycles with a strict DAG over all
runtime references. That change keeps only forward edges, names paired
assets in prose without a path back-link, and uses a generated catalog
for reverse discoverability. Until that change lands, the accepted
cycles below remain accepted by convention, not by functional need.

## Accepted cycles

The validator accepts these cycles by convention and records the reason
for each.

- Prompt and skill pairs: entry and procedure link to each other for
  discovery.
- The review assets suite: the umbrella skill loads subskills. Subskills
  name the suite for discovery.
- The EARS and STE100 standards suite: the two references and their
  review skills cite each other and the interview skill.
- The sync agents suite: the sync skill, its summary template, and the
  onboarding flow reference cite each other.
- The composition and contradiction skills: each names the other's
  scope to prevent overlap.

Any other cycle is a warning. Break the cycle, reclassify the edge as
discovery with a recorded reason, or remove the back-link.
