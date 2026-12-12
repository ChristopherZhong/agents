# Agent behavior and process rules

These rules describe the expected behavior and process for automated agents
working in this repository. They are repository-wide and not specific to Git
operations.

- **Check-first:** search for and read existing files before creating new
  documentation or rules; propose edits or merges instead of creating duplicates.

- **Ask-before-act:** require explicit user approval for design or behavior
  decisions that change repository behavior or add automation.

- **Verify-after-edit:** after any file edit, open and read the edited files to
  confirm content and absence of duplicate headers or stray fragments.

- **Canonical-first:** prefer updating canonical documents (for example, files
  under `.agents/rules/`) rather than adding near-duplicate files elsewhere.
  Assign each topic one canonical owner and link other files to it instead
  of restating it. The validator reports verbatim duplicated paragraphs
  across the repository as warnings.

- **Rule-first:** before taking action or promising future compliance, read the
  canonical rules in `.agents/rules/` and follow them immediately in the
  current session; do not rely on vague promises such as "I will remember
  next time."

- **Correct-on-failure:** if an earlier step violated repository rules, stop
  and correct that mistake in the same session instead of deferring it to a
  future session.

- **Scripts:** make runnable scripts executable and note this in commit messages.

- **Language:** keep messaging neutral and professional; avoid emotional phrasing.

- **Self-evolution / Maintain canonical assets:** when an agent makes a
  repository change that affects `.agents/` assets (agents, prompts, skills,
  or rules), update the canonical source. When this repository also carries
  the upstream source outside `.agents/`, edit that source and re-sync
  `.agents/` from it instead of hand-editing the installed copy. Otherwise,
  `.agents/` is canonical.

- **Rename safety:** when renaming an agent or other AI asset, update all
  textual references (both path and basename) across the repository. Use the
  `.agents/skills/rename-files/SKILL.md` workflow to perform the rename, stage
  the changes, and present them for human review before committing.

- **Preflight and approval:** automated agents must present a concise
  preflight summary before committing, including the proposed Conventional
  Commit message and list of files to be committed, and MUST wait for
  explicit user approval before performing the `git commit` operation.
  Exception: in the dedicated sync worktree on the sync branch, the sync
  agent presents the preflight and commits without a separate approval.
  The onboarding prompt is the approval. See
  `.agents/skills/sync-agents/SKILL.md`.
