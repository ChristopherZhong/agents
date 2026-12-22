# Forge Provider Contract

A provider bundle supplies one reference file. The forge skills read it to get
command syntax, terminology, and authorization steps. When no reference file
exists, the skills ask the user for provider commands in the session, or use
the local git path where one is defined. A missing reference narrows the
skills; it does not block the bundle.

This file defines what the provider reference must contain. It does not name a
provider.

## Provider profile

The consumer records these values in `.agents/context/forge.md`:

| Key                       | Meaning                                                                           |
| ------------------------- | --------------------------------------------------------------------------------- |
| `provider`                | Provider name, for display                                                        |
| `reference`               | Provider reference path, for example `.agents/references/<provider>.reference.md` |
| `host`                    | Provider host                                                                     |
| `project`                 | Project path or owner/repository                                                  |
| `default_branch`          | Default branch                                                                    |
| `protected_branches`      | Branches that reject direct pushes                                                |
| `change_request_template` | Repository template path, or `N/A`                                                |
| `dependency_installer`    | Command that refreshes local dependencies, or `N/A`                               |

Record the `reference:` value as a line in the profile file. The value is the
path of the provider reference file in the consumer repository.

## Bring your own provider

A provider with no shipped bundle needs no upstream support. Write the
reference file in the consumer repository, cover the required sections below,
and point the profile `reference:` value at that file. Install the forge
bundle alone. The skills read the consumer-written file exactly as they read
a shipped provider reference. No bundle records it; sync never overwrites it,
because sync manages only files its trees name.

## Required sections

The provider reference must cover:

1. Identity and project values.
1. Authorization through the provider MCP and the provider CLI.
1. Provider terminology for a change request, its number, its threads, and its
   checks.
1. Create, update, list, view, and diff commands.
1. Duplicate detection for the source branch.
1. Review fetch and post commands.
1. Inline comment and thread resolution commands.
1. Check or pipeline status commands.
1. Branch and push safety that matches the provider.
1. MCP notes, including tool discovery and auth differences.

## Growth

The forge bundle grows to cover the full provider surface. When a new workflow
is added, add its section to this contract and to each provider reference:

- issues
- releases and tags
- packages
- CI and pipeline runs
- repository settings

## Rules

- A provider reference may name the provider.
- A provider reference must not name a consumer's repository, host,
  organization, product, or project key.
- Project values come from `.agents/context/` or the user.
- Do not duplicate the neutral workflow. Point back to the forge skill.
