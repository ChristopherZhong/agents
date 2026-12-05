#!/usr/bin/env python3
import pathlib
import re
import sys

if len(sys.argv) != 6:
    raise SystemExit(
        "Usage: replace-references.py <file> <old> <new> <old-basename> <new-basename>"
    )

path = pathlib.Path(sys.argv[1])
old, new, old_basename, new_basename = sys.argv[2:6]

# Order matters: the full path must win when it also equals the basename, such
# as a move from a top-level file into a directory.
mapping = {}
for key, value in ((old, new), (old_basename, new_basename)):
    mapping.setdefault(key, value)

# Match the full path before its basename. The lookarounds stop a match inside a
# longer name, so `review-ear` does not change `review-ears`.
pattern = re.compile(
    r"(?<![\w.-])(?:"
    + "|".join(re.escape(key) for key in sorted(mapping, key=len, reverse=True))
    + r")(?![\w.-])"
)

data = path.read_bytes()
text = data.decode("utf-8")
text = pattern.sub(lambda match: mapping[match.group(0)], text)
path.write_bytes(text.encode("utf-8"))
