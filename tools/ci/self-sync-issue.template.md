# Self-sync follow-up

A payload change landed on `main`. The installed copy in `.agents/` still matches the payload tree recorded in `.agents/config.yaml`, which now lags the payload on disk (ADR 0019). Run the follow-up self-sync from a branch based on updated `main` so the self-sync records a payload commit that is already on `main`.

- Payload commit on `main`: `$HEAD_SHA`
- Payload tree at that commit: `$HEAD_TREE`
- Currently recorded payload tree: `$RECORDED_TREE`
- Currently recorded commit: `$RECORDED_COMMIT`

## Manual steps

1.

   ```shell
   git fetch origin
   ```

1.

   ```shell
   git switch --create chore/self-sync-$SHORT origin/main
   ```

1. Run the `sync-agents` skill from `agents/skills/sync-agents/SKILL.md` in an agent session. Follow Steps 3, 6, and 10 exactly. Stop and present each ambiguous case; do not guess.
1. Confirm `.agents/config.yaml` records `commit: $HEAD_SHA` and `tree: $HEAD_TREE`. In this repository, `$ git rev-parse $HEAD_SHA:agents` prints the recorded tree. Never record a commit that exists only on the feature branch.
1.

   ```shell
   python3 .agents/scripts/validate.py --strict
   ```

1. Stage only the paths the sync created or changed (`.agents/` and `AGENTS.md`). List the staged paths and wait for approval before you commit.
1. Open a pull request against `main` titled `chore: self-sync agents to $SHORT`, with the staged-path list and the validator output in the body.
1. Merge only after CI passes, including the step that proves the recorded commit is an ancestor of `main`.
1. Close this issue.

## Checklist

- [ ] Branch created from updated `main`
- [ ] `sync-agents` Steps 3, 6, and 10 followed; ambiguous cases resolved by a human
- [ ] `.agents/config.yaml` records the payload commit already on `main`
- [ ] `python3 .agents/scripts/validate.py --strict` passes
- [ ] Only sync-created paths are staged
- [ ] Self-sync pull request merged separately from the payload pull request

This issue is opened by `.github/workflows/self-sync.yml`. The workflow does not run the sync and does not merge: sync needs agent judgement for collisions and merge completeness (sync-agents Steps 6 and 8), and SECURITY.md keeps sync write-only with no execution of fetched content.
