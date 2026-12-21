#!/usr/bin/env python3
"""Check that a pull request body closes each issue in its branch name.

Usage: check-issue-reference.py --branch <head-ref> --body-file <path>

The branch name follows <type>/<issue-ID>--<description> from
.agents/rules/git-workflow.rule.md. The body must contain a GitHub closing
keyword, such as "Closes #50", for each issue ID in the branch name.

Exit 0 when the branch name has no issue ID, or when each issue ID has a
closing keyword. Exit 1 when a closing keyword is missing. Exit 2 on a usage
error or an unreadable body file.

Standard library only. This script reads a branch name and a body file. It
uses no network access.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# <type>/<issue-ID>--<description>: the issue ID is the number before "--".
BRANCH_ISSUE = re.compile(r"^[^/]+/(\d+)--")

# GitHub closing keywords, followed by one or more "#N" references.
CLOSING = re.compile(
    r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\b\s*:?\s*"
    r"(#\d+(?:\s*,\s*#\d+)*)",
    re.IGNORECASE,
)
ISSUE_REFERENCE = re.compile(r"#(\d+)")


def branch_issue(branch: str) -> int | None:
    """Return the issue ID in the branch name, or None."""
    match = BRANCH_ISSUE.match(branch)
    return int(match.group(1)) if match else None


def closed_issues(body: str) -> set[int]:
    """Return every issue ID that a closing keyword references."""
    issues: set[int] = set()
    for match in CLOSING.finditer(body):
        issues.update(int(n) for n in ISSUE_REFERENCE.findall(match.group(1)))
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--branch", required=True, help="pull request head branch name"
    )
    parser.add_argument(
        "--body-file", required=True, help="path to the pull request body"
    )
    args = parser.parse_args(argv)

    try:
        body = Path(args.body_file).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        print(f"error: cannot read body file: {error}", file=sys.stderr)
        return 2

    issue = branch_issue(args.branch)
    if issue is None:
        print(f"no issue ID in branch name {args.branch!r}; nothing to check")
        return 0
    if issue in closed_issues(body):
        print(f"closing keyword found for issue #{issue}")
        return 0
    print(f'pull request body is missing "Closes #{issue}"', file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
