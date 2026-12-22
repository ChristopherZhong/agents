# Optional Bundles

`optional/` holds opt-in bundles for a platform, a stack, or a provider. Each
bundle is a directory that mirrors `.agents/` inside it. Sync does not create
an opt-in. To install a bundle, copy it by hand and record it in
`.agents/config.yaml`; later syncs update recorded bundles. See `Validate`
below.

A bundle may name a platform or a stack. It must not name a consumer's
repository, host, organization, product, or project key.

## Forge

A forge is a code-hosting platform. It provides repositories, change requests,
issues, releases, packages, and CI.

The `forge` bundle defines the provider-neutral workflow. A provider bundle
supplies the commands, terminology, and authorization for one platform.

## Bundles

| Bundle     | Kind             | Install with | Contents                                                    |
| ---------- | ---------------- | ------------ | ----------------------------------------------------------- |
| `forge`    | Change requests  | a provider   | Neutral workflow, specialist, templates, and conventions    |
| `issues`   | Issue management | a provider   | Neutral workflow, specialist, conventions, and templates    |
| `gitlab`   | Provider         | `forge`      | GitLab commands, terminology, authentication, and MCP notes |
| `github`   | Provider         | `forge`      | GitHub commands, terminology, authentication, and MCP notes |
| `jira`     | Provider         | `issues`     | Jira commands, terminology, authentication, and MCP notes   |
| `database` | Data design      | —            | Schema architect, plan skill, conventions, and template     |

## Install

Copy the asset directories, not the bundle README:

```bash
cp --recursive optional/forge/agents optional/forge/prompts optional/forge/references optional/forge/skills .agents/
cp --recursive optional/gitlab/references .agents/
```

Replace `gitlab` with `github` for a GitHub repository.

For issues:

```bash
cp --recursive optional/issues/agents optional/issues/prompts optional/issues/references optional/issues/skills .agents/
cp --recursive optional/jira/references .agents/
```

Replace `jira` with the provider bundle that supplies the issue commands.

For the database bundle:

```bash
cp --recursive optional/database/agents optional/database/prompts optional/database/references optional/database/skills .agents/
```

## Recording an installed bundle

After you copy a bundle by hand, record it in `.agents/config.yaml`:

```yaml
optional:
  bundles: [<bundle>, ...]
  tree: <tree of optional/ at the copied commit>
```

Set `tree` with `git rev-parse <commit>:optional`. Keep `bundles` sorted. The
recorded bundles share one snapshot and advance with the core commit during
sync. Sync never installs a bundle that is not recorded.

## Provider profile

The `forge` skills read the provider reference from the project profile. Record
these values once in `.agents/context/forge.md`. `forge` installs alone —
no provider bundle is required. Add a provider bundle, or bring your own
provider (write a reference file that covers the contract sections and point
the profile `reference:` value at it), when you want provider commands ready
in the tree:

| Key                       | Meaning                                                                       |
| ------------------------- | ----------------------------------------------------------------------------- |
| `provider`                | Provider name, for display                                                    |
| `reference`               | Provider reference path, for example `.agents/references/gitlab.reference.md` |
| `host`                    | Provider host                                                                 |
| `project`                 | Project path or owner/repository                                              |
| `default_branch`          | Default branch                                                                |
| `protected_branches`      | Branches that reject direct pushes                                            |
| `change_request_template` | Repository template path, or `N/A`                                            |
| `dependency_installer`    | Command that refreshes local dependencies, or `N/A`                           |

### Issue profile

The `issues` skills read the provider reference from `.agents/context/issues.md`.
Record the values once there. `issue-provider-contract.reference.md` lists the
keys. When the same provider serves change requests and issues, copy the
provider, reference, host, and project values from `.agents/context/forge.md`.
Do not guess a value.

## Validate

Run the shipped validator after you install a bundle:

```bash
python3 .agents/scripts/validate.py --strict
```
