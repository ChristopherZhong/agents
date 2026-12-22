# Issue Provider Contract

A provider bundle supplies one reference file. The issue skills read it to get
command syntax, terminology, and authorization steps. When no reference file
exists, the skills ask the user for provider commands in the session. A missing
reference narrows the skills; it does not block the bundle.

This file defines what the provider reference must contain. It does not name a
provider.

## Provider profile

The consumer records these values in `.agents/context/issues.md`:

| Key               | Meaning                                                                           |
| ----------------- | --------------------------------------------------------------------------------- |
| `provider`        | Provider name, for display                                                        |
| `reference`       | Provider reference path, for example `.agents/references/<provider>.reference.md` |
| `host`            | Provider host                                                                     |
| `project`         | Project path or key                                                               |
| `issue_types`     | Configured issue type names                                                       |
| `document_labels` | Labels for a PRD or an EDD                                                        |
| `readiness_label` | Label for a ready issue                                                           |
| `parent_field`    | Field ID for the parent or epic link, or `N/A`                                    |

Record the `reference:` value as a line in the profile file. The value is the
path of the provider reference file in the consumer repository.

## Bring your own provider

A provider with no shipped bundle needs no upstream support. Write the
reference file in the consumer repository, cover the required sections below,
and point the profile `reference:` value at that file. Install the issue bundle
alone. The skills read the consumer-written file exactly as they read a shipped
provider reference. No bundle records it; sync never overwrites it, because
sync manages only files its trees name.

## Required sections

The provider reference must cover:

1. Identity and project values.
1. Authorization through the provider MCP and the provider CLI, with the exact
   commands.
1. Provider terminology for an issue, its key or number, comments, labels,
   and states.
1. Create, fetch, edit, search, comment, and label commands.
1. Field metadata discovery.
1. Formatted-body support and the known converter gaps.
1. Duplicate detection for a new issue.
1. MCP notes, including tool discovery and auth differences.

## Rules

- A provider reference may name the provider.
- A provider reference must not name a consumer's repository, host,
  organization, product, or project key.
- Project values come from `.agents/context/` or the user.
- Do not duplicate the neutral workflow. Point back to the issue skill.
