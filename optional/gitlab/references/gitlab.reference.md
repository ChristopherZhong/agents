# GitLab Reference

GitLab provider reference for the optional forge bundle. Install this bundle
with the `forge` bundle. Load this file before you create, update, or review a
merge request.

This file does not name a host, a project path, or an organization. The
repository supplies those values.

## Project values

Read the repository project profile from `.agents/context/` when it exists. Ask
the user when a value is missing. Do not guess.

| Value                  | Used for                                |
| ---------------------- | --------------------------------------- |
| GitLab host            | Authentication and browse links         |
| Project path           | API calls and merge-request links       |
| Default branch         | Branch checks and fallback diff base    |
| Protected branches     | Push and merge guards                   |
| Merge-request template | Merge-request body structure            |
| Dependency installer   | Local dependency refresh after checkout |

Record these values once in `.agents/context/forge.md`. Do not repeat them in
every skill.

## Terminology

| Forge term            | GitLab term       |
| --------------------- | ----------------- |
| Change request        | Merge request     |
| Change-request number | Merge-request IID |
| Review thread         | Discussion        |
| Check status          | Pipeline status   |

## Authorization

Run the forge authorization workflow before any GitLab API call. Stop when
every authorization path fails. Do not retry the same call in a loop.

### 1. GitLab MCP

1. Confirm that the GitLab MCP server is enabled in the agent harness.
1. Call a lightweight read tool. Scope the call to the project when the tool
   supports a project filter.
1. Pass when the call succeeds without an auth error.

When OAuth is incomplete, tell the user to complete authorization in the
harness. Site administrators may need to approve the application first.

### 2. GitLab CLI

```bash
glab auth status
```

- Pass when the output shows an authenticated session for the expected host and
  a token.
- When the session is absent, tell the user to run:

```bash
glab auth login
```

### 3. Token fallback

When the CLI status fails but a token may be configured in the environment,
probe it:

```bash
glab api user
```

- Pass when the command returns the current user without an auth error.
- Direct the user to create a token with the `api` scope.

## Commands

Use `glab` for merge-request work when it is available. Use GitLab MCP when the
workflow is MCP-oriented or `glab` is unavailable.

Do not invent MCP tool names. Inspect the enabled tool list first.

### Create

```bash
glab mr create --source-branch <branch> --target-branch <target> --title <title> --description <body>
```

### Update

```bash
glab mr update <iid> --description <body>
```

### List and view

```bash
glab mr list --source-branch <branch> --state opened
glab mr view <iid>
```

### Diff

```bash
glab mr diff <iid>
```

## Duplicate detection

List open merge requests for the source branch before you create one. Return
the existing URL instead of creating a duplicate.

```bash
glab mr list --source-branch <branch> --state opened
```

## Review I/O

The reviewer judges the diff. When `forge-specialist` is available, the
specialist fetches data and posts the review. Otherwise the reviewer performs
the GitLab steps.

Fetch:

- Merge-request metadata and description.
- Source and target branches, and the commit SHAs.
- The full diff.
- Existing notes and unresolved resolvable discussions.
- The latest pipeline status.

Post:

- Replace an earlier agent review note before posting a new one. Delete only a
  note that the authenticated account wrote, that starts with the
  `# Change Request Review` heading, and that contains the
  `<!-- review-change-request:agent-review -->` marker. List the matches
  first. Stop and ask when more than one matches or the account is unknown.
  Never delete another user's, a bot's, or a system note.
- Resolve only the discussion IDs that the reviewer listed.
- Post inline comments that the reviewer wrote. Do not rewrite them.
- Post the reviewer's complete markdown as one note.

Filter system notes and already-resolved threads out of the fetch payload.

### Notes and discussions

Determine the authenticated account first:

```bash
glab api user | jq --raw-output .username
```

List the merge-request notes and filter to replaceable agent review notes. Use
the username from the command above for `<username>`:

```bash
glab api --paginate projects/<project-id>/merge_requests/<iid>/notes \
  | jq --arg user "<username>" \
    '.[] | select(.author.username == $user)
         | select(.system == false)
         | select(.body | startswith("# Change Request Review"))
         | select(.body | contains("<!-- review-change-request:agent-review -->"))
         | {id, author: .author.username, first_line: (.body | split("\n")[0])}'
```

Delete only a note ID from that list, after you report it:

```bash
glab api projects/<project-id>/merge_requests/<iid>/notes/<note-id> --method DELETE
```

Post the main review note and resolve a discussion:

```bash
glab mr note <iid> --message <body>
glab api projects/<project-id>/merge_requests/<iid>/discussions/<discussion-id> --method PUT --field resolved=true
```

Do not delete a note that the filter did not return. Stop when the filter
returns more than one ID.

### Inline comments

Use the GitLab discussions API with a position payload that names the base SHA,
head SHA, start SHA, file path, and line. Ask the user for a field when the
value is missing.

### Pipeline status

```bash
glab ci status --branch <branch>
```

## Branch and push safety

- Never commit or push on a protected branch.
- Push a source branch only when the user asked to create the merge request or
  explicitly asked to push.
- Never force-push.
- Do not run database migrations or start services during a review.

## MCP notes

- MCP and CLI authentication are independent. Either path is sufficient for an
  API or merge-request operation.
- Prefer MCP when the workflow uses MCP tools. Prefer `glab` for merge-request
  work.
- A git push or fetch may use separate credentials. GitLab authentication
  validates API access, not every remote git operation.
