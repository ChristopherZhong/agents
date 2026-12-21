"""Tests for the rename-files reference replacer.

The script ships to consumers in ``agents/skills/rename-files/``. These
tests mirror that payload path. This file lives under ``tests/`` so the
test does not ship inside the payload.

Standard library only. Run from the repository root with:

    python3 -m unittest discover --start-directory tests --verbose
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
SCRIPT_PATH = (
    REPO_ROOT / "agents" / "skills" / "rename-files" / "replace-references.py"
)

spec = importlib.util.spec_from_file_location("replace_references", SCRIPT_PATH)
assert spec is not None and spec.loader is not None
replace_references = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replace_references)


class BuildMappingTests(unittest.TestCase):
    def test_full_path_wins_when_it_equals_the_basename(self):
        mapping = replace_references.build_mapping(
            "name.md", "docs/name.md", "name.md", "other.md"
        )
        self.assertEqual(mapping, {"name.md": "docs/name.md"})

    def test_full_path_and_basename_both_map(self):
        mapping = replace_references.build_mapping(
            "old/dir/file.md", "new/dir/file.md", "file.md", "renamed.md"
        )
        self.assertEqual(
            mapping,
            {"old/dir/file.md": "new/dir/file.md", "file.md": "renamed.md"},
        )


class ReplaceReferencesTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name)

    def write(self, text: str) -> Path:
        path = self.root / "sample.txt"
        path.write_text(text, encoding="utf-8", newline="\n")
        return path

    def test_replaces_full_path_before_basename(self):
        path = self.write("See old/path.txt and path.txt alone.\n")
        replace_references.replace_references(
            path, "old/path.txt", "new/path.txt", "path.txt", "renamed.txt"
        )
        self.assertEqual(
            path.read_text(encoding="utf-8"),
            "See new/path.txt and renamed.txt alone.\n",
        )

    def test_does_not_change_a_longer_name(self):
        path = self.write("review-ear review-ears\n")
        replace_references.replace_references(
            path, "review-ear", "review-issue", "review-ear", "review-issue"
        )
        self.assertEqual(
            path.read_text(encoding="utf-8"), "review-issue review-ears\n"
        )

    def test_preserves_non_utf8_free_text_and_newlines(self):
        path = self.write("café old/path.txt\nsecond line\n")
        replace_references.replace_references(
            path, "old/path.txt", "new/path.txt", "path.txt", "renamed.txt"
        )
        self.assertEqual(
            path.read_text(encoding="utf-8"), "café new/path.txt\nsecond line\n"
        )

    def test_no_match_leaves_file_unchanged(self):
        path = self.write("Nothing to replace.\n")
        replace_references.replace_references(
            path, "old/path.txt", "new/path.txt", "path.txt", "renamed.txt"
        )
        self.assertEqual(path.read_text(encoding="utf-8"), "Nothing to replace.\n")


class CommandLineTests(unittest.TestCase):
    def test_wrong_argument_count_exits_nonzero_with_usage(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "only-one"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Usage: replace-references.py", result.stderr)

    def test_cli_rewrites_the_named_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample.txt"
            path.write_text("old/path.txt\n", encoding="utf-8", newline="\n")
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_PATH),
                    str(path),
                    "old/path.txt",
                    "new/path.txt",
                    "path.txt",
                    "renamed.txt",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(path.read_text(encoding="utf-8"), "new/path.txt\n")


if __name__ == "__main__":
    unittest.main()
