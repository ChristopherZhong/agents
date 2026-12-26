"""Tests for tools/generate-asset-catalog.py.

Standard library only. Run from the repository root with:

    python3 -m unittest discover --start-directory tools --verbose
"""

from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parent / "generate-asset-catalog.py"

spec = importlib.util.spec_from_file_location("generate_asset_catalog", SCRIPT_PATH)
assert spec is not None and spec.loader is not None
catalog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalog)


def write_file(root: Path, relative: str, content: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    return path


class ReadFrontmatterTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name)

    def test_reads_flat_name_and_description(self):
        path = write_file(
            self.root,
            "sample.md",
            "---\nname: do-thing\ndescription: Does the thing.\n---\n# Do thing\n",
        )
        self.assertEqual(
            catalog.read_frontmatter(path),
            {"name": "do-thing", "description": "Does the thing."},
        )

    def test_strips_matching_quotes(self):
        path = write_file(
            self.root, "sample.md", '---\nname: "quoted-name"\n---\n# Title\n'
        )
        self.assertEqual(catalog.read_frontmatter(path)["name"], "quoted-name")

    def test_list_lines_are_not_flat_values(self):
        path = write_file(
            self.root,
            "sample.md",
            "---\nname: do-thing\ninputs:\n  - files\n  - diffs\n---\n# Title\n",
        )
        meta = catalog.read_frontmatter(path)
        self.assertEqual(meta["name"], "do-thing")
        self.assertNotIn("- files", meta)
        self.assertNotIn("files", meta)

    def test_no_frontmatter_returns_empty_dict(self):
        path = write_file(self.root, "sample.md", "# Title\n")
        self.assertEqual(catalog.read_frontmatter(path), {})


class ReferenceExtractionTests(unittest.TestCase):
    def test_skill_refs_are_sorted_and_unique(self):
        text = (
            "See `.agents/skills/zeta-last/SKILL.md` and "
            "`.agents/skills/alpha-first/SKILL.md`, then zeta again: "
            "`.agents/skills/zeta-last/SKILL.md`.\n"
        )
        self.assertEqual(catalog.skill_refs(text), ["alpha-first", "zeta-last"])

    def test_prompt_refs_are_sorted_and_unique(self):
        text = (
            "`.agents/prompts/do-thing.prompt.md` and "
            "`.agents/prompts/again.prompt.md` and "
            "`.agents/prompts/do-thing.prompt.md`\n"
        )
        self.assertEqual(catalog.prompt_refs(text), ["again", "do-thing"])

    def test_no_references_returns_empty_list(self):
        self.assertEqual(catalog.skill_refs("nothing here\n"), [])
        self.assertEqual(catalog.prompt_refs("nothing here\n"), [])


class FormattingTests(unittest.TestCase):
    def test_cell_flattens_newlines_and_escapes_pipes(self):
        self.assertEqual(catalog.cell("one\ntwo | three"), "one two \\| three")

    def test_names_empty_is_a_dash(self):
        self.assertEqual(catalog.names([]), "-")

    def test_names_wrap_each_value_in_backticks(self):
        self.assertEqual(catalog.names(["a-one", "b-two"]), "`a-one`, `b-two`")

    def test_prompt_title_uses_first_heading(self):
        with tempfile.TemporaryDirectory() as temp:
            path = write_file(
                Path(temp),
                "do-thing.prompt.md",
                "Intro text.\n# Do the thing\nBody.\n",
            )
            self.assertEqual(catalog.prompt_title(path), "Do the thing")

    def test_prompt_title_falls_back_to_file_name(self):
        with tempfile.TemporaryDirectory() as temp:
            path = write_file(Path(temp), "untitled.prompt.md", "No heading.\n")
            self.assertEqual(catalog.prompt_title(path), "untitled")


class TextCountsTests(unittest.TestCase):
    def test_counts_lines_words_and_characters(self):
        self.assertEqual(
            catalog.text_counts("one two\nthree\n"),
            {"lines": 2, "words": 3, "characters": 11},
        )

    def test_character_count_excludes_whitespace(self):
        self.assertEqual(catalog.text_counts("a b\tc\nd")["characters"], 4)
        self.assertEqual(catalog.text_counts("a b\tc\nd")["words"], 4)

    def test_empty_text_counts_are_zero(self):
        self.assertEqual(
            catalog.text_counts(""), {"lines": 0, "words": 0, "characters": 0}
        )

    def test_file_counts_and_helpers_read_the_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = write_file(Path(temp), "sample.md", "one two\nthree\n")
            self.assertEqual(
                catalog.file_counts(path),
                {"lines": 2, "words": 3, "characters": 11},
            )
            self.assertEqual(catalog.line_count(path), 2)
            self.assertEqual(catalog.word_count(path), 3)
            self.assertEqual(catalog.character_count(path), 11)


class SemanticSkillsTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name)

    def test_reads_only_the_semantic_section(self):
        path = write_file(
            self.root,
            "SKILL.md",
            "# Review\n\n"
            "### Semantic\n\n"
            "- `.agents/skills/alpha-first/SKILL.md`\n"
            "- `.agents/skills/beta-second/SKILL.md`\n\n"
            "### Behavioral\n\n"
            "- `.agents/skills/gamma-third/SKILL.md`\n",
        )
        self.assertEqual(
            catalog.semantic_skills(path), ["alpha-first", "beta-second"]
        )

    def test_missing_headings_return_empty_list(self):
        path = write_file(self.root, "SKILL.md", "# Review\n\nNothing routed.\n")
        self.assertEqual(catalog.semantic_skills(path), [])


class BuildCatalogTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name)
        write_file(
            self.root,
            "agents/skills/do-thing/SKILL.md",
            "---\nname: do-thing\ndescription: Does the thing.\n---\n# Do thing\n",
        )
        write_file(
            self.root,
            "agents/skills/review-ai-assets/SKILL.md",
            "---\nname: review-ai-assets\ndescription: Routes reviews.\n---\n"
            "# Review\n\n### Semantic\n\n"
            "- `.agents/skills/do-thing/SKILL.md`\n\n"
            "### Behavioral\n",
        )
        write_file(
            self.root,
            "agents/prompts/do-thing.prompt.md",
            "# Do thing prompt\n\nUses `.agents/skills/do-thing/SKILL.md`.\n",
        )
        write_file(
            self.root,
            "agents/agents/docs-reviewer.agent.md",
            "---\nname: docs-reviewer\ndescription: Reviews docs.\n---\n"
            "# Docs reviewer\n\n"
            "Uses `.agents/skills/do-thing/SKILL.md` and "
            "`.agents/prompts/do-thing.prompt.md`.\n",
        )
        write_file(self.root, "agents/rules/example.rule.md", "# Example rule\n")
        write_file(
            self.root, "agents/references/topic.reference.md", "# Topic\n"
        )

    def test_catalog_lists_counts_and_links(self):
        text = catalog.build_catalog(self.root)
        self.assertTrue(
            text.startswith("<!-- Generated by tools/generate-asset-catalog.py.")
        )
        self.assertIn(
            "The catalog lists 2 skills, 1 agents, and 1 prompts.", text
        )
        self.assertIn("[`do-thing`](../agents/skills/do-thing/SKILL.md)", text)
        self.assertIn("| `do-thing` |", text)
        self.assertIn(
            "[`docs-reviewer`](../agents/agents/docs-reviewer.agent.md)", text
        )
        self.assertIn(
            "[`do-thing`](../agents/prompts/do-thing.prompt.md)", text
        )
        self.assertIn("## Skills routed by `review-ai-assets`", text)

    def test_catalog_includes_word_and_character_counts(self):
        text = catalog.build_catalog(self.root)
        self.assertIsNotNone(
            re.search(r"total \d+ lines, \d+ words, and \d+ characters", text)
        )
        self.assertIn("Character counts exclude whitespace.", text)
        self.assertIn(
            "| Skill | Trigger | Lines | Words | Characters | Prompts | Agents |",
            text,
        )
        self.assertIn(
            "| Agent | Description | Lines | Words | Characters | Skills | Prompts |",
            text,
        )
        self.assertIn(
            "| Prompt | Title | Lines | Words | Characters | Skills |", text
        )
        # The do-thing SKILL.md fixture has 5 lines, 11 words, and
        # 52 non-whitespace characters.
        self.assertIn("| 5 | 11 | 52 |", text)

    def test_skill_row_links_prompt_and_agent(self):
        text = catalog.build_catalog(self.root)
        skill_rows = [
            line
            for line in text.splitlines()
            if line.startswith("| [`do-thing`](../agents/skills/do-thing/SKILL.md)")
        ]
        self.assertEqual(len(skill_rows), 1)
        self.assertIn("`do-thing`", skill_rows[0])
        self.assertIn("`docs-reviewer`", skill_rows[0])


class CommandLineTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name)
        write_file(
            self.root,
            "agents/skills/do-thing/SKILL.md",
            "---\nname: do-thing\ndescription: Does the thing.\n---\n# Do thing\n",
        )
        write_file(
            self.root,
            "agents/skills/review-ai-assets/SKILL.md",
            "---\nname: review-ai-assets\ndescription: Routes reviews.\n---\n"
            "# Review\n\n### Semantic\n\n### Behavioral\n",
        )
        for name in ("rules", "agents", "prompts", "references"):
            (self.root / "agents" / name).mkdir(parents=True, exist_ok=True)

    def run_cli(self, *extra: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT_PATH),
                "--root",
                str(self.root),
                "--output",
                "docs/asset-catalog.md",
                *extra,
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_write_then_check_passes(self):
        written = self.run_cli()
        self.assertEqual(written.returncode, 0, written.stderr)
        output = self.root / "docs" / "asset-catalog.md"
        self.assertTrue(output.is_file())
        checked = self.run_cli("--check")
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        self.assertIn("ok:", checked.stdout)

    def test_check_fails_when_catalog_is_stale(self):
        output = self.root / "docs" / "asset-catalog.md"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("stale\n", encoding="utf-8", newline="\n")
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("stale:", result.stdout)
        # --check makes no change.
        self.assertEqual(output.read_text(encoding="utf-8"), "stale\n")


if __name__ == "__main__":
    unittest.main()
