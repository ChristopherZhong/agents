# Plan: close the source issue when a pull request merges (#50)

Issue: <https://github.com/ChristopherZhong/agents/issues/50>

## Problem

A merged pull request does not close its issue. A person must close the issue
by hand. Two cases showed the defect.

Case 1: The pull request implements an issue.

- The branch name contains the issue ID, as `.agents/rules/git-workflow.rule.md`
  requires.
- The pull request body has no closing keyword.
- The merge closes no issue.

Case 2: The self-sync follow-up.

- `self-sync.yml` opens a follow-up issue.
- The self-sync pull request does not reference the follow-up issue.
- The merge closes no issue.
- The manual fallback in the issue template hides the missing reference.

GitHub closes an issue when a merged pull request body or a commit message
contains a closing keyword, such as `Closes #N`.

## Requirements

These are EARS (Easy Approach to Requirements Syntax) requirements. They
restate the requirements in the issue.

A pull request has an associated issue when its branch name contains an issue
ID. `.agents/rules/git-workflow.rule.md` defines the branch name format.

- FR-1: The pull request author SHALL put a closing keyword in the pull
  request body for each issue that the pull request completes.
- FR-2: WHEN the self-sync workflow opens a follow-up issue, the self-sync pull
  request SHALL contain `Closes #<follow-up-issue-number>` in its body.
- FR-3: IF a pull request has an associated issue and its body has no closing
  keyword for that issue, THEN the `Validate AI assets` workflow SHALL fail.

## Design

### 1. Check script

Create `tools/ci/check-issue-reference.py`. The check script reads two inputs:

- `--branch`: the head branch name.
- `--body-file`: the path to the pull request body.

The check script does these steps:

1. Parse the issue ID from the branch name. Use the pattern
   `<type>/<issue-ID>--<description>` from `.agents/rules/git-workflow.rule.md`.
   Example: `fix/50--enforce-issue-closing-keyword` has issue ID `50`.
1. Parse closing keywords from the pull request body. Match GitHub syntax
   without case sensitivity: `close`, `closes`, `closed`, `fix`, `fixes`,
   `fixed`, `resolve`, `resolves`, `resolved`. Each keyword must have a
   following `#N` or a comma list, for example `Closes #12, #34`.
1. Exit 0 when the branch name has no issue ID, or when each associated issue
   has a closing keyword.
1. Exit 1 when a closing keyword is missing. Print a clear message, for
   example: `pull request body is missing "Closes #50"`.

The check script uses only Python. It uses no network access.

Add tests in `tools/ci/test_check_issue_reference.py`. The test runner
`python3 -m unittest discover --start-directory tools` finds them. Test these
cases:

- The body has the keyword for the branch issue: pass.
- The body has no keyword: fail.
- The body has a keyword for a different issue: fail.
- The body has `Fixes #N` or `Resolves #N`: pass.
- The body has the comma list `Closes #12, #34`: both issues are covered.
- The branch name has no issue ID: pass.
- The body has `cLoSeS #N`: pass.

### 2. Validation workflow

Edit `.github/workflows/validate-ai-assets.yml`. Add this step to the
`validate` job:

```yaml
- name: Check issue reference
  if: github.event_name == 'pull_request'
  env:
    PR_BRANCH: ${{ github.event.pull_request.head.ref }}
    PR_BODY: ${{ github.event.pull_request.body }}
  run: |
    printf '%s' "$PR_BODY" > "$RUNNER_TEMP/pr-body.md"
    python3 tools/ci/check-issue-reference.py \
      --branch "$PR_BRANCH" --body-file "$RUNNER_TEMP/pr-body.md"
```

The step passes the branch name and the body as environment data. The
workflow does not insert them into the shell script. The gate keeps the
required check name `Validate AI assets`, so branch protection needs no
change. The step does not run on push events.

### 3. Pull request template

Edit `.github/pull_request_template.md`. Add this section before
`## What changed`:

```markdown
## Issue

Closes #N

<!-- Replace N with the issue number. One line per issue, for example: Closes #12, closes #34 -->
```

### 4. Self-sync path

Edit `tools/ci/self-sync-issue.template.md`:

- Step 1 tells the reader to write down the issue number. Add a shell
  variable for later steps.
- Change the branch command to
  `git switch --create chore/$ISSUE--self-sync-$SHORT origin/main`. The
  issue ID in the branch name lets the check script link the pull request to
  the follow-up issue.
- Keep `Closes #<this-issue-number>` in the pull request body step.
- Reword the manual fallback to a stop-and-report instruction. A missing
  reference must be visible.

Edit the payload skill `agents/skills/sync-agents/SKILL.md` in the pull
request path, near line 647. Require `Closes #<issue-ID>` in the pull request
body when the branch has an issue. Then sync the change into `.agents/`.

### 5. Rule and changelog

- Edit the payload rule `agents/rules/git-workflow.rule.md`. Add: "A pull
  request that completes an issue must contain `Closes #<issue-ID>` in its
  body." Then sync the change into `.agents/`.
- Add an entry to `CHANGELOG.md` under `Unreleased`.

## Work split

- Use the branch `fix/50--enforce-issue-closing-keyword`.
- Pull request 1, in this checkout: the check script, the tests, the workflow
  step, the pull request template, the self-sync issue template, and the
  changelog.
- Pull request 2, a self-sync: the payload edits in `agents/` copied into
  `.agents/`. Do not edit `.agents/` by hand.

## Verification

1. Run `python3 -m unittest discover --start-directory tools`.
1. Run the check script on three sample bodies: one with `Closes #50`, one
   without a keyword, and one with a different issue number.
1. Run `python3 .agents/scripts/validate.py --strict`.
1. Open a draft pull request without the keyword. Confirm that the
   `Validate AI assets` check fails.
1. Add the keyword. Confirm that the check passes.
1. Merge a pull request with `Closes #N`. Confirm that GitHub closes issue
   `#N`.
1. Merge the self-sync pull request with `Closes #<follow-up-issue-number>`.
   Confirm that GitHub closes the follow-up issue.

Steps 6 and 7 are the acceptance criteria of the issue.

## Rejected alternative

Do not let `self-sync.yml` open the self-sync pull request with the closing
keyword. That option needs the `pull-requests: write` permission and breaks
the least-privilege design in `docs/adr/0019-decoupled-self-sync.md`.

## Decisions

- Reword the manual fallback to "stop and report". Do not remove it.
- The check script does not read commit messages. The pull request body is
  the only source.
