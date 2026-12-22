# Issues Bundle

The provider-neutral issue-management workflow. This bundle installs alone.
Add a provider bundle, such as `jira` or `github`, or your own provider
reference file (bring your own provider) when you want provider commands
ready in the tree. Without either, the skills ask the user for provider
commands in the session.

## Contents

| Path                                              | Role                               |
| ------------------------------------------------- | ---------------------------------- |
| `agents/issue-specialist.agent.md`                | Issue I/O specialist               |
| `references/issue-conventions.reference.md`       | Shared workflow rules              |
| `references/issue-provider-contract.reference.md` | What a provider reference supplies |
| `skills/verify-issue-auth/`                       | Authorization check                |
| `skills/create-issue/`                            | Create an issue                    |
| `skills/enrich-issue/`                            | Expand an issue into a PRD or EDD  |
| `skills/triage-issue/`                            | Size and readiness                 |
| `skills/review-issue/`                            | Review judgment and I/O            |
| `prompts/`                                        | Short invocations                  |

## Install

```bash
cp --recursive optional/issues/agents optional/issues/prompts optional/issues/references optional/issues/skills .agents/
cp --recursive optional/jira/references .agents/
```

Replace `jira` with the provider bundle that the repository uses.

## Project profile

Record the project values in `.agents/context/issues.md`. The
`issue-provider-contract.reference.md` file lists the keys.

## Growth

The bundle grows with the issue lifecycle. Creation, enrichment, triage, and
review are the first workflow.
