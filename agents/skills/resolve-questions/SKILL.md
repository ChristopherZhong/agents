---
name: resolve-questions
description: Use when QUESTIONS.md or SUGGESTIONS.md contains explicit answers or accepted decisions that should be applied to repository files and removed from the open backlog.
---

# Question Resolution

Use this skill when the repository has recorded answers inside `QUESTIONS.md` or accepted decisions inside `SUGGESTIONS.md` and those decisions should now be turned into concrete updates.

User-facing prompt reference:

- `.agents/prompts/resolve-answered-questions.prompt.md`

Use that prompt when you want a short reusable invocation for this workflow. Treat this skill as the procedural source of truth and keep the prompt concise.

## Inputs to inspect

- `QUESTIONS.md`
- `README.md`
- `SUGGESTIONS.md`
- `.agents/agents/`
- `.agents/prompts/`
- `.agents/skills/`

See `AGENTS.md` for repository-wide guidance.

`QUESTIONS.md` and `SUGGESTIONS.md` are optional. If neither exists, report
that there is nothing to resolve and stop. Do not create them.

## Workflow

1. Read `QUESTIONS.md` when present and identify which questions have explicit answers attached.
1. Read `SUGGESTIONS.md` when present and identify which suggestions have been explicitly accepted or converted into clear decisions.
1. Apply those answers or accepted decisions to the relevant files instead of leaving them as comments only.
1. Remove or rewrite the resolved question entries in `QUESTIONS.md` when that file exists, so it remains an open backlog.
1. Remove or rewrite the resolved suggestion entries in `SUGGESTIONS.md` when that file exists, so it remains a backlog of still-open ideas.
1. If the decision reveals a repeated maintenance pattern, propose an agent,
   prompt, or skill update and get approval before adding or changing it.
1. Keep unresolved or ambiguous items in whichever of `QUESTIONS.md` and `SUGGESTIONS.md` exists.

## Output expectations

- Answered questions and accepted suggestions should result in concrete repository updates.
- `QUESTIONS.md` and `SUGGESTIONS.md`, when present, should contain only unresolved items after the task.
- Repeated workflows should gain reusable AI assets when that will reduce future prompting overhead.
