# Onboarding Flow

This document explains how a repository joins the agents harness. It is for a
reader who does not know git or agent procedures. The binding procedure is
`.agents/skills/sync-agents/SKILL.md`.

## Plain-language summary

An agent (a program that reads instructions and does a task) copies shared
instruction files from one project into yours. It does the work in a separate
copy. It saves the work on a separate line of changes. Then it asks you to
review the change. When a review request is not possible, it asks before it
joins the change to your main line. A second run is safe: the agent checks first
and does nothing when the files are current.

## Terms

- **Agent**: a program that reads instructions and does a task.
- **Sync agent**: the agent that runs the onboarding and sync procedure.
- **Onboarding**: the first sync and every later sync of a repository.
- **Target**: the repository or directory that the sync agent onboards.
- **Upstream repository**: the repository that holds the shared agent files.
- **Payload**: the shared agent files under `agents/` in the upstream
  repository.
- **Sync**: the procedure that installs the payload and merges local changes.
- **Worktree**: a second working directory for one git repository. A worktree
  has its own checked-out branch.
- **Remote**: a repository that another repository copies changes from or
  sends changes to.
- **Branch**: a named line of work in git.
- **Commit**: one saved change in git.
- **Pull request (PR)**: a request to review and merge one branch into another
  branch.
- **Merge**: the action that puts the commits of one branch into another
  branch.
- **Merge conflict**: a merge where two changes touch the same lines and git
  cannot choose.
- **Fast-forward**: a merge that moves a branch forward without a merge
  commit.
- **Default branch**: the main branch of a repository, for example `main`.
- **Origin**: the default remote repository of a git repository.
- **Provider**: the service that hosts a repository.
- **Bundle**: an optional group of agent files for one platform, stack, or
  provider.
- **In sync**: the target has the current payload and the recorded bundles.
- **Out of sync**: the target is not in sync.
- **Ambiguous case**: a file state where the correct action is not clear.
- **Preflight**: the short summary that the agent prints before it commits.
- **Dry run**: a run that prints the plan and writes nothing.
- **Validator**: the script `.agents/scripts/validate.py` that checks the tree
  layout.
- **Git**: the tool that records changes in a repository.

## Abbreviations

- **ASD-STE100**: Simplified Technical English, a controlled writing standard.
- **EARS**: Easy Approach to Requirements Syntax, a requirement sentence
  pattern.
- **PR**: pull request.
- **OFR**: onboarding flow requirement. A label for one requirement in this
  document.

## The flow

### Check the state

The sync agent starts with a read-only check. It reads the recorded state from
`.agents/config.yaml`. It compares the recorded payload tree with the upstream
payload tree. It also compares each recorded bundle with the upstream bundle.

The target is **in sync** when every value matches. The agent then reports the
recorded commit and tree and stops. It creates nothing.

The target is **out of sync** when a value differs, when a bundle is missing, or
when no `.agents/config.yaml` exists. The agent continues.

### Check for git

The agent runs `git rev-parse --is-inside-work-tree` in the target. The output
decides the next steps.

- `true`: the target is a git repository. The full flow applies.
- Any other output: the target is not a git repository. The agent syncs files
  only. It creates no worktree, branch, commit, or pull request. It reports that
  the git steps require a git repository.

### Select the bundles

A bundle is optional. The agent selects bundles only for a git target.

- The `forge` bundle is always selected for a git target.
- The agent reads the origin URL with `git remote get-url origin`.
- When the origin provider has a provider bundle, the agent selects it too.
- When the origin provider has no provider bundle, the agent continues with
  `forge` and asks whether to create a feature request issue in the upstream
  repository.
- When there is no origin, the agent selects no provider bundle and asks no
  feature request question.

The agent searches for an open feature request issue before it asks. When an
open issue exists, the agent reports the link and creates nothing.

### Prepare the worktree and branch

The agent creates or reuses a worktree for a branch named
`chore/sync-agents`, or `chore/<issue>--sync-agents` when the prompt names an
issue. The worktree keeps your main checkout unchanged. When the branch and
worktree exist, the agent reuses them and updates the branch.

The agent writes files only in a clean worktree. A worktree with uncommitted
changes stops the flow.

### Sync the files

The agent compares three versions of each file:

1. The recorded base version.
1. The upstream version.
1. Your local version.

It merges the changes. It never discards a deliberate local change. It stops
and asks for each ambiguous case. It writes each file through a temporary file.

The agent then installs the selected bundles with the bundle helper. It runs
the helper in dry-run mode first. It adds the plan to the end-of-sync preflight.

### Validate

The agent runs the validator. A validator failure stops the flow before the
commit.

### Commit

The onboarding prompt is approval to commit on the dedicated branch. The agent
does not ask a second time. It stages only the sync paths. It prints the
preflight message, the path list, and the bundle plan. Then it commits.

The prompt is not approval to merge.

### Open the pull request or merge locally

A pull request is possible when the origin provider has a provider bundle. The
agent checks the forge authorization first. It pushes the dedicated branch and
opens or reuses a pull request. It reports the link. It does not merge.

When a pull request is not possible, the agent asks for merge permission. On
approval, it merges the branch into the local default branch in the primary
checkout. It uses a fast-forward when possible. On a conflict, it aborts the
merge and asks. After the merge, it asks whether to remove the worktree and
delete the branch. It does not push the branch in this path. The report states
that the remote default branch is unchanged.

