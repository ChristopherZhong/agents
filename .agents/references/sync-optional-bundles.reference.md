# Sync Optional Bundles

Read this reference when `.agents/config.yaml` records an `optional:` section,
or when the sync selects or updates an optional bundle.

## Validate the optional record

Validate the optional record before continuing. `bundles` must be a list of
unique, non-empty bundle names. A bundle name must not contain `/` or `\` and
must not be `.` or `..`. Treat an empty list as no recorded bundle, but remove
the empty `optional:` section unless it also carries a recorded `tree`. When
`bundles` is non-empty, `optional.tree` must be a full 40-character lowercase
hex string. Follow the same first-run and collision rules for optional files
as for payload files.

## Resolve the optional base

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

## Map a recorded bundle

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

## Advance optional state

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
