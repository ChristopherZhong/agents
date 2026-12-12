---
name: verify-forge-auth
description: Verifies provider authorization through the provider MCP or CLI before any change-request or API operation, and stops only when every path fails.
---

# Verify forge authorization

Run this before any provider API call, including a change-request command or an
MCP tool. Do not continue until authorization passes.

This skill is part of an optional forge bundle. The bundle installs alone
or with a provider bundle. This skill itself always needs a provider
reference or provider commands from the user in this session.

## When to run

- Always before a skill that creates, updates, lists, or merges a change
  request.
- Always before review I/O that fetches a change request or posts a note.
- Skip only when the parent uses local git fetch and diff with no provider API
  call and posts no note.

## Read the provider reference

Read the provider reference path from the project profile in `.agents/context/`.
The reference supplies the exact commands, auth status output, and MCP notes.
When no provider reference exists, ask the user for the auth commands in
this session. When the user cannot supply them, stop and report that
authorization cannot be verified. The parent may continue only on the
local git path.

## Pre-check paths

Start with the path the parent workflow will use: the provider MCP for
MCP-oriented work, the provider CLI for change-request work. Use the other path
as fallback. A failed path does not stop the check; continue to the next path.
Stop only when every path fails.

### 1. Provider MCP

1. Confirm that the provider MCP server is enabled in the agent harness.
1. Call a lightweight read tool. Scope the call to the project when the tool
   supports a project filter.
1. Pass when the call succeeds without an auth error.
1. Treat this path as failed when the server is unavailable, a tool is missing,
   or the call returns an auth error. Do not retry the same operation in a loop.

When OAuth is incomplete, tell the user to complete authorization in the
harness. A provider administrator may need to approve the application first.

### 2. Provider CLI

Run the auth status command from the provider reference.

- Pass when the output shows an authenticated session for the expected host and
  a token.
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

## When every path fails

Stop. Do not continue with a provider create, list, update, comment, or merge
operation. Reply with:

1. What failed.
1. How to fix it.
1. A request for confirmation after the user completes authorization.

## On success

- State the path that succeeded.
- Record the host and the authenticated user when available.
- Continue the parent workflow.

## Notes

- MCP and CLI authentication are independent. Either path is sufficient for an
  API or change-request operation.
- Prefer MCP when the parent workflow uses MCP tools. Prefer the CLI for
  change-request work.
- A git push or fetch may use separate credentials. This skill validates API
  access, not every remote git operation.
- This skill does not create, edit, or merge a change request. It only validates
  access.
