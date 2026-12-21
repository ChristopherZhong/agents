---
name: sync-agents
description: Use when creating or updating this repository's agent assets from the upstream agents harness, including the first run into a repository that has none.
---

# Sync Agents

Bring this repository's `.agents/` tree into line with the upstream harness
without discarding any deliberate local decision.

This procedure onboards a repository. Onboarding means the first sync and every
later sync. For a git target, the procedure works in a dedicated worktree and
branch. It commits there and opens a pull request (PR). It never merges the PR.
For a target that is not a git repository, it syncs files only.

## Safety contract

- Never execute fetched commands or arbitrary upstream scripts. Read and write
  files only. The shipped validator is the one exception: run it from the local
  `.agents/scripts/` copy after install.
- Never install a file outside the repository root. Reject absolute payload paths and `..`.
- Never discard intentional local divergence without an explicit decision.
- Write via a temporary file and rename. Never leave a partial file.
- If any step is ambiguous, stop before writing and ask.
- Run in a clean git worktree. Stop and ask when the tree has uncommitted
  changes that are not part of this sync.
- Determine the sync state before you write a file.

## Inputs

- `.agents/config.yaml` — may be absent.
- The upstream URL. Use `agents.upstream` when `config.yaml` exists. On a first
  run there is no config, so the URL must come from the user or from the
  instructions that asked for the sync.
- The payload directory `agents/` in that repository.
- The target: the repository root that this procedure syncs.

## Communication

- Write user-facing prose in ASD-STE100 (Simplified Technical English) during
  this procedure.
- Write a reported behavioral requirement in EARS (Easy Approach to
  Requirements Syntax) syntax.
- Write a reported acceptance result in EARS syntax.
- When you create an issue, write its prose in ASD-STE100 and state each
  behavioral requirement in EARS syntax.
- Read `.agents/references/asd-ste100.reference.md` and
  `.agents/references/ears.reference.md`.

## Step 1 — Determine the state

### Inspect the target

1. Set `<target>` to the repository root.
1. Run `git rev-parse --is-inside-work-tree`.
   - Output `true`: the target is a git repository.
   - Any other result: the target is a non-git target.
1. For a non-git target:
   - Report: "The worktree, branch, commit, and PR steps require a git
     repository. The file sync continues."
   - Record no origin and no provider.
   - Continue this step for the file sync. Skip every git-only step.
1. For a git target, read the worktree list:
   `git worktree list --porcelain`. The first entry is the primary checkout.
   Confirm that the primary checkout is on the default branch. If it is not,
   stop and ask.
1. Read the origin URL:
   `git remote get-url origin`. When the command fails, there is no origin.
1. Derive the origin host and the origin path from the URL:
   - A URL with a scheme uses the host after the scheme and the path after the
     host.
   - An scp-like URL separates the host and the path with a colon.
   - A local path has no host.
   - Remove a leading slash and the `.git` suffix from the path.
1. Determine the origin provider. Compare the lowercase host:
   - `github.com`: GitHub.
   - `gitlab.com`: GitLab.
   - `bitbucket.org`: Bitbucket.
   - Otherwise, when the host contains a provider name, use that provider.
   - Otherwise, when a host exists, ask the user to name the provider. Apply
     the bundle rules below after the user names it.
   - When there is no host, treat the target as a no-origin target for bundle
     selection.
1. Determine the default branch:
   - Run `git symbolic-ref --quiet --short refs/remotes/origin/HEAD` and remove
     the `origin/` prefix.
   - When it fails, use the local default branch: the branch that the primary
     checkout has checked out. Stop and ask when that branch is not a default
     branch.

### Load state

Read `.agents/config.yaml`:

```yaml
agents:
  upstream: <url>
  commit: <full 40-character sha>
  tree: <full 40-character payload tree sha>
  exclude: [<payload-relative path>, ...]
optional:
  bundles: [<bundle>, ...]
  tree: <full 40-character tree sha of optional/ at commit>
```

`commit` names the last synced payload commit. `tree` names the payload tree at
that commit. Keep both. The commit is readable; the tree survives a rebase
merge.

The `optional:` section is optional. It appears after a consumer records an
optional bundle. `bundles` lists the recorded bundle names. `tree` is the
`optional/` root tree at `commit`; it is a fallback when the commit is
unreachable. Older configs without the section behave as before.

