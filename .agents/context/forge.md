# Forge Context

**Purpose**: Preserves the GitHub project profile that the forge bundle skills read before any change-request operation.

## Provider profile

- **provider**: GitHub
- **reference**: `.agents/references/github.reference.md`
- **host**: github.com
- **project**: ChristopherZhong/agents
- **default_branch**: main
- **protected_branches**: main, enforced by the active "Protected Branch" repository ruleset; the legacy branch-protection API is empty.
- **change_request_template**: `.github/pull_request_template.md`
- **dependency_installer**: `bun install`

## Authorization

- **CLI**: `gh` is authenticated as ChristopherZhong over HTTPS with an OAuth token.
- **MCP**: no forge MCP server is connected in this session; the CLI is the active path.
