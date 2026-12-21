# Sync Classification and Rename Detection

This reference holds Steps 4 and 5 of the `sync-agents` skill.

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
