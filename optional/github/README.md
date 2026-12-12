# GitHub Provider Bundle

GitHub commands, terminology, authentication, and MCP notes for the `forge`
bundle.

## Contents

| Path                             | Role                      |
| -------------------------------- | ------------------------- |
| `references/github.reference.md` | GitHub provider reference |

## Install

Install the `forge` bundle first. Then copy this provider reference:

```bash
cp --recursive optional/forge/agents optional/forge/prompts optional/forge/references optional/forge/skills .agents/
cp --recursive optional/github/references .agents/
```

## Provider profile

Record the values in `.agents/context/forge.md`. Set `reference` to
`.agents/references/github.reference.md`.

## Scope

The reference covers `gh`, GitHub MCP, pull requests, review threads, inline
comments, and checks.
