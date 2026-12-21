# Pull request

## Issue

Closes #N

<!-- Replace N with the issue number. One line per issue, for example: Closes #12, closes #34 -->

## What changed

<!-- One sentence. -->

## Checklist

- [ ] `python3 .agents/scripts/validate.py --strict` passes.
- [ ] No repository-specific text was added under `agents/`.
- [ ] Prompt references use `.prompt.md`.
- [ ] Naming follows `.agents/rules/naming-conventions.rule.md`.
- [ ] A payload pull request does not update `/.agents/` or `/AGENTS.md`.
- [ ] `CHANGELOG.md` has an entry.
- [ ] If an asset was removed, it was deprecated in an earlier merge.

## Genericity review

Name anything in the diff a consumer would find irrelevant, or write "none".

## Self-sync

- [ ] For a self-sync pull request: branched from updated `main`, ran
      `sync-agents`, and recorded a payload commit already on `main`.
- [ ] For a payload pull request: left `/.agents/` and `/AGENTS.md` unchanged
      for the follow-up self-sync pull request.
