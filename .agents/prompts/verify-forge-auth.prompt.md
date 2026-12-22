# Verify Forge Auth Prompt

Verify provider authorization before any change-request or API operation.

Workflow reference:

- `.agents/skills/verify-forge-auth/SKILL.md`

Requirements:

- Read the provider reference path from the project profile in
  `.agents/context/`.
- Start with the path the workflow uses: the provider MCP for MCP tools, the
  provider CLI for change-request work.
- Use the auth status command from the provider reference.
- Probe an environment token only after the CLI status fails.
- Report the exact failure and the fix.
- Do not retry the same call in a loop.

Output format:

1. The path that succeeded, or the paths that failed
1. The host and user when the check passes
1. The user action that is required when the check fails
