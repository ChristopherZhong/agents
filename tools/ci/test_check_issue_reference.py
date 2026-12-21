"""Tests for tools/ci/check-issue-reference.py.

Standard library only. Run from the repository root with:

    python3 -m unittest discover --start-directory tools --verbose
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parent / "check-issue-reference.py"

spec = importlib.util.spec_from_file_location(
    "check_issue_reference", SCRIPT_PATH
)
assert spec is not None and spec.loader is not None
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class BranchIssueTests(unittest.TestCase):
    def test_reads_issue_id_before_double_dash(self):
        self.assertEqual(
            checker.branch_issue("fix/50--enforce-issue-closing-keyword"), 50
        )

    def test_branch_without_issue_id_is_none(self):
        self.assertIsNone(checker.branch_issue("chore/self-sync-abcdef123456"))

    def test_issue_id_must_precede_double_dash(self):
        self.assertIsNone(checker.branch_issue("chore/self-sync-50"))


class ClosedIssuesTests(unittest.TestCase):
    def test_recognizes_every_keyword(self):
        body = "Closes #1\nFixes #2\nResolved #3\n"
        self.assertEqual(checker.closed_issues(body), {1, 2, 3})

    def test_is_case_insensitive(self):
        self.assertEqual(checker.closed_issues("cLoSeS #50"), {50})

    def test_reads_comma_list(self):
        self.assertEqual(checker.closed_issues("Closes #12, #34"), {12, 34})

    def test_label_without_issue_reference_is_ignored(self):
        self.assertEqual(checker.closed_issues("fix: typo"), set())

    def test_plain_issue_reference_is_not_a_close(self):
        self.assertEqual(checker.closed_issues("Related to #50"), set())


class CommandLineTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.body = Path(self._temp.name) / "body.md"

    def run_checker(self, branch: str, body: str) -> subprocess.CompletedProcess:
        self.body.write_text(body, encoding="utf-8", newline="\n")
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT_PATH),
                "--branch",
                branch,
                "--body-file",
                str(self.body),
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_passes_when_closing_keyword_matches(self):
        result = self.run_checker("fix/50--x", "Closes #50\n")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_fails_when_closing_keyword_is_missing(self):
        result = self.run_checker("fix/50--x", "No keyword.\n")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Closes #50", result.stderr)

    def test_fails_for_a_different_issue(self):
        result = self.run_checker("fix/50--x", "Closes #49\n")
        self.assertEqual(result.returncode, 1)

    def test_passes_without_issue_id_in_branch(self):
        result = self.run_checker("chore/self-sync-abcdef", "")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_unreadable_body_file_is_a_usage_error(self):
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_PATH),
                "--branch",
                "fix/50--x",
                "--body-file",
                "/nonexistent/body.md",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
