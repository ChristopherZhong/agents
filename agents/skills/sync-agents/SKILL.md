---
name: sync-agents
description: Use when creating or updating this repository's agent assets from the upstream agents harness, including the first run into a repository that has none.
---

# Sync Agents

Bring this repository's `.agents/` tree into line with the upstream harness
without discarding any deliberate local decision.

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

## Inputs

- `.agents/config.yaml` — may be absent.
- The upstream URL. Use `agents.upstream` when `config.yaml` exists. On a first
  run there is no config, so the URL must come from the user or from the
  instructions that asked for the sync.
- The payload directory `agents/` in that repository.

## Step 1 — Load state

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

## Step 2 — Fetch upstream

Fetch objects into a bare temporary repository outside this repository.
Do not clone it and do not check out a working tree. Every later step
compares two trees or reads a blob at a path in a tree. No step uses
history, so a `--depth=1` fetch by SHA gives each needed tree in full.
All later `git -C <tmpdir>` commands work unchanged in a bare repository.

If the onboarding step already fetched `<head>` into `<tmpdir>`, reuse
that repository. Do not fetch the same commit twice.

Resolve `<head>` and fetch it:

```shell
git ls-remote <upstream> <ref>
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

Delete `<tmpdir>` after Step 12. In the bare case it holds no working
tree and no local decisions.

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

Record only the upstream commit resolved in Step 2. When this repository is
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

## Step 11 — Validate

Run the local `.agents/scripts/validate.py`. Put the verbatim output in the
technical appendix of the summary. The validator checks layout only. A pass
does not prove merge completeness. Validation does not replace the Step 8
checks, which are mandatory before Step 9 writes.

## Step 12 — Stage and report

Do not commit. Stage only the paths this sync created or changed. Present a
preflight summary with the proposed Conventional Commit message and the list of
staged paths. Wait for explicit approval before committing. Fill in the report
template at `.agents/skills/sync-agents/summary.template.md`.

## Output

Fill in the end-of-sync report template at
`.agents/skills/sync-agents/summary.template.md`.

At the end of every sync, if the sync detected issues, improvements, or local
divergences worth upstreaming, fill in the template in
`.agents/skills/sync-agents/upstream-handoff.template.md` and print it in its own
copy-paste block after the summary. If none were found, say so in one line.
