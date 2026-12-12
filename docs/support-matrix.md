# Support Matrix

This matrix records evidence, not intent. Update a row only after you check it.

- CI-tested means a GitHub Actions job in `.github/workflows/validate-ai-assets.yml` covers the row and a run has passed.
- Locally verified means a person ran the validator on that platform and recorded the date.
- Configured in CI is not verified. Do not mark a row verified until a CI run passes.

Evidence date for the rows below: 2026-12-09, unless a row gives another date.

## Harnesses

Verified to read `AGENTS.md` without additional configuration.

| Harness  | Verified | Date       | Notes                               |
| -------- | -------- | ---------- | ----------------------------------- |
| OpenCode | Yes      | 2026-11-22 | Reads `AGENTS.md` directly on Linux |

No other harness is verified as of 2026-12-09. Add a row only after checking. An unverified row is worse than a missing one.

## Operating systems

Sync is agent-driven, so OS support depends on the agent and on git rather than on this repository.

| OS                      | CI                                                         | Locally verified | Date       | Notes                                                                                                                                                                                                                                                                  |
| ----------------------- | ---------------------------------------------------------- | ---------------- | ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Linux (`ubuntu-latest`) | Configured, pending first green run of the expanded matrix | Yes              | 2026-12-09 | Local run on 2026-12-09 with Python 3.14.4: `python3 .agents/scripts/validate.py --strict` passed with 0 errors and 0 warnings. The previous CI job covered Linux with Python 3.10 only.                                                                               |
| macOS (`macos-latest`)  | Configured, pending first green CI run                     | No               | 2026-12-09 | No local macOS run as of 2026-12-09. Mark macOS verified only after a green CI run.                                                                                                                                                                                    |
| Windows                 | No                                                         | No               | —          | Not in CI. Use Git Bash or WSL, and set `core.autocrlf` to `false` so git keeps LF bytes. The validator compares installed files byte for byte in payload mode, so CRLF conversion can cause a false stale result. Native Windows (PowerShell or cmd) is not verified. |

## Python

The validator uses the standard library only. It requires Python 3.11 or newer.

Python 3.10 was dropped from CI on 2026-12-12. It reached end-of-life on
2026-10-01 (PEP 619) and receives no security fixes, so testing it buys
compatibility with an unsupported interpreter only.

| Python | CI                                     | Locally verified | Date       | Notes                                                                              |
| ------ | -------------------------------------- | ---------------- | ---------- | ---------------------------------------------------------------------------------- |
| 3.11   | Configured, pending first green CI run | No               | 2026-12-09 | Minimum supported version. Configured on Linux and macOS.                          |
| 3.12   | Configured, pending first green CI run | No               | 2026-12-09 | Configured on Linux and macOS.                                                     |
| 3.13   | Configured, pending first green CI run | No               | 2026-12-09 | Configured on Linux and macOS.                                                     |
| 3.14   | Configured, pending first green CI run | Yes, on Linux    | 2026-12-12 | Locally verified on 2026-12-09 with Python 3.14.4; configured in CI on 2026-12-12. |
| 3.15   | Configured, pending first green CI run | No               | 2026-12-12 | Configured on Linux and macOS.                                                     |
