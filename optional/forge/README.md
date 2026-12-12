# Forge Bundle

The provider-neutral change-request workflow. This bundle installs alone.
Add a provider bundle, such as `gitlab` or `github`, or your own provider
reference file (bring your own provider) when you want provider commands
ready in the tree. Without either, review uses the local git path and the
create and update skills ask the user for provider commands in the session.

## Contents

| Path                                              | Role                               |
| ------------------------------------------------- | ---------------------------------- |
| `agents/forge-specialist.agent.md`                | Provider I/O specialist            |
| `references/forge-conventions.reference.md`       | Shared workflow rules              |
| `references/forge-provider-contract.reference.md` | What a provider reference supplies |
| `skills/verify-forge-auth/`                       | Authorization check                |
| `skills/create-change-request/`                   | Create and template                |
| `skills/update-change-request/`                   | Refresh a body                     |
| `skills/review-change-request/`                   | Review judgment and post           |
| `prompts/`                                        | Short invocations                  |

## Install

```bash
cp --recursive optional/forge/agents optional/forge/prompts optional/forge/references optional/forge/skills .agents/
cp --recursive optional/gitlab/references .agents/
```

Replace `gitlab` with the provider bundle that the repository uses, when the
repository uses a shipped provider. Skip that copy for a bring-your-own
provider or for no provider.

## Provider profile

Record the provider profile in `.agents/context/forge.md`. The
`forge-provider-contract.reference.md` file lists the keys.

## Growth

The bundle grows to cover the full provider surface. Change requests are the
first workflow. Issues, releases, packages, and CI follow.
