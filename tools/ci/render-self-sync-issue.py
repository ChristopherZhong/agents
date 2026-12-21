#!/usr/bin/env python3
"""Render the self-sync follow-up issue body from its template.

Usage: render-self-sync-issue.py <template> <output>

The template holds $TOKEN placeholders named exactly like the environment
variables that fill them: $HEAD_SHA comes from $HEAD_SHA, and the same
rule applies to HEAD_TREE, RECORDED_TREE, RECORDED_COMMIT, SHORT,
HEAD_LINTING_TREE, and RECORDED_LINTING_TREE.
Backticks around a token are only human-readable formatting in the
template and the issue; the regex matches $NAME anywhere, inside or
outside a code span, and surrounding backticks stay in the output. A
missing variable, a leftover required-name token, or a leftover
backticked token fails the run, so a half-rendered issue body never
posts. Other bare $NAME prose is left alone.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

TOKEN = re.compile(r"\$([A-Z][A-Z0-9_]*)")
BACKTICKED_TOKEN = re.compile(r"`\$([A-Z][A-Z0-9_]*)`")
REQUIRED = (
    "HEAD_SHA",
    "HEAD_TREE",
    "RECORDED_TREE",
    "RECORDED_COMMIT",
    "SHORT",
    "HEAD_LINTING_TREE",
    "RECORDED_LINTING_TREE",
)


def render_template(text: str, values: dict[str, str]) -> str:
    """Replace every $TOKEN with values[TOKEN]; fail on leftovers.

    Backticks are formatting, not delimiters: a token matches bare or
    inside a code span, and surrounding backticks survive substitution.
    A leftover is any remaining backticked token (it was meant as a
    token), or a bare token whose name is required or supplied. Other
    bare $NAME prose is left alone.
    """
    rendered = TOKEN.sub(lambda m: values.get(m.group(1), m.group(0)), text)
    leftover = set(BACKTICKED_TOKEN.findall(rendered))
    leftover.update(
        name
        for name in TOKEN.findall(rendered)
        if name in REQUIRED or name in values
    )
    if leftover:
        names = ", ".join(f"${name}" for name in sorted(leftover))
        raise ValueError(f"unreplaced token(s) in template: {names}")
    return rendered


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print(
            "Usage: render-self-sync-issue.py <template> <output>",
            file=sys.stderr,
        )
        return 2
    missing = [name for name in REQUIRED if not os.environ.get(name)]
    if missing:
        print(
            "missing required environment variable(s): " + ", ".join(missing),
            file=sys.stderr,
        )
        return 1
    values = {name: os.environ[name] for name in REQUIRED}
    template_path, output_path = Path(args[0]), Path(args[1])
    try:
        rendered = render_template(
            template_path.read_text(encoding="utf-8"), values
        )
    except (OSError, UnicodeDecodeError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    output_path.write_text(rendered, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
