---
name: verify-issue-auth
description: Verifies provider authorization through the provider MCP or CLI before any issue read or write, and stops only when every path fails.
---

# Verify issue authorization

Run this before any issue API call, including issue fetch, create, edit,
comment, or search. Do not guess a provider identifier or a host. Do not
continue until authorization passes.

This skill is part of an optional issue bundle. The bundle installs alone
or with a provider bundle. Provider steps need provider commands from a
provider reference or from the user in this session.

## When to run

- Always before a skill that creates, fetches, enriches, triages, or updates
  an issue.
- Always before review I/O that fetches or applies issue changes.
- Skip only when the parent uses a pasted document and makes no provider call.

## Read the provider reference

Read the provider reference path from the project profile in `.agents/context/`.
The reference supplies the exact commands, auth status output, and MCP notes.
When no provider reference exists, ask the user for the auth commands in this
session. When the user cannot supply them, stop and report that authorization
cannot be verified.

## Pre-check paths

Start with the path the parent workflow will use: the provider MCP for
MCP-oriented work, the provider CLI for issue I/O. Use the other path as a
fallback. A failed path does not stop the check; continue to the next path.
Stop only when every path fails.

### 1. Provider MCP

1. Confirm that the provider MCP server is enabled in the agent harness.
1. Call a lightweight read tool. Scope the call to the project when the tool
   supports a project filter.
1. Pass when the call succeeds without an auth error.
1. Treat this path as failed when the server is unavailable, a tool is
   missing, or the call returns an auth error. Do not retry the same operation
   in a loop.

When OAuth is incomplete, tell the user to complete authorization in the
harness. A provider administrator may need to approve the application first.

### 2. Provider CLI

Run the auth status command from the provider reference.

- Pass when the output shows an authenticated session for the expected host
  and a token.
- Treat this path as failed when the CLI is missing, the session is absent, or
  the command errors.

When the session is absent, tell the user to run the login command from the
provider reference.

### 3. Token fallback

When the CLI status fails but a token may be configured in the environment,
probe the current user with the command from the provider reference.

- Pass when the command returns the current user without an auth error.
- Treat this path as failed when it reports an unauthorized error.

Direct the user to create a token with the scopes that the provider reference
names.

## Formatted body

When the workflow must write a formatted description or a markdown comment,
use a path that supports it. When no path supports a formatted body, treat the
write as blocked and tell the user. Do not write escaped plaintext.

## When every path fails

Stop. Do not continue with a provider create, fetch, or edit. Reply with:

1. What failed.
1. How to fix it.
1. A request for confirmation after the user completes authorization.

## On success

- State the path that succeeded.
- Record the host and the authenticated user when available.
- Continue the parent workflow.

## Notes

- MCP and CLI authentication are independent. Either path is sufficient for a
  read.
- A formatted body write needs a path that supports it.
- A git operation may use separate credentials. This skill validates API
  access, not every remote git operation.
- This skill does not create, edit, or fetch an issue. It only validates
  access.
