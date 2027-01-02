---
name: sync-agents
description: Use when creating or updating this repository's agent assets from the upstream agents harness, including the first run into a repository that has none.
---

# Sync Agents

Bring this repository's `.agents/` tree into line with the upstream harness
without discarding any deliberate local decision. The same pass installs
or updates the upstream `linting/` templates at the repository root
(Prettier, markdownlint, the Husky hook, and the GitHub Actions lint
workflow), gated by the tooling detection in Step 1.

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
- Never run a package manager (`bun install` included) during sync.
  When `package.json` changes, present the regeneration command in the
  summary for the user to run.
- Filing an upstream issue is an external write. Show the exact title
  and body and wait for explicit approval before sending anything.
  Never open a pull request during a sync.

## Inputs

- `.agents/config.yaml` — may be absent.
- The upstream URL. Use `agents.upstream` when `config.yaml` exists. On a first
  run there is no config, so the URL must come from the user or from the
  instructions that asked for the sync.
- The payload directory `agents/` in that repository.
- The target: the repository root that this procedure syncs.
- The linting directory `linting/` in that repository, when it exists.
- The consumer repository's tooling evidence: CI config files,
  lockfiles, hook files, an existing `package.json`, and the `origin`
  remote URL.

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
linting:
  tree: <full 40-character tree sha of linting/ at commit>
  ci: github | none
  pm: bun | npm | none
```

`commit` names the last synced payload commit. `tree` names the payload tree at
that commit. Keep both. The commit is readable; the tree survives a rebase
merge.

The `optional:` section is optional. It appears after a consumer records an
optional bundle. `bundles` lists the recorded bundle names. `tree` is the
`optional/` root tree at `commit`; it is a fallback when the commit is
unreachable. Older configs without the section behave as before.

Validate the optional record before continuing; follow
`.agents/references/sync-optional-bundles.reference.md`.

The `linting:` section is optional. It appears after a sync resolves
the consumer tooling (next paragraph) against an upstream that ships
`linting/`. `ci` and `pm` record the resolved components. Only
`github` for `ci` and `bun` or `npm` for `pm` are supported values in
this version; `none` records a component the consumer does not get
from sync. Validate the record the same way: an unknown `ci` or `pm`
value is an error, an unknown key is an error, and an empty section
must be removed or completed. When either component is adopted (not `none`),
`linting.tree` must be a full 40-character lowercase hex string.

Detect the consumer tooling before fetching. Resolution is
evidence-first; ask only when the evidence is missing or conflicts:

1. **CI platform.** Exactly one kind of CI file present selects the
   platform: `.github/workflows/` → `github`, `.gitlab-ci.yml` →
   `gitlab`, `bitbucket-pipelines.yml` → `bitbucket`. Several kinds
   present → ask which platform gets the lint workflow. None present
   → read `git remote get-url origin` (read-only): a `github.com`
   host resolves to `github`, a host containing `gitlab` resolves to
   `gitlab`, and `bitbucket.org` resolves to `bitbucket`. A missing
   remote, a local path, a custom self-hosted domain, or any other
   host does not resolve → ask (GitHub, GitLab, Bitbucket, or none).
1. **Package manager.** A `packageManager` field in `package.json`
   wins. Otherwise the lockfile present decides: `bun.lock` or
   `bun.lockb` → `bun`, `pnpm-lock.yaml` → `pnpm`, `yarn.lock` →
   `yarn`, `package-lock.json` → `npm`. No evidence → ask.
1. **Hook system.** `.husky/` → `husky`, `lefthook.yml` or
   `.lefthook.yml` → `lefthook`, `.pre-commit-config.yaml` →
   `pre-commit`, an executable `.git/hooks/pre-commit` → `custom`,
   none of these → `none`.

Keep the three resolutions in your working notes. Supported means
`ci` is `github`, `pm` is `bun` or `npm`, and the hook is `husky`. Every
other resolution is unsupported in this version and takes the Step 6
off-ramp; it never blocks the rest of the sync. Re-run detection on
every sync. When recorded values exist and detection now resolves
differently, present the change as a decision instead of silently
rewriting the record. Note any existing root lint configuration
(`prettier.config.*`, `.prettierrc*`, `.markdownlint*`) as Step 4
collision input; detection does not overwrite it.

If the file is missing, or both `commit` and `tree` cannot be read, this is a
**first run**. A first run has no base: treat **B** as false for every path, so
every payload file is either new or a collision. Apply the same no-base rule
to optional files and to linting files. Skip Step 5 entirely for that file set on a first run.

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

Resolve the optional base as described in
`.agents/references/sync-optional-bundles.reference.md`.

Resolve the linting base the same way, when `linting.tree` exists and
is not null: prefer `commit` when it exists in the clone and
`git -C <tmpdir> rev-parse <commit>:linting` equals `linting.tree`,
otherwise use `linting.tree` when it reports type `tree`. Call the
resolved base `<base_linting>` and the target `<new_linting>` (the
target is `git -C <tmpdir> rev-parse <head>:linting`, or empty when the
clone has no `linting/` tree). When the clone has no `linting/` tree,
`<new_linting>` is empty and linting sync is skipped for this run.
When `linting.tree` is absent, resolution fails and `<base_linting>`
is empty; treat every linting file as a first run.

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
1. When `linting:` is recorded and upstream has a `linting/` tree,
   `linting.tree` equals the `<head>:linting` tree, and the recorded
   `linting.ci` and `linting.pm` match the Step 1 resolutions.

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

A recorded optional bundle maps into `.agents/` as described in
`.agents/references/sync-optional-bundles.reference.md`.

The linting tree maps to the repository root. Read
`.agents/references/sync-linting.reference.md` and follow Step 3 there for
the linting mapping and install sets.

The onboarding flow document follows the payload mapping:
`agents/references/onboarding-flow.reference.md` installs as
`.agents/references/onboarding-flow.reference.md`.

## Step 4 — Classify

Read `.agents/references/sync-classification.reference.md` and follow
Step 4. For the linting file set, follow the classification section of
`.agents/references/sync-linting.reference.md` with the same table.

## Step 5 — Detect renames

Follow Step 5 in `.agents/references/sync-classification.reference.md`.
For the linting tree, follow the rename section of
`.agents/references/sync-linting.reference.md`.

## Step 6 — Resolve ambiguous cases

An ambiguous case is a collision, a delete, a local deletion, or a merge
conflict. Apply the same presentation to optional bundle files. For an optional
file, name the bundle and the bundle-relative path first, then the installed
`.agents/` path. Apply the same presentation to linting files; name
the `linting/<path>` template first, then its installed rootward path.

No bundle pairing is required. `forge` may be recorded alone, with one
provider bundle, or with several. Do not stop to verify a provider for
`forge`; the recorded set is the user's choice.

**Unsupported tooling components.** When Step 1 detection resolved a
component this version does not support (a CI platform other than
GitHub, a package manager other than Bun, a hook system other than
Husky), present that component before the per-file decisions. Name
the detected value and the evidence that resolved it (files present,
`origin` host, or the user's answer). Offer one decision per
component:

- **proceed without it** — record `none` for that component, install
  nothing for it, and state the three checks by name in the summary
  (validator, Markdown lint, format check) with the consumer's own
  tooling spelling, so the consumer can wire them into their CI by
  hand.
- **file an upstream issue** — fill the unsupported-tooling section
  of `.agents/skills/sync-agents/upstream-handoff.template.md`, show
  the exact title and body, and wait for explicit approval. Only
  then, when `gh` is installed and authenticated, file it with
  `gh issue create --repo <owner/repo parsed from agents.upstream>
