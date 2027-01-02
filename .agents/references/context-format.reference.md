# Context Format

Use this format for a new `.agents/context/<topic>.md` file. Replace the title
and section names with the topic.

```markdown
# Topic Context

**Purpose**: State what this note preserves for future work.

## Focused section

- **Term or pattern**: State the verified fact, decision, invariant, or
  convention.
```

## Format checks

- Use an existing context file when it matches the topic.
- Create a new file only when the durable information does not fit an existing
  file.
- Keep the note concise and specific to this repository.
- Record verified facts, decisions, invariants, and terms.
- Leave out temporary brainstorming, rejected ideas, and facts that are obvious
  from nearby code.
- Cite the source file, command, or decision when the fact is not obvious.
- Keep secrets and personal data out of context notes.
- For binding behavior, see `.agents/rules/work-state.rule.md`.
