# Self-sync follow-up

A payload change landed on `main`. The installed copy in `.agents/` still matches the payload tree recorded in `.agents/config.yaml`, which now lags the payload on disk (ADR 0019). Run the follow-up self-sync from a branch based on updated `main` so the self-sync records a payload commit that is already on `main`.

- Payload commit on `main`: `$HEAD_SHA`
- Payload tree at that commit: `$HEAD_TREE`
- Currently recorded payload tree: `$RECORDED_TREE`
- Currently recorded commit: `$RECORDED_COMMIT`
- Linting tree at that commit: `$HEAD_LINTING_TREE`
- Currently recorded linting tree: `$RECORDED_LINTING_TREE`

## Manual steps

1. Start from this issue. Confirm that this issue is open. Write down its
   number and export it:

   ```shell
   export ISSUE=<issue-number>
   ```

   Do not create the branch or the pull request before you do this step. If
   you reached this self-sync from the merged commit alone, stop and find
   this issue first.

1.

   ```shell
   git fetch origin
   ```

1.

   ```shell
   git switch --create chore/$ISSUE--self-sync-$SHORT origin/main
   ```

1. Run the `sync-agents` skill from `agents/skills/sync-agents/SKILL.md` in an agent session. Follow Steps 3, 6, and 10 exactly. Stop and present each ambiguous case; do not guess.
1. Confirm that `.agents/config.yaml` records a commit that is an ancestor of `main`, and that the payload tree at that commit equals `$HEAD_TREE`:

   ```shell
   python3 tools/ci/recorded-config.py check-commit --ref origin/main
   commit=$(python3 tools/ci/recorded-config.py value agents.commit)
   test "$(git rev-parse "$commit:agents")" = "$HEAD_TREE"
   ```

   Never record a commit that exists only on the feature branch. When the config carries a `linting:` section, also confirm it records `tree: $HEAD_LINTING_TREE` with the resolved `ci` and `pm` values.
1.

   ```shell
   python3 .agents/scripts/validate.py --strict
   ```

1. Stage only the paths the sync created or changed (`.agents/` and `AGENTS.md`). List the staged paths and wait for approval before you commit.
1. Open a pull request against `main` titled `chore: self-sync agents to $SHORT`, with the staged-path list and the validator output in the body. Put `Closes #<this-issue-number>` in the pull request body. The pull request addresses this issue. Do not close this issue by hand.
1. Merge only after CI passes, including the step that proves the recorded commit is an ancestor of `main`.
1. Confirm that the merge closed this issue automatically. If it did not, stop and report. Do not close this issue by hand.

## Checklist

- [ ] Started from this open follow-up issue, before any branch was created
- [ ] Branch created from updated `main`
- [ ] `sync-agents` Steps 3, 6, and 10 followed; ambiguous cases resolved by a human
- [ ] `.agents/config.yaml` records the payload commit already on `main`
- [ ] `python3 .agents/scripts/validate.py --strict` passes
- [ ] Only sync-created paths are staged
- [ ] Self-sync pull request merged separately from the payload pull request
- [ ] Pull request body contains `Closes #<this-issue-number>`, and the merge closed this issue

This issue is opened by `.github/workflows/self-sync.yml`. The workflow does not run the sync and does not merge: sync needs agent judgement for collisions and merge completeness (sync-agents Steps 6 and 8), and SECURITY.md keeps sync write-only with no execution of fetched content.