--title "<title>" --body-file <scratch file>`. When `gh` is
  unavailable or unauthenticated, print the completed block for the
  user to file. Never file silently.
- **hand off a pull request** — do not open a PR during the sync.
  Print the completed handoff block with the adapter checklist from
  the upstream `CONTRIBUTING.md` ("Adding a linting adapter"). The
  adapter lands upstream through the normal payload and self-sync
  pull requests; a later sync then installs it.

An unsupported component never blocks the rest of the sync. Supported
components proceed through classification, merge, and state recording
as usual.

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

Follow Step 7 in `.agents/references/sync-merge.reference.md`.
For a linting file, follow the merge section of
`.agents/references/sync-linting.reference.md` first: `package.json`
merges as JSON and `bun.lock` is generated output.

## Step 8 — Check merged-file completeness

Follow Step 8 in `.agents/references/sync-merge.reference.md`. For a
merged `package.json`, also re-parse the merged JSON as the linting
reference describes.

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

Advance optional state as described in
`.agents/references/sync-optional-bundles.reference.md`.

When the upstream clone ships a `linting/` tree, advance linting state
in the same run, the same way:

1. Compare `<base_linting>` with `<new_linting>`:
   `git -C <tmpdir> diff --quiet <base_linting> <new_linting>`.
1. When the trees differ (or there is no usable base), record
   `git -C <tmpdir> rev-parse <head>:linting` as `linting.tree`. When
   both trees are present and identical, keep the recorded value.
1. Record `linting.ci` and `linting.pm` from the Step 1 resolutions:
   the supported value (`github`, `bun`), or `none` when the component
   is unsupported or the user chose to proceed without it. Change a
   recorded value only through the Step 1 conflict presentation.

Linting exclusion entries (`linting/<path>` in `agents.exclude`) do
not block tree advancement; the tree records what upstream shipped,
not what this consumer installed.

## Step 11 — Apply the bundle plan

Follow `.agents/references/sync-optional-bundles.reference.md` for the
bundle plan, the provider profile, and the helper.

## Step 12 — Validate

Run the local `.agents/scripts/validate.py`. Put the verbatim output in the
technical appendix of the summary. The validator checks layout only. A pass
does not prove merge completeness. Validation does not replace the Step 8
checks, which are mandatory before Step 9 writes.

When this sync wrote or merged `package.json` or `bun.lock`, the
summary must present `bun install` as the next command for the user
to run. Sync never runs it. When the workflow file was installed,
name it in the summary so the user reviews it before the first push
to the default branch.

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
