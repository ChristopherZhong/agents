# Change Request Review Template

```markdown
# Change Request Review: [change request number or title]

<!-- review-change-request:agent-review -->

## Traffic light (merge risk)

**[RED | AMBER | GREEN]** - [One sentence: why this level and what to do.]

---

## Summary

[One or two sentences on what the change request does and the overall assessment.]

## Checklist

| Item                            | Status                      | Notes |
| ------------------------------- | --------------------------- | ----- |
| Summary                         | Pass, fail, N/A, or unclear |       |
| Unit tests                      |                             |       |
| External testing                |                             |       |
| Database                        |                             |       |
| Environment variables           |                             |       |
| Security                        |                             |       |
| Pre-merge conventions and scope |                             |       |
| CI                              |                             |       |

## Core logic and coherence

[Brief bullets: what was checked, and any concern or regression.]

## Tests

[How tests were addressed, and any gap or suggestion.]

## Recommendations

- **Must fix**: [Anything that must be addressed before merge.]
- **Suggest**: [Optional improvements.]
- **Author to confirm**: [Checks the author must confirm.]
- **Resolved threads**: [Thread IDs and a one-line reason, or none.]
```
