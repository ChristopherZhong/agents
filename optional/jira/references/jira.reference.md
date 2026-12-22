# Jira Reference

Jira provider reference for the optional issue bundle. Install this bundle
with the `issues` bundle. Load this file before you create, enrich, triage,
review, or update an issue in Jira.

This file does not name a site, a project key, or an organization. The
repository supplies those values in `.agents/context/issues.md`.

## Project values

| Value              | Used for                             |
| ------------------ | ------------------------------------ |
| Site hostname      | Browse links and MCP resource lookup |
| Cloud ID           | Atlassian MCP calls                  |
| Project key        | Issue creation and JQL               |
| Issue type names   | Task, Story, Bug, and other types    |
| Epic link field ID | Issue roll-up                        |
| Component IDs      | Component assignment                 |
| PRD and EDD labels | Document type detection              |
| Readiness label    | Implementation gate                  |

## Authorization

Run the `issues` bundle `verify-issue-auth` skill before any Jira read or
write.

### Atlassian MCP

1. Call the resource discovery tool.
1. Pass when the call returns at least one resource with a cloud ID or an ID
   and a Jira site URL.
1. Record the cloud ID and the site hostname for later steps.
1. Fail on an auth error, an incomplete OAuth flow, an empty resource list, or
   a missing tool. Do not retry the same operation in a loop.

### Atlassian CLI

```bash
acli jira auth status
```

Log in when the session is absent:

```bash
acli jira auth login --web
```

### Community Jira CLI

Use this only when the environment clearly provides a community `jira` CLI.

```bash
jira me
```

## Formatted bodies

MCP is required for a formatted `description` or a markdown comment. A CLI
that stores markdown as escaped plaintext is not a fallback. Do not accept
`\#` or `\*\*` in a stored description.

After a body write, fetch the issue again with a markdown or ADF response
format. If escaped markdown is present, rewrite the body through MCP.

Known converter gaps:

| Markdown input                       | Common stored result               | Fix                              |
| ------------------------------------ | ---------------------------------- | -------------------------------- |
| Task-list checkboxes                 | Bullets with a literal `[ ]`       | Use an ADF task list             |
| A table with an empty header row     | Broken or missing header           | Give the table a real header row |
| Italic text that contains a backtick | Italic stops at the first backtick | Do not wrap code in italics      |

## Field discovery

Epic links and custom fields differ by Jira configuration.

1. List the project issue types.
1. Read the fields for the selected issue type.
1. Find the epic link field, the components, and any required custom field.
1. Use the discovered field ID in the create or edit payload.

Do not hard-code a field ID.

## Labels

An edit replaces the whole label array. Read the current labels, merge the
requested labels, and deduplicate. Never drop an unrelated label.

## Issue types and summaries

Follow the document type table in the `issues` bundle conventions reference.
Map the generic type to the project's configured Jira type before a create.

## JQL

Use JQL for search and duplicate detection. Quote a project key and a summary
fragment. Do not guess a field name; read the field metadata first.

## MCP notes

- Atlassian MCP needs a cloud ID for most calls.
- MCP and CLI authentication are independent. Either path is sufficient for a
  read.
- A formatted body write requires MCP.