When the forge authorization fails, the agent creates no pull request. It asks
you to authenticate or to approve the local merge. It retries once after you
authenticate.

### Report

The agent fills in `.agents/skills/sync-agents/summary.template.md`. The report
names the pull request link or the local merge result. It also names this
document at `.agents/references/onboarding-flow.reference.md`.

### Run again

A second run repeats the state check. An in-sync target stops the flow. An
out-of-sync target reuses the existing worktree, branch, and pull request. The
flow creates no duplicates.

## Requirements

The following requirements define the flow. Each requirement has one label.

1. **OFR-1.** WHEN the user starts onboarding, the sync agent SHALL determine
   the sync state before it writes a file.
1. **OFR-2.** WHILE the target is in sync, the sync agent SHALL report the
   recorded commit and the recorded payload tree.
1. **OFR-3.** WHILE the target is in sync, the sync agent SHALL not create a
   worktree, a branch, a commit, or a PR.
1. **OFR-4.** WHILE the target is in sync, WHEN a sync worktree exists, the sync
   agent SHALL report the worktree path.
1. **OFR-5.** IF the target is not a git repository, THEN the sync agent SHALL
   continue the file sync without a worktree, a branch, a commit, or a PR.
1. **OFR-6.** IF the target is not a git repository, THEN the sync agent SHALL
   report that the git steps require a git repository.
1. **OFR-7.** WHERE the target is a git repository, the sync agent SHALL create
   or reuse a dedicated worktree and branch before it syncs files.
1. **OFR-8.** WHEN the dedicated branch already has a worktree, the sync agent
   SHALL reuse it.
1. **OFR-9.** WHERE the target is a git repository, the sync agent SHALL
   include the `forge` bundle.
1. **OFR-10.** WHEN the origin provider has a provider bundle, the sync agent
   SHALL include that bundle.
1. **OFR-11.** WHEN the origin provider has no provider bundle, the sync agent
   SHALL continue with the `forge` bundle.
1. **OFR-12.** WHEN the origin provider has no provider bundle, the sync agent
   SHALL ask the user whether to create a feature request issue in the upstream
   repository.
1. **OFR-13.** WHEN the user declines the feature request issue, the sync agent
   SHALL create no issue.
1. **OFR-14.** WHEN the user accepts the feature request issue, the sync agent
   SHALL create the issue with the upstream issue template.
1. **OFR-15.** WHEN the sync agent selects a bundle, the sync agent SHALL run
   the bundle helper in dry-run mode first.
1. **OFR-16.** WHEN the bundle helper dry run completes, the sync agent SHALL
   include the plan in the end-of-sync preflight.
1. **OFR-17.** WHILE the sync agent works in the dedicated worktree, the sync
   agent SHALL commit on the dedicated branch without a separate approval
   request.
1. **OFR-18.** The sync agent SHALL treat the onboarding prompt as approval to
   commit on the dedicated branch.
1. **OFR-19.** The sync agent SHALL treat the onboarding prompt as approval to
   open a PR for the dedicated branch.
1. **OFR-20.** The sync agent SHALL not treat the onboarding prompt as approval
   to merge a PR.
1. **OFR-21.** WHERE a PR is possible, the sync agent SHALL open or reuse a PR
   after the commit.
1. **OFR-22.** WHEN the sync agent opens or reuses a PR, the sync agent SHALL
   report the PR link.
1. **OFR-23.** WHEN a PR is not possible, the sync agent SHALL ask for merge
   permission into the local default branch.
1. **OFR-24.** WHEN the user declines the merge, the sync agent SHALL leave the
   dedicated branch unmerged.
1. **OFR-25.** WHEN the local merge completes, the sync agent SHALL ask whether
   to remove the worktree and delete the branch.
1. **OFR-26.** IF the validator does not pass, THEN the sync agent SHALL not
   commit.
1. **OFR-27.** IF a sync case is ambiguous, THEN the sync agent SHALL stop
   before a file write and ask the user.
1. **OFR-28.** WHILE the sync agent writes files, the sync agent SHALL use only
   a clean worktree.
1. **OFR-29.** WHEN the sync agent prepares a file write, the sync agent SHALL
   write through a temporary file.
1. **OFR-30.** WHEN a re-run finds the target in sync, the sync agent SHALL
   create no duplicate worktree, branch, commit, or PR.
1. **OFR-31.** IF the forge authorization fails, THEN the sync agent SHALL
   create no PR.
1. **OFR-32.** IF the forge authorization fails, THEN the sync agent SHALL ask
   the user to authenticate or to approve the local merge.
1. **OFR-33.** WHEN the user authenticates, the sync agent SHALL retry the PR
   step once.
1. **OFR-34.** The sync agent SHALL write user-facing prose in ASD-STE100.
1. **OFR-35.** WHEN the sync agent reports a behavioral requirement, the sync
   agent SHALL write it in EARS syntax.
1. **OFR-36.** WHEN the sync agent creates an issue, the sync agent SHALL write
   its prose in ASD-STE100.
1. **OFR-37.** WHEN the sync agent creates an issue, the sync agent SHALL state
   each behavioral requirement in EARS syntax.
1. **OFR-38.** IF the target has no origin, THEN the sync agent SHALL not ask
   the feature request question.

## Related documents

- `.agents/skills/sync-agents/SKILL.md` - the binding procedure.
- `.agents/references/asd-ste100.reference.md` - the prose standard.
- `.agents/references/ears.reference.md` - the requirement syntax.
- `.agents/scripts/validate.py` - the layout validator.
