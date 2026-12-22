# Jira Bundle

Jira provider reference for the optional issue bundle. Install this bundle
together with `issues`.

## Contents

| Path                           | Role                                                      |
| ------------------------------ | --------------------------------------------------------- |
| `references/jira.reference.md` | Jira commands, terminology, authentication, and MCP notes |

## Install

```bash
cp --recursive optional/issues/agents optional/issues/prompts optional/issues/references optional/issues/skills .agents/
cp --recursive optional/jira/references .agents/
```

The helper installs `issues` as a dependency:

```bash
python3 .agents/skills/manage-optional-bundles/manage-optional-bundles.py install --bundle jira
```

## Project values

Record the site, cloud ID, project key, field metadata, labels, and issue types
in `.agents/context/issues.md`. The reference lists the values.
