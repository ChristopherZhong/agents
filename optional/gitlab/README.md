# GitLab Provider Bundle

GitLab commands, terminology, authentication, and MCP notes for the `forge`
bundle.

## Contents

| Path                             | Role                      |
| -------------------------------- | ------------------------- |
| `references/gitlab.reference.md` | GitLab provider reference |

## Install

Install the `forge` bundle first. Then copy this provider reference:

```bash
cp --recursive optional/forge/agents optional/forge/prompts optional/forge/references optional/forge/skills .agents/
cp --recursive optional/gitlab/references .agents/
```

## Provider profile

Record the values in `.agents/context/forge.md`. Set `reference` to
`.agents/references/gitlab.reference.md`.

## Scope

The reference covers `glab`, GitLab MCP, merge requests, discussions, inline
comments, and pipelines.
