"""Tests for tools/ci/recorded-config.py.

Standard library only. Run from the repository root with:

    python3 -m unittest discover --start-directory tools --verbose
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parent / "recorded-config.py"

spec = importlib.util.spec_from_file_location("recorded_config", SCRIPT_PATH)
assert spec is not None and spec.loader is not None
recorded_config = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recorded_config)

CONFIG = (
    "# recorded state\n"
    "agents:\n"
    "  upstream: https://example.com/agents\n"
    "  commit: '0123456789abcdef0123456789abcdef01234567'\n"
    "  tree: fedcba9876543210fedcba9876543210fedcba98\n"
    "optional:\n"
    "  tree: 1111111111111111111111111111111111111111\n"
)


class SectionValueTests(unittest.TestCase):
    def test_reads_agents_commit_and_tree(self):
        self.assertEqual(
            recorded_config.section_value(CONFIG, "agents", "commit"),
            "0123456789abcdef0123456789abcdef01234567",
        )
        self.assertEqual(
            recorded_config.section_value(CONFIG, "agents", "tree"),
            "fedcba9876543210fedcba9876543210fedcba98",
        )

    def test_reads_value_in_second_section(self):
        self.assertEqual(
            recorded_config.section_value(CONFIG, "optional", "tree"),
            "1111111111111111111111111111111111111111",
        )

    def test_strips_matching_quotes(self):
        text = 'agents:\n  commit: "abc123"\n'
        self.assertEqual(recorded_config.section_value(text, "agents", "commit"), "abc123")
        text = "agents:\n  commit: 'abc123'\n"
        self.assertEqual(recorded_config.section_value(text, "agents", "commit"), "abc123")

    def test_key_in_other_section_is_not_read(self):
        text = "optional:\n  tree: abc\nagents:\n  commit: def\n"
        self.assertIsNone(recorded_config.section_value(text, "agents", "tree"))
        self.assertEqual(recorded_config.section_value(text, "agents", "commit"), "def")

    def test_missing_key_or_section_returns_none(self):
        self.assertIsNone(recorded_config.section_value(CONFIG, "agents", "nope"))
        self.assertIsNone(recorded_config.section_value(CONFIG, "nope", "tree"))
        self.assertIsNone(recorded_config.section_value("", "agents", "tree"))

    def test_comments_and_blank_lines_are_ignored(self):
        text = "# agents:\n\nagents:\n  # commit: wrong\n  commit: right\n"
        self.assertEqual(
            recorded_config.section_value(text, "agents", "commit"), "right"
        )


class ValueCommandTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name)
        self.config = self.root / ".agents" / "config.yaml"
        self.config.parent.mkdir(parents=True)
        self.config.write_text(CONFIG, encoding="utf-8", newline="\n")

    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT_PATH),
                "--root",
                str(self.root),
                *args,
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_value_prints_the_recorded_tree(self):
        result = self.run_cli("value", "agents.tree")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.strip(), "fedcba9876543210fedcba9876543210fedcba98"
        )

    def test_missing_value_fails(self):
        result = self.run_cli("value", "agents.absent")
        self.assertEqual(result.returncode, 1)
        self.assertIn("agents.absent not found", result.stderr)

    def test_malformed_name_fails(self):
        result = self.run_cli("value", "tree")
        self.assertEqual(result.returncode, 2)
        self.assertIn("<section>.<key>", result.stderr)


class CheckCommitFunctionTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name)
        self.config = self.root / ".agents" / "config.yaml"
        self.config.parent.mkdir(parents=True)

    def write_commit(self, commit: str) -> None:
        self.config.write_text(
            f"agents:\n  upstream: https://example.com/agents\n  commit: {commit}\n",
            encoding="utf-8", newline="\n",
        )

    def test_invalid_commit_format_fails(self):
        self.write_commit("abc123")
        result = recorded_config.check_commit(self.root, self.config, "origin/main")
        self.assertEqual(result, 1)

    def test_missing_config_fails(self):
        result = recorded_config.check_commit(self.root, self.config, "origin/main")
        self.assertEqual(result, 1)


@unittest.skipUnless(shutil.which("git"), "git is required for ancestry tests")
class CheckCommitAncestryTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name)
        self.config = self.root / ".agents" / "config.yaml"
        self.config.parent.mkdir(parents=True)
        self.commits = self._make_two_commits()

    def run_git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            self.fail(f"git {' '.join(args)} failed: {result.stderr}")
        return result.stdout

    def _commit_file(self, name: str, content: str, message: str) -> str:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        self.run_git("add", "--all")
        self.run_git(
            "-c", "user.name=Recorded Config Tests",
            "-c", "user.email=recorded-config-tests@example.com",
            "commit", "--quiet", "--message", message,
        )
        return self.run_git("rev-parse", "HEAD").strip()

    def _make_two_commits(self) -> dict[str, str]:
        init = subprocess.run(
            ["git", "init", "--quiet", "--initial-branch=main", str(self.root)],
            capture_output=True,
            text=True,
            check=False,
        )
        if init.returncode != 0:
            self.fail(f"git init failed: {init.stderr}")
        first = self._commit_file("a.txt", "one\n", "First")
        second = self._commit_file("b.txt", "two\n", "Second")
        return {"first": first, "second": second}

    def run_check(self, commit: str, ref: str) -> int:
        self.config.write_text(
            f"agents:\n  upstream: https://example.com/agents\n  commit: {commit}\n",
            encoding="utf-8", newline="\n",
        )
        return recorded_config.check_commit(self.root, self.config, ref)

    def test_ancestor_commit_passes(self):
        self.assertEqual(self.run_check(self.commits["first"], "HEAD"), 0)

    def test_descendant_commit_is_not_an_ancestor(self):
        # The second commit is not an ancestor of the first commit.
        self.assertEqual(self.run_check(self.commits["second"], self.commits["first"]), 1)

    def test_unknown_ref_fails(self):
        self.assertEqual(self.run_check(self.commits["first"], "refs/nope"), 1)


if __name__ == "__main__":
    unittest.main()