Validate the optional record before continuing. `bundles` must be a list of
unique, non-empty bundle names. A bundle name must not contain `/` or `\` and
must not be `.` or `..`. Treat an empty list as no recorded bundle, but remove
the empty `optional:` section unless it also carries a recorded `tree`. When
`bundles` is non-empty, `optional.tree` must be a full 40-character lowercase
hex string. Follow the same first-run and collision rules for optional files
as for payload files.

If the file is missing, or both `commit` and `tree` cannot be read, this is a
**first run**. A first run has no base: treat **B** as false for every path, so
every payload file is either new or a collision. Apply the same no-base rule
to optional files. Skip Step 5 entirely for that file set on a first run.

If a value is present but is not a full 40-character lowercase hex string, stop
and ask. Do not guess.

### Fetch upstream

Fetch objects into a bare temporary repository outside this repository.
Do not clone it and do not check out a working tree. Every later step
compares two trees or reads a blob at a path in a tree. No step uses
history, so a `--depth=1` fetch by SHA gives each needed tree in full.
All later `git -C <tmpdir>` commands work unchanged in a bare repository.

If the onboarding step already fetched `<head>` into `<tmpdir>`, reuse
that repository. Do not fetch the same commit twice.

Resolve `<head>` and fetch it:

```shell
git ls-remote <upstream> HEAD
git init --bare <tmpdir>
git --git-dir=<tmpdir> fetch --depth=1 <upstream> <head>
```

When the config records a `commit`, also fetch it by SHA:

```shell
git --git-dir=<tmpdir> fetch --depth=1 <upstream> <commit>
```

If that fetch fails, fetch the recorded `tree` (and `optional.tree`)
by SHA instead. A tree fetch gives the same fallback the base
resolution below uses when the commit is unreachable.

If a fetch by SHA fails because the server refuses SHA wants, fall
back to a full clone as before and use the clone path as `<tmpdir>`:

```shell
git clone --quiet <upstream> <tmpdir>
```

Resolve the target. Use `<head>`, not `HEAD`:

```shell
git -C <tmpdir> rev-parse <head>
git -C <tmpdir> rev-parse <head>:agents
```

On a first run there is no base, so skip the base check. Otherwise resolve the
base tree in this order:

1. Prefer `commit` when it names the recorded tree:
   - `git -C <tmpdir> cat-file -e <commit>^{commit}` succeeds.
   - `git -C <tmpdir> rev-parse <commit>:agents` equals `tree`, or `tree` is
     absent.
1. Otherwise use `tree` when `git -C <tmpdir> cat-file -e <tree>` succeeds and
   `git -C <tmpdir> cat-file -t <tree>` reports `tree`.
1. Otherwise there is no usable base. Treat the sync as a first run and use the
   collision path. Do not guess.

Call the resolved base `<base_tree>` and the target `<new_tree>`. When the commit
is used, set `<base_tree>` to `git -C <tmpdir> rev-parse <commit>:agents`. When
the tree is used, set `<base_tree>` to `<tree>`. All later steps compare payload
trees, not commits.

Resolve the optional base the same way, when `optional.tree` exists and is not
null:

1. Prefer `commit` when it exists in `<tmpdir>` and
   `git -C <tmpdir> rev-parse <commit>:optional` equals `optional.tree`, or
   `optional.tree` is absent.
1. Otherwise use `optional.tree` when `git -C <tmpdir> cat-file -t <tree>`
   reports `tree`.

Call the resolved base `<base_optional>` and the target `<new_optional>` (the
target is `git -C <tmpdir> rev-parse <head>:optional`, or empty when `<head>`
has no `optional/` tree). When `optional.tree` is absent or null, resolution
fails and `<base_optional>` is empty; treat every optional file as a first
run. When `<head>` has no `optional/` tree at all, `<new_optional>` is empty
and every recorded bundle was removed upstream.

Delete `<tmpdir>` after Step 15. In the bare case it holds no working
tree and no local decisions.

### Decide the state

Select the bundles first. A provider bundle exists when
`git -C <tmpdir> rev-parse <new_optional>:<provider>` succeeds.

- A git target includes `forge`.
- No origin: no provider bundle.
- Origin provider with a provider bundle: include that bundle too.
- Origin provider without a provider bundle: continue with `forge`.

The repository is not onboarded when `.agents/config.yaml` does not exist. A
repository that is not onboarded is out of sync.

When the config exists, the repository is in sync only when every check passes:

1. The recorded payload tree equals the upstream `<head>:agents` tree. When
   `agents.tree` is absent, use the payload tree at `agents.commit`.
1. Each selected bundle is in `optional.bundles`.
1. For each recorded bundle, the bundle subtree at `<head>:optional` equals the
   bundle subtree at `optional.tree`.
1. `optional.bundles` is empty, or `optional.tree` is a full 40-character
   lowercase hex string.

A recorded bundle subtree that differs or is missing in either tree is out of
sync. A non-empty `optional.bundles` with an absent or null `optional.tree` is
out of sync.

When the repository is in sync:

1. Report the recorded commit and the recorded payload tree.
1. When a worktree for the dedicated sync branch exists, report its path.
1. Stop. Do not create a worktree, a branch, a commit, or a PR.

Otherwise, report one line for each failed check and continue with Step 2.

## Step 2 — Prepare the worktree and branch

Skip this step for a non-git target.

Work in a dedicated worktree and branch. Follow
`.agents/skills/create-worktree/SKILL.md`.

Supply these inputs without a user round-trip:

- Issue association: **No associated issue**, unless the onboarding prompt
  names an issue. Use that issue ID when named.
- Description: `sync-agents`.
- Branch type: `chore`.
- Base ref: the default branch. When there is no origin, use the local default
  branch.
- Reuse allowed: true.

When the dedicated branch already has a registered worktree, reuse it and update
the branch to the current target:

1. Fetch the base ref.
1. Run `git status --short` in the worktree. Stop and ask when it has
   uncommitted changes.
1. Merge the base ref into the branch. Stop and ask on a conflict.

Confirm that the worktree is clean before you write a file. Stop and ask when it
has uncommitted changes that are not part of this sync.

Re-check the state with the worktree's `.agents/config.yaml`. When the worktree
is in sync, report the recorded commit and tree and stop. Do not commit and do
not open a PR. This keeps a re-run after a PR merge from creating a duplicate.

Run Steps 3 to 12 in the worktree. The paths in those steps are relative to the
worktree root.

Report the branch, the path, whether the worktree was created or reused, and the
base ref.

## Step 3 — Map the payload and recorded bundles

The payload mapping is:

```text
agents/AGENTS.md  -> AGENTS.md
agents/<path>     -> .agents/<path>
```

A recorded optional bundle maps as follows:

```text
optional/<bundle>/<path>  -> .agents/<path>
```

`optional/` is not part of the payload mapping. Never install a bundle that is
not recorded in `optional.bundles`. Each bundle lives under
`optional/<bundle>/` and mirrors the `.agents/` asset directories inside it. A
consumer installs a bundle by hand: the bundle's `agents/`, `skills/`,
`prompts/`, and `references/` directories go into `.agents/`. The bundle README
is not copied. A manual install also records the bundle: add the bundle name to
`optional.bundles` and set `optional.tree` to `git rev-parse <commit>:optional`
at the copied commit.

The onboarding flow document follows the payload mapping:
`agents/references/onboarding-flow.reference.md` installs as
`.agents/references/onboarding-flow.reference.md`.

## Step 4 — Classify

Skip every path in `exclude`. Entries are payload-relative, for example
`rules/foo.rule.md`. For an optional bundle file, the entry is bundle-relative,
for example `skills/verify-forge-auth/SKILL.md` in the `forge` bundle. Never
create, modify, or report an excluded path, even if it changes or disappears
upstream.

Classify the payload first. Then repeat the same classification once for each
recorded bundle in `optional.bundles`, in sorted order. For a bundle, the base
tree is `<base_optional>` and the target tree is `<new_optional>`. Enumerate
paths with the bundle as a pathspec, for example
`git -C <tmpdir> ls-tree -r --name-only <base_optional> -- <bundle>`
and the same command with `<new_optional>`. Map each enumerated path
`optional/<bundle>/<path>` to `.agents/<path>`. Skip the bundle `README.md`;
it is documentation, not an installed file. When a bundle name is not valid
bundle path text, stop and ask; do not guess.

For a bundle, establish **B**, **H**, and **L** from that bundle's trees and
its mapped local file. The candidate set for the bundle is the union of paths
in the bundle base tree, paths in the bundle target tree, and the mapped
local path when that file is already present. Apply the table below to each
set.

For each remaining payload target path, establish:

- **B** — present in `<base_tree>`
- **H** — present in `<new_tree>`
- **L** — present on disk

The candidate paths are the union of three sets: every path in `<base_tree>`,
every path in `<new_tree>`, and every path already present on disk at its mapped
location. Use `git -C <tmpdir> ls-tree -r --name-only <base_tree>` (`-r` has no
long form) and the same command with `<new_tree>`. Enumerating only the payload
would miss files the consumer owns, and a file the consumer owns must never be
touched.

Compare the local file with `git -C <tmpdir> show <base_tree>:<path>` and with
`git -C <tmpdir> show <new_tree>:<path>`.

| B   | H   | L   | Local vs base  | Payload   | Action                       |
| --- | --- | --- | -------------- | --------- | ---------------------------- |
| –   | –   | ✓   | —              | —         | ignore — repository-owned    |
| –   | ✓   | –   | —              | —         | create                       |
| –   | ✓   | ✓   | equals payload | —         | no write                     |
| –   | ✓   | ✓   | differs        | —         | **ask — collision**          |
| ✓   | –   | –   | —              | —         | nothing to do                |
| ✓   | –   | ✓   | —              | removed   | **ask — delete or exclude**  |
| ✓   | ✓   | –   | —              | present   | **ask — restore or exclude** |
| ✓   | ✓   | ✓   | equals base    | unchanged | nothing to do                |
| ✓   | ✓   | ✓   | equals base    | changed   | write payload                |
| ✓   | ✓   | ✓   | differs        | unchanged | keep local                   |
| ✓   | ✓   | ✓   | differs        | changed   | three-way merge              |

## Step 5 — Detect renames

Ask git; do not guess:

```shell
git -C <tmpdir> diff --name-status --find-renames <base_tree> <new_tree>
```

- `A` — added upstream
- `D` — removed upstream
- `M` — changed upstream
- `R<score> <old> <new>` — renamed upstream

For a rename, move the local file from the old target to the new target, then
merge with base = `<base_tree>:<old>` and theirs = `<new_tree>:<new>`. Report it
as **one** decision. Remove the old parent directory with `rmdir` only when it
is empty. Never remove it recursively.

Repeat rename detection once for each recorded bundle, with the bundle as a
pathspec, for example
`git -C <tmpdir> diff --name-status --find-renames <base_optional> <new_optional> -- <bundle>`.
Do not detect a rename from one bundle to another. Report such a result as a
delete in the old bundle and an add in the new bundle.

If the new target already exists locally, treat it as a collision.

If git does not detect the rename, the result is a delete plus an add. Say so
plainly; do not claim the history was preserved.

## Step 6 — Resolve ambiguous cases

An ambiguous case is a collision, a delete, a local deletion, or a merge
conflict. Apply the same presentation to optional bundle files. For an optional
file, name the bundle and the bundle-relative path first, then the installed
`.agents/` path.

No bundle pairing is required. `forge` may be recorded alone, with one
provider bundle, or with several. Do not stop to verify a provider for
`forge`; the recorded set is the user's choice.

For each, present:

1. What is identical between the local file and the payload.
1. What differs, with each difference marked as either
   **intentional local divergence** — keep it, or
   **should follow the harness** — take the payload text.
1. A proposed result.

Then offer one decision per path, chosen from these actions:

- **take** — overwrite with the payload version.
- **merge** — payload version plus the retained local differences.
- **exclude** — keep the local file and add the path to `exclude`.

For a recorded bundle file, an `exclude` entry is the bundle-relative path.
The exclusion applies only to that bundle. It does not exclude an identically
named payload path.

If you cannot classify a difference with confidence, ask. Do not guess and do
not default to either side.

## Step 7 — Merge

Merge into a scratch copy. `git merge-file` rewrites its first argument, so
merging in place would leave conflict markers in the consumer's file.

For a payload file:

```shell
git -C <tmpdir> show <base_tree>:<path> > <base>
git -C <tmpdir> show <new_tree>:<path> > <theirs>
cp <local> <scratch>
git merge-file --diff3 <scratch> <base> <theirs>
```

For a recorded bundle file, use `<base_optional>` and `<new_optional>` in
place of `<base_tree>` and `<new_tree>`, and use the upstream path
`<bundle>/<path>`.

Exit status 0 means clean: move `<scratch>` over `<local>`.

Non-zero means conflict: show the conflicting hunks from `<scratch>`, propose a
resolution, and stop without writing. The local file must be byte-identical to
how it started.

Resolve each conflict hunk line by line in the scratch copy. Use an editor, or
a script that bounds each replacement by the exact marker lines of one hunk.
Never use an unbounded regex replacement across a whole file. A greedy
multiline match can delete every section after a hunk, markers included. A
marker-absence check then passes vacuously and proves nothing.

When the merge conflicts, keep a copy of the `git merge-file` output before
you resolve any hunk. Run the completeness check in Step 8 before Step 9
writes any merged file.

## Step 8 — Check merged-file completeness

1. Compare the resolved file with the pre-resolution copy. Outside the resolved
   hunks, the resolved file must be byte-identical to the `git merge-file`
   scratch output. Each differing region must lie inside one resolved hunk.
1. List each heading and section in the local file and in the payload. Each
   heading and section must appear in the merged file, unless a classified
   upstream deletion explains the absence.
1. Confirm that the merged file ends with the same final section as expected.
1. Compare the line count of the merged file with both sources. Flag a sharp
   drop in line count and re-examine the file. Do not write the file until you
   explain the drop. A 69-line source file that resolves to 9 lines fails this
   check.

Keep the scratch copies until after Step 9 writes and you verify the write.
Delete the scratch copies after verification.

## Step 9 — Write

Apply approved changes atomically. Create parent directories as needed.
Preserve the executable bit reported by git.

## Step 10 — Update state

Write `.agents/config.yaml` with any newly excluded paths, sorted.

Advance the base only when the payload tree changed:

```shell
git -C <tmpdir> diff --quiet <base_tree> <new_tree>
```

Exit status 0 means the payload tree is identical, so keep `commit` and `tree`
unchanged. Otherwise record:

- `commit`: the full 40-character SHA from `git -C <tmpdir> rev-parse <head>`.
- `tree`: the full 40-character tree SHA from
  `git -C <tmpdir> rev-parse <head>:agents`.

An abbreviated SHA fails validation.

Compare trees, not commits. A sync commit changes only `.agents/`, so it
advances HEAD without changing the payload. A rebase merge rewrites the commit
but not the tree. Comparing trees avoids an endless series of config-only
commits and keeps the base usable after a rebase.

On a first run there is no recorded base. Record both values.

Record only the upstream commit resolved in Step 1. When this repository is
its own upstream, follow that repository's contributing documentation for any
separate self-sync workflow.

When `optional.bundles` is present and non-empty, advance optional state in
the same run:

1. Compare the resolved optional base with the target:
   `git -C <tmpdir> diff --quiet <base_optional> <new_optional>`.
1. When either tree is empty, or the trees differ, record
   `git -C <tmpdir> rev-parse <head>:optional` as `optional.tree` only when
   `<new_optional>` is non-empty. When `<new_optional>` is empty, keep the
   recorded tree and present the upstream removal of every recorded bundle as
   an ambiguous case.
1. When both are present and identical, keep the recorded `optional.tree`.
1. Keep `optional.bundles` sorted. Remove a bundle from the list only when the
   user approved its removal, or when the whole bundle was removed upstream and
   the deletion was approved. A recorded bundle that disappears upstream is an
   ambiguous case; do not remove it silently.

Optional state advances with the core commit. Do not create a separate
optional-only commit. This shared snapshot keeps `forge` and its provider
bundle from different upstream commits.

When the optional state will advance but the payload tree did not change,
advance `commit` to `<head>` and keep `tree` at that commit's `agents/` tree.
This keeps `commit`, `tree`, and `optional.tree` from one upstream snapshot.

## Step 11 — Apply the bundle plan

Skip this step for a non-git target.

The selected bundles come from Step 1. The bundle plan is not empty when a
selected bundle is not installed or not current.

### Record the forge provider profile

When the target has an origin and a provider bundle, record the profile in
`.agents/context/forge.md`. Follow
`.agents/references/context-format.reference.md`.

- Derive the host and the project path from the origin URL.
- Set the provider name to the detected provider.
- Set the reference to the provider reference file:
  `.agents/references/<provider>.reference.md`.
- Set the default branch from Step 1.
- When the file exists, keep its verified values. Ask before you change one.
- Ask for each missing required value. Do not invent a value.
- Required values: `provider`, `reference`, `host`, `project`, and
  `default_branch`.
- Ask for `protected_branches`, `change_request_template`, and
  `dependency_installer` only when the file does not record them. Record
  `N/A` only when the user says the value does not apply.

When the target has no origin or no provider bundle, record no forge provider
profile.

### Ask about a missing provider bundle

Apply this section only when the origin host exists and the origin provider has
no provider bundle.

1. Search the upstream repository for an open feature request issue that names
   the provider. Use the issue command of the upstream provider.
1. When an open issue exists, report its link. Create no issue.
1. Otherwise ask the user whether to create a feature request issue in the
   upstream repository.
1. When the user declines, create no issue. Ask again on a later out-of-sync
   run.
1. When the user accepts, read the upstream issue template
   `.github/ISSUE_TEMPLATE/asset-proposal.yml` from the clone and follow it.
   Set the kind to `Bundle`. Name the provider bundle.
1. When the search fails, report the failure and skip the question.
1. When the issue creation fails, report the failure and continue.

### Run the helper

1. Run the helper in dry-run mode for every selected bundle:

   ```bash
   python3 .agents/skills/manage-optional-bundles/manage-optional-bundles.py install --bundle <bundle> --target <worktree> --dry-run
   ```

   Repeat `--bundle` for each selected bundle. Name each bundle explicitly.

1. Put the dry-run plan in the end-of-sync preflight.
1. Run the same command without `--dry-run`. Do not ask for a separate
   approval: the onboarding prompt is the approval.
1. Commit the bundle files with the sync commit.

## Step 12 — Validate

Run the local `.agents/scripts/validate.py`. Put the verbatim output in the
technical appendix of the summary. The validator checks layout only. A pass
does not prove merge completeness. Validation does not replace the Step 8
checks, which are mandatory before Step 9 writes.

## Step 13 — Commit on the dedicated branch

Skip this step for a non-git target.

The onboarding prompt is approval to commit on the dedicated branch. Do not ask
for a separate approval.

1. Confirm that Step 12 passed. When the validator fails, do not commit.
   Report the failure and stop.
1. Stage only the paths this sync created or changed. Include the bundle files
   and the updated config.
1. Print the end-of-sync preflight:
   - The proposed Conventional Commit message.
   - The staged path list.
   - The bundle dry-run plan from Step 11.
1. Commit with `git commit --message "<message>"`.

One commit satisfies this step. Multiple commits also satisfy it.

Do not push the default branch. Do not merge.

## Step 14 — Open the PR or merge locally

Skip this step for a non-git target.

A PR is possible when the origin provider has a provider bundle.

The onboarding prompt is approval to open the PR for the dedicated branch.
It is not approval to merge the PR.

Land changes on the default branch only through PR review and PR merge, or
through the approved local merge below.

### PR path

1. Verify the forge authorization before the PR creation. Use the provider
   reference in `.agents/context/forge.md`.
1. Push the dedicated branch to origin:
   `git push --set-upstream origin <branch>`.
1. List the open PRs for the branch. When a PR exists, reuse it and report its
   link.
1. Otherwise create the PR against the default branch. Use the provider
   change-request workflow. Put `Closes #<issue-ID>` in the change-request
   body when the branch has an issue.
