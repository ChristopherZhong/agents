# Review Merge Request Prompt

Perform an initial review of a GitLab merge request.

Workflow reference:

- `.agents/skills/review-merge-request/SKILL.md`

Requirements:

- Read `.agents/references/gitlab-conventions.reference.md` first.
- Delegate every GitLab fetch and post to `gitlab-specialist` when it is
  available. Otherwise the main agent performs the GitLab steps itself.
- Run `.agents/skills/verify-gitlab-auth/SKILL.md` before any GitLab call you
  perform yourself.
- Keep the review read-only with respect to repository state. Do not commit,
  push, merge, or run migrations. Posting the review and its inline comments,
  replacing an earlier agent note, and resolving the listed discussions are the
  only GitLab writes.
- Judge the diff against the project conventions.
- Include the traffic light every time.
- Use `.agents/skills/review-merge-request/review-template.md` for the report.
- When `gitlab-specialist` is available, prepare inline comments but do not post
  them yourself. Otherwise post them with the review.
- Resolve only the discussions that the review confirms are fixed.

Output format:

1. The traffic light and reason
1. The checklist and findings
1. The proposed inline comments and discussion resolutions
