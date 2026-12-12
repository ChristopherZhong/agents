#!/usr/bin/env python3
"""Replace references to a renamed path inside one text file.

Usage: replace-references.py <file> <old> <new> <old-basename> <new-basename>

The full path and its basename are both replaced. The full path wins when
it also equals the basename, such as a move from a top-level file into a
directory. Matches inside a longer name do not count: `review-ear` does
not change `review-ears`.
"""

from __future__ import annotations

import pathlib
import re
import sys


def build_mapping(old: str, new: str, old_basename: str, new_basename: str) -> dict:
    """Return the replacement mapping. The first key seen wins."""
    mapping = {}
    for key, value in ((old, new), (old_basename, new_basename)):
        mapping.setdefault(key, value)
    return mapping


def compile_pattern(mapping: dict) -> re.Pattern:
    """Match the longest key first, bounded by name characters."""
    # Match the full path before its basename. The lookarounds stop a match
    # inside a longer name, so `review-ear` does not change `review-ears`.
    return re.compile(
        r"(?<![\w.-])(?:"
        + "|".join(re.escape(key) for key in sorted(mapping, key=len, reverse=True))
        + r")(?![\w.-])"
    )


def replace_references(
    path: pathlib.Path, old: str, new: str, old_basename: str, new_basename: str
) -> None:
    """Rewrite every reference to the old path in one file, in place."""
    mapping = build_mapping(old, new, old_basename, new_basename)
    pattern = compile_pattern(mapping)
    data = path.read_bytes()
    text = data.decode("utf-8")
    text = pattern.sub(lambda match: mapping[match.group(0)], text)
    path.write_bytes(text.encode("utf-8"))


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 5:
        raise SystemExit(
            "Usage: replace-references.py <file> <old> <new> <old-basename> <new-basename>"
        )
    path = pathlib.Path(args[0])
    old, new, old_basename, new_basename = args[1:5]
    replace_references(path, old, new, old_basename, new_basename)
    return 0


if __name__ == "__main__":
    sys.exit(main())
