# Verify Issue Auth Prompt

Verify provider authorization before any issue read or write.

Workflow reference:

- `.agents/skills/verify-issue-auth/SKILL.md`

Requirements:

- Try the provider MCP first.
- Use the provider CLI for a read or a non-body field.
- Do not fall through to a path that cannot write a formatted description or a
  markdown comment.
- Report the exact failure and the fix.
- Do not retry the same call in a loop.

Output format:

1. The path that succeeded or failed
1. The host and the authenticated user when the check passes
1. The user action that is required when the check fails
