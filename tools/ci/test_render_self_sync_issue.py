"""Tests for tools/ci/render-self-sync-issue.py.

Standard library only. Run from the repository root with:

    python3 -m unittest discover --start-directory tools --verbose
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parent / "render-self-sync-issue.py"

spec = importlib.util.spec_from_file_location(
    "render_self_sync_issue", SCRIPT_PATH
)
assert spec is not None and spec.loader is not None
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)

VALUES = {
    "HEAD_SHA": "a" * 40,
    "HEAD_TREE": "b" * 40,
    "RECORDED_TREE": "c" * 40,
    "RECORDED_COMMIT": "d" * 40,
    "SHORT": "aaaaaaaaaaaa",
    "HEAD_LINTING_TREE": "e" * 40,
    "RECORDED_LINTING_TREE": "none recorded",
}


class RenderTemplateTests(unittest.TestCase):
    def test_replaces_every_token(self):
        text = "commit $HEAD_SHA tree $HEAD_TREE short $SHORT\n"
        self.assertEqual(
            renderer.render_template(text, VALUES),
            f"commit {'a' * 40} tree {'b' * 40} short aaaaaaaaaaaa\n",
        )

    def test_repeated_token_replaces_each_time(self):
        text = "$HEAD_SHA then $HEAD_SHA\n"
        rendered = renderer.render_template(text, VALUES)
        self.assertEqual(rendered, f"{'a' * 40} then {'a' * 40}\n")

    def test_unknown_token_fails(self):
        with self.assertRaises(ValueError) as caught:
            renderer.render_template("value `$UNKNOWN`\n", VALUES)
        self.assertIn("$UNKNOWN", str(caught.exception))

    def test_text_without_tokens_passes_through(self):
        self.assertEqual(renderer.render_template("plain\n", VALUES), "plain\n")

    def test_backticks_are_formatting_not_delimiters(self):
        text = "`$HEAD_SHA` $HEAD_TREE `$SHORT`\n"
        self.assertEqual(
            renderer.render_template(text, VALUES),
            f"`{'a' * 40}` {'b' * 40} `aaaaaaaaaaaa`\n",
        )

    def test_bare_unknown_names_are_prose(self):
        text = "costs $5, home is $HOME, run $ git fetch\n"
        self.assertEqual(renderer.render_template(text, VALUES), text)


class CommandLineTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name)
        self.template = self.root / "template.md"
        self.output = self.root / "body.md"

    def clean_env(self) -> dict[str, str]:
        return {k: v for k, v in os.environ.items() if k not in renderer.REQUIRED}

    def test_renders_template_with_environment_values(self):
        self.template.write_text(
            "record `$RECORDED_COMMIT` at `$HEAD_SHA` (`$SHORT`)\n",
            encoding="utf-8", newline="\n",
        )
        result = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), str(self.template), str(self.output)],
            capture_output=True,
            text=True,
            check=False,
            env={**self.clean_env(), **VALUES},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.output.read_text(encoding="utf-8"),
            f"record `{'d' * 40}` at `{'a' * 40}` (`aaaaaaaaaaaa`)\n",
        )

    def test_missing_environment_variable_fails_and_writes_nothing(self):
        self.template.write_text("commit `$HEAD_SHA`\n", encoding="utf-8", newline="\n")
        env = {**self.clean_env(), **VALUES}
        del env["SHORT"]
        result = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), str(self.template), str(self.output)],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("SHORT", result.stderr)
        self.assertFalse(self.output.exists())

    def test_wrong_argument_count_fails(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "only-one"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("Usage:", result.stderr)

    def test_shipped_template_renders_with_all_values(self):
        template = Path(__file__).resolve().parent / "self-sync-issue.template.md"
        result = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), str(template), str(self.output)],
            capture_output=True,
            text=True,
            check=False,
            env={**self.clean_env(), **VALUES},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        body = self.output.read_text(encoding="utf-8")
        self.assertTrue(body.startswith("# Self-sync follow-up\n"))
        self.assertNotIn("$HEAD_SHA", body)
        self.assertIn("chore/$ISSUE--self-sync-aaaaaaaaaaaa", body)
        # Literal shell examples are not tokens and survive untouched.
        self.assertIn("git fetch origin", body)
        # Backticks are formatting: spans around tokens survive rendering.
        self.assertIn(f"`{'a' * 40}`", body)
        self.assertIn(
            "```shell\n"
            "   git switch --create chore/$ISSUE--self-sync-aaaaaaaaaaaa origin/main\n"
            "   ```",
            body,
        )
        # Step 5 checks ancestry and tree equality, not one hard-coded SHA.
        self.assertIn(
            "python3 tools/ci/recorded-config.py check-commit --ref origin/main",
            body,
        )
        self.assertIn('git rev-parse "$commit:agents"', body)
        self.assertNotIn(f"commit: {'a' * 40}", body)
        # The issue is the entry point: the maintainer starts from it, and
        # the self-sync pull request addresses it with a closing keyword.
        self.assertIn("Start from this issue.", body)
        self.assertIn("Closes #<this-issue-number>", body)
        self.assertIn("export ISSUE=<issue-number>", body)
        self.assertIn("Do not close this issue by hand.", body)
        self.assertNotIn("\n1. Close this issue.", body)


if __name__ == "__main__":
    unittest.main()