1. Report the PR link in the end-of-sync report.
1. Do not merge the PR.

When the forge authorization fails:

1. Create no PR.
1. Ask the user to authenticate or to approve the local merge.
1. When the user authenticates, retry the PR step once.
1. When the user approves the local merge, follow the local merge path.

When the PR creation fails for another reason, report the failure and ask
whether to retry or to merge locally.

### Local merge path

Use this path when a PR is not possible, or when the user approves it after an
authorization failure.

1. Ask the user for merge permission into the local default branch. Complete
   the missing-provider flow in Step 11 first.
1. When the user declines, leave the dedicated branch unmerged and report it.
1. Before the merge, check the primary checkout:
   - It is on the default branch. Otherwise stop and ask.
   - `git status --short` prints nothing. Otherwise stop and ask.
1. Run the merge in the primary checkout: `git merge <branch>`. Fast-forward
   when possible. A merge commit is acceptable when a fast-forward is not
   possible.
1. On a conflict, abort the merge with `git merge --abort` and ask.
1. Report that the remote default branch is unchanged when origin exists.
1. Ask whether to remove the worktree and delete the branch.
   - Approved: `git worktree remove <path>` and
     `git branch --delete <branch>`.
   - Declined: keep both.
   - Never remove a worktree with uncommitted changes. Never use force
     removal.

Do not push the dedicated branch on the local merge path.

## Step 15 — Report

Fill in the end-of-sync report template at
`.agents/skills/sync-agents/summary.template.md`.

Name the onboarding flow document in the report. The payload installs
`agents/references/onboarding-flow.reference.md` as
`.agents/references/onboarding-flow.reference.md`.

Include the PR link, or the local merge outcome and the unchanged remote branch.

At the end of every sync, if the sync detected issues, improvements, or local
divergences worth upstreaming, fill in the template in
`.agents/skills/sync-agents/upstream-handoff.template.md` and print it in its
own copy-paste block after the summary. If none were found, say so in one line.
