# Forge Bundle

The provider-neutral change-request workflow. Install this bundle with exactly
one provider bundle, such as `gitlab`, `github`, or another provider.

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

Replace `gitlab` with the provider bundle that the repository uses.

## Provider profile

Record the provider profile in `.agents/context/forge.md`. The
`forge-provider-contract.reference.md` file lists the keys.

## Growth

The bundle grows to cover the full provider surface. Change requests are the
first workflow. Issues, releases, packages, and CI follow.
