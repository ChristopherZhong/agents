#!/usr/bin/env python3
"""Read recorded values from .agents/config.yaml for CI workflows.

Two subcommands:

  value <section>.<key>   Print one recorded value, such as agents.tree.
  check-commit            Fail unless agents.commit is a full SHA that is
                          an ancestor of the reference ref (default
                          origin/main).

Standard library only. Git is used read-only by check-commit. This script
extracts the inline Python that the workflows previously carried as
heredocs, so the parsing logic has one tested home.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

COMMIT = re.compile(r"^[0-9a-f]{40}$")


def section_value(text: str, section: str, key: str) -> str | None:
    """Return the value at <section>.<key>, or None when it is absent.

    Only the simple shape this repository records is supported: top-level
    section keys at column zero, indented scalar keys below them. Comments
    and blank lines are ignored. Matching quotes are stripped from the
    value.
    """
    in_section = False
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        if indent == 0:
            in_section = stripped == f"{section}:"
            continue
        if in_section:
            found, separator, value = stripped.partition(":")
            if separator and found.strip() == key:
                return value.strip().strip("\"'")
    return None


def recorded_commit(config_path: Path) -> str | None:
    """Return agents.commit from one config file, or None when absent."""
    return section_value(
        config_path.read_text(encoding="utf-8"), "agents", "commit"
    )


def check_commit(root: Path, config_path: Path, ref: str) -> int:
    """Fail unless the recorded commit is an ancestor of the ref."""
    try:
        commit = recorded_commit(config_path)
    except (OSError, UnicodeDecodeError):
        commit = None
    if commit is None or COMMIT.match(commit) is None:
        print(
            f"agents.commit not found or invalid in {config_path}: {commit!r}",
            file=sys.stderr,
        )
        return 1
    print(f"recorded commit: {commit}")
    result = subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, ref],
        cwd=root,
        check=False,
    )
    if result.returncode != 0:
        print(f"recorded commit {commit} is not an ancestor of {ref}", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        default=".agents/config.yaml",
        help="recorded config path (default: .agents/config.yaml)",
    )
    parser.add_argument(
        "--root", default=".", help="repository root for git commands"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    value_parser = subparsers.add_parser(
        "value", help="print one recorded section.key value"
    )
    value_parser.add_argument(
        "name", help="dotted name such as agents.tree or agents.commit"
    )
    check_parser = subparsers.add_parser(
        "check-commit", help="require agents.commit to be an ancestor of a ref"
    )
    check_parser.add_argument(
        "--ref", default="origin/main", help="ref the commit must reach"
    )
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = root / config_path

    if args.command == "value":
        if args.name.count(".") != 1:
            print(f"expected <section>.<key>, got: {args.name!r}", file=sys.stderr)
            return 2
        section, key = args.name.split(".")
        try:
            value = section_value(config_path.read_text(encoding="utf-8"), section, key)
        except (OSError, UnicodeDecodeError):
            value = None
        if value is None:
            print(f"{args.name} not found in {config_path}", file=sys.stderr)
            return 1
        print(value)
        return 0

    return check_commit(root, config_path, args.ref)


if __name__ == "__main__":
    sys.exit(main())
