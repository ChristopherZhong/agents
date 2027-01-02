# GitHub Reference

GitHub provider reference for the optional forge bundle. Install this bundle
with the `forge` bundle. Load this file before you create, update, or review a
pull request.

This file does not name a host, an owner, a repository, or an organization. The
repository supplies those values.

## Project values

Load the repository project profile from `.agents/context/` if it is present.
If a value is missing, ask the user instead of guessing.

| Value                 | Used for                                |
| --------------------- | --------------------------------------- |
| GitHub host           | Authentication and browse links         |
| Owner and repository  | API calls and pull-request links        |
| Default branch        | Branch checks and fallback diff base    |
| Protected branches    | Push and merge guards                   |
| Pull-request template | Pull-request body structure             |
| Dependency installer  | Local dependency refresh after checkout |

Record these values once in `.agents/context/forge.md`. Do not repeat them in
every skill.

## Terminology

| Forge term            | GitHub term               |
| --------------------- | ------------------------- |
| Change request        | Pull request              |
| Change-request number | Pull-request number       |
| Review thread         | Review thread             |
| Check status          | Check run or status check |

## Authorization

Run the forge authorization workflow before any GitHub API call. Stop when every
authorization path fails. Do not retry the same call in a loop.

### 1. GitHub MCP

1. Confirm that the GitHub MCP server is enabled in the agent harness.
1. Call a lightweight read tool. Scope the call to the repository when the tool
   supports an owner and repository filter.
1. Pass when the call succeeds without an auth error.

When OAuth is incomplete, tell the user to complete authorization in the
harness. An organization owner may need to approve the application first.

### 2. GitHub CLI

```bash
gh auth status
```

- Pass when the output shows an authenticated account for the expected host and
  a token with the required scopes.
- When the session is absent, tell the user to run:

```bash
gh auth login
```

### 3. Token fallback

When the CLI status fails but a token may be configured in the environment,
probe it:

```bash
gh api user
```

- Pass when the command returns the current user without an auth error.
- Direct the user to create a token with the `repo` and `read:org` scopes. Add
  `workflow` when the change request edits workflow files.

## Commands

Use `gh` for pull-request work when it is available. Use GitHub MCP when the
workflow is MCP-oriented or `gh` is unavailable.

Never make up MCP tool names; check the enabled tool list before calling one.

### Create

```bash
gh pr create --base <target> --head <branch> --title <title> --body <body>
```

### Update

```bash
gh pr edit <number> --body <body>
```

### List and view

```bash
gh pr list --head <branch> --state open
gh pr view <number>
```

### Diff

```bash
gh pr diff <number>
```

## Duplicate detection

List open pull requests for the source branch before you create one. Return the
existing URL instead of creating a duplicate.

```bash
gh pr list --head <branch> --state open
```

## Pull-request body

Use the template path from the project profile when it names one. Otherwise use
the change-request template in the forge create skill.

- Use `Closes #<number>` only when the pull request fully resolves a GitHub
  issue.
- Keep an external issue key when the repository tracks work in another system.
- List the validation commands that actually ran.
- Say plainly when no automated tests ran.

## Merge

Merge only when the user asked. Do not merge on a protected branch without the
required checks and review.

```bash
gh pr merge <number> --squash --delete-branch
```

## Review I/O

The reviewer judges the diff. When `forge-specialist` is available, the
specialist fetches data and posts the review. Otherwise the reviewer performs
the GitHub steps.

Fetch:

- Pull-request metadata and description.
- Source and target branches, and the commit SHAs.
- The full diff.
- Existing review threads and unresolved review threads.
- The latest check or status-check result.

Post:

- Replace an earlier agent review note before posting a new one. Delete only a
  note that the authenticated account wrote, that starts with the
  `# Change Request Review` heading, and that contains the
  `<!-- review-change-request:agent-review -->` marker. List the matches
  first. Stop and ask when more than one matches or the account is unknown.
  Never delete another user's, a bot's, or a system note.
- Resolve only the review-thread IDs that the reviewer listed.
- Post inline comments that the reviewer wrote. Do not rewrite them.
- Post the reviewer's complete markdown as one comment.

Filter system events and already-resolved threads out of the fetch payload.

### Comments

Determine the authenticated account first:

```bash
gh api user --jq .login
```

List the issue comments and filter to replaceable agent review notes. Use the
login from the command above for `<login>`:

```bash
gh api --paginate repos/<owner>/<repo>/issues/<number>/comments \
  | jq --arg user "<login>" \
    '.[] | select(.user.login == $user)
         | select(.body | startswith("# Change Request Review"))
         | select(.body | contains("<!-- review-change-request:agent-review -->"))
         | {id, user: .user.login, first_line: (.body | split("\n")[0])}'
```

Delete only a comment ID from that list, after you report it:

```bash
gh api repos/<owner>/<repo>/issues/comments/<comment-id> --method DELETE
```

Post the main review note:

```bash
gh pr comment <number> --body <body>
```

Do not delete a comment that the filter did not return. Stop when the filter
returns more than one ID.

### Review threads

Fetch review threads with the GraphQL API:

```bash
gh api graphql --field query='query { repository(owner: "<owner>", name: "<repo>") { pullRequest(number: <number>) { reviewThreads(first: 100) { nodes { id isResolved isOutdated path line comments(first: 50) { nodes { id body author { login } path line } } } } } } }'
```

Resolve a review thread:

```bash
gh api graphql --field query='mutation { resolveReviewThread(input: { threadId: "<thread-id>" }) { thread { id isResolved } } }'
```

### Inline comments

Post an inline comment on a changed line:

```bash
gh api repos/<owner>/<repo>/pulls/<number>/comments --method POST --field body=<body> --field commit_id=<head-sha> --field path=<path> --field line=<line> --field side=RIGHT
```

Use `side=LEFT` only for a removed line. Add `start_line` and `start_side` for a
multi-line comment. Query the pull request when a field is missing.

### Check status

```bash
gh pr checks <number>
```

## Branch and push safety

- Never commit or push on a protected branch.
- Push a source branch only when the user asked to create the pull request or
  explicitly asked to push.
- Never force-push.
- Do not run database migrations or start services during a review.

## MCP notes

- MCP and CLI authentication are independent. Either path is sufficient for an
  API or pull-request operation.
- Prefer MCP when the workflow uses MCP tools. Prefer `gh` for pull-request
  work.
- A git push or fetch may use separate credentials. GitHub authentication
  validates API access, not every remote git operation.
- The GraphQL API needs a token with the `repo` scope for a private repository.
