# Verify GitLab Auth Prompt

Verify GitLab authorization before any merge-request or API operation.

Workflow reference:

- `.agents/skills/verify-gitlab-auth/SKILL.md`

Requirements:

- Start with the path the workflow uses: GitLab MCP for MCP tools, `glab` for
  merge-request work.
- Use `glab auth status` for the CLI path.
- Probe an environment token only after `glab auth status` fails.
- Report the exact failure and the fix.
- Do not retry the same call in a loop.

Output format:

1. The path that succeeded, or the paths that failed
1. The host and user when the check passes
1. The user action that is required when the check fails
