# Jira Bundle

Jira issue I/O for repositories that use Jira.

## Contents

| Path                                       | Role                              |
| ------------------------------------------ | --------------------------------- |
| `agents/jira-specialist.agent.md`          | Jira I/O specialist               |
| `references/jira-conventions.reference.md` | Field, label, and body rules      |
| `skills/verify-jira-auth/`                 | Authorization check               |
| `skills/create-jira-issue/`                | Create an issue                   |
| `skills/enrich-jira-issue/`                | Expand an issue into a PRD or EDD |
| `skills/triage-jira-issue/`                | Size and readiness                |
| `skills/review-jira-issue/`                | Review I/O                        |
| `prompts/`                                 | Short invocations                 |

## Install

```bash
cp --recursive optional/jira/agents optional/jira/prompts optional/jira/references optional/jira/skills .agents/
```

## Project values

Record the site, cloud ID, project key, field metadata, labels, and issue types
in `.agents/context/`. The reference lists the values.
