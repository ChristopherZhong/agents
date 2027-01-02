"""Tests for the validator as a product.

The validator ships to consumers in ``agents/scripts/validate.py``. Running
it against this repository alone cannot catch a bug that happens to pass
this tree, so these tests exercise it against temporary fixture trees and
temporary git repositories.

Standard library only. Run from the repository root with:

    python3 -m unittest discover --start-directory tests --verbose
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
VALIDATOR_PATH = REPO_ROOT / "agents" / "scripts" / "validate.py"

spec = importlib.util.spec_from_file_location("agents_validate", VALIDATOR_PATH)
assert spec is not None and spec.loader is not None
validate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validate)

FAKE_COMMIT = "a" * 40
FAKE_TREE = "b" * 40

SKILL_BODY = "---\nname: do-thing\ndescription: Do the thing.\n---\n# Do thing\n"
AGENT_BODY = (
    "---\n"
    "name: docs-reviewer\n"
    "description: Reviews documentation.\n"
    "scope: documentation\n"
    "inputs: changed files\n"
    "outputs: review report\n"
    "---\n"
    "# Docs reviewer\n"
)


def write_file(root: Path, relative: str, content: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    return path


def messages(findings) -> list[str]:
    return [message for _, _, message in findings]


def severities(findings) -> list[str]:
    return [severity for _, severity, _ in findings]


class FixtureTestCase(unittest.TestCase):
    """Base class providing a temporary fixture root and builders."""

    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name)

    def write(self, relative: str, content: str) -> Path:
        return write_file(self.root, relative, content)

    def write_payload(self, relative: str, content: str, mirror: bool = True) -> Path:
        """Write ``agents/<relative>`` and, by default, its installed copy."""
        path = self.write(f"agents/{relative}", content)
        if mirror:
            if relative == "AGENTS.md":
                target = "AGENTS.md"
            else:
                target = f".agents/{relative}"
            self.write(target, content)
        return path

    def write_config(self, body: str) -> Path:
        return self.write(".agents/config.yaml", body)

    def write_default_config(
        self, commit: str = FAKE_COMMIT, tree: str = FAKE_TREE
    ) -> Path:
        return self.write_config(
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            f"  commit: {commit}\n"
            f"  tree: {tree}\n"
        )

    def build_happy_payload(self) -> Path:
        """Build the smallest payload tree that passes every check.

        The recorded commit and tree are fake but well formed. They are
        unreachable in this plain temporary directory, so provenance is
        skipped and the self-sync check falls back to comparing the payload
        on disk with the installed copies.
        """
        self.write_payload("AGENTS.md", "# Agents\n")
        self.write_payload("rules/example.rule.md", "# Example rule\n")
        self.write_payload("skills/do-thing/SKILL.md", SKILL_BODY)
        self.write_payload("prompts/do-thing.prompt.md", "# Do thing prompt\n")
        self.write_payload("agents/docs-reviewer.agent.md", AGENT_BODY)
        self.write_payload("references/topic.reference.md", "# Topic reference\n")
        self.write_payload("scripts/validate.py", "# Placeholder validator.\n")
        self.write_default_config()
        return self.root

    def build_happy_installed(self) -> Path:
        """Build the smallest installed tree that passes every check."""
        self.write("AGENTS.md", "# Agents\n")
        for name in ("rules", "skills", "prompts", "agents", "references", "scripts"):
            (self.root / ".agents" / name).mkdir(parents=True, exist_ok=True)
        self.write_config(
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            f"  commit: {FAKE_COMMIT}\n"
        )
        return self.root

    def run_validator(self, *extra_args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [
                sys.executable,
                str(VALIDATOR_PATH),
                "--root",
                str(self.root),
                *extra_args,
            ],
            capture_output=True,
            text=True,
            check=False,
        )


class ScalarParsingTests(unittest.TestCase):
    def test_scalar_empty_null_and_tilde_become_none(self):
        for text in ("", "null", "~", "  null  "):
            with self.subTest(text=text):
                self.assertIsNone(validate._scalar(text))

    def test_scalar_strips_matching_quotes(self):
        self.assertEqual(validate._scalar('"hello world"'), "hello world")
        self.assertEqual(validate._scalar("'hello world'"), "hello world")
        self.assertEqual(validate._scalar('""'), "")

    def test_scalar_preserves_plain_and_unmatched_text(self):
        self.assertEqual(validate._scalar("  plain  "), "plain")
        self.assertEqual(validate._scalar("123"), "123")
        self.assertEqual(validate._scalar('"unclosed'), '"unclosed')


class SimpleYamlParsingTests(unittest.TestCase):
    def test_parse_flat_scalars(self):
        result = validate.parse_simple_yaml("a: 1\nb: two\n")
        self.assertEqual(result, {"a": "1", "b": "two"})

    def test_parse_nested_mapping(self):
        result = validate.parse_simple_yaml(
            "agents:\n"
            "  upstream: https://example.com/a:b\n"
            "  commit: abc123\n"
        )
        self.assertEqual(
            result,
            {"agents": {"upstream": "https://example.com/a:b", "commit": "abc123"}},
        )

    def test_parse_flat_list(self):
        result = validate.parse_simple_yaml(
            "exclude:\n  - one\n  - two\n"
        )
        self.assertEqual(result, {"exclude": ["one", "two"]})

    def test_parse_nested_list_then_sibling_key(self):
        result = validate.parse_simple_yaml(
            "optional:\n"
            "  bundles:\n"
            "    - jira\n"
            "    - gitlab\n"
            "  tree: abc\n"
        )
        self.assertEqual(
            result, {"optional": {"bundles": ["jira", "gitlab"], "tree": "abc"}}
        )

    def test_parse_ignores_comments_blanks_and_colonless_lines(self):
        result = validate.parse_simple_yaml("# comment\n\nnot a mapping\na: 1\n")
        self.assertEqual(result, {"a": "1"})

    def test_parse_ignores_orphan_list_item(self):
        result = validate.parse_simple_yaml("- orphan\na: 1\n")
        self.assertEqual(result, {"a": "1"})

    def test_parse_quoted_null_and_empty_values(self):
        result = validate.parse_simple_yaml(
            "quoted: \"hello world\"\n"
            "empty_null: null\n"
            "tilde: ~\n"
            "nested:\n"
        )
        self.assertEqual(result["quoted"], "hello world")
        self.assertIsNone(result["empty_null"])
        self.assertIsNone(result["tilde"])
        self.assertEqual(result["nested"], {})

    def test_parse_list_items_use_scalar_rules(self):
        result = validate.parse_simple_yaml("exclude:\n  - null\n  - ../outside\n")
        self.assertEqual(result, {"exclude": [None, "../outside"]})


class ReadFrontmatterTests(FixtureTestCase):
    def test_reads_valid_frontmatter(self):
        path = self.write("sample.md", SKILL_BODY)
        self.assertEqual(
            validate.read_frontmatter(path),
            {"name": "do-thing", "description": "Do the thing."},
        )

    def test_reads_frontmatter_list_values(self):
        path = self.write(
            "sample.md",
            "---\nname: docs-reviewer\ninputs:\n  - files\n  - diffs\n---\n# Body\n",
        )
        meta = validate.read_frontmatter(path)
        self.assertEqual(meta["inputs"], ["files", "diffs"])

    def test_no_frontmatter_returns_empty_dict(self):
        path = self.write("sample.md", "# Title\n\nNo frontmatter here.\n")
        self.assertEqual(validate.read_frontmatter(path), {})

    def test_unterminated_frontmatter_returns_empty_dict(self):
        path = self.write("sample.md", "---\nname: never-closed\n")
        self.assertEqual(validate.read_frontmatter(path), {})

    def test_missing_file_returns_empty_dict(self):
        self.assertEqual(validate.read_frontmatter(self.root / "absent.md"), {})


class CheckStructureTests(FixtureTestCase):
    def test_happy_payload_has_no_findings(self):
        self.build_happy_payload()
        self.assertEqual(validate.check_structure(self.root, True), [])

    def test_missing_payload_directory_is_an_error(self):
        findings = validate.check_structure(self.root, True)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0][1], "error")
        self.assertIn("missing payload directory", findings[0][2])

    def test_missing_core_directories_warn_in_payload_mode(self):
        self.write("agents/rules/example.rule.md", "# Example\n")
        findings = validate.check_structure(self.root, True)
        warned = {path for path, _, _ in findings}
        for name in ("skills", "prompts", "agents", "references", "scripts"):
            self.assertIn(Path("agents") / name, warned)
        self.assertTrue(all(s == "warning" for s in severities(findings)))

    def test_happy_installed_tree_has_no_findings(self):
        self.build_happy_installed()
        self.assertEqual(validate.check_structure(self.root, False), [])

    def test_installed_mode_missing_files_are_errors(self):
        findings = validate.check_structure(self.root, False)
        errors = [m for m, s in zip(messages(findings), severities(findings)) if s == "error"]
        self.assertEqual(len(errors), 3)

    def test_optional_missing_index_is_an_error(self):
        self.build_happy_payload()
        self.write("optional/demo/README.md", "# Demo\n")
        (self.root / "optional" / "demo" / "skills").mkdir(parents=True)
        findings = validate.check_structure(self.root, True)
        self.assertIn((Path("optional/README.md"), "error", "missing"), findings)

    def test_optional_unexpected_root_file_warns(self):
        self.build_happy_payload()
        self.write("optional/README.md", "# Optional bundles\n")
        self.write("optional/notes.txt", "notes\n")
        findings = validate.check_structure(self.root, True)
        self.assertIn("unexpected file at optional root", messages(findings))

    def test_optional_manifest_file_is_allowed_at_root(self):
        self.build_happy_payload()
        self.write("optional/README.md", "# Optional bundles\n")
        self.write("optional/bundles.json", '{"dependencies": {}}\n')
        findings = validate.check_structure(self.root, True)
        self.assertNotIn("unexpected file at optional root", messages(findings))

    def test_bundle_missing_readme_warns(self):
        self.build_happy_payload()
        self.write("optional/README.md", "# Optional bundles\n")
        self.write("optional/demo/skills/do-thing/SKILL.md", SKILL_BODY)
        findings = validate.check_structure(self.root, True)
        self.assertIn("missing bundle README.md", messages(findings))

    def test_bundle_without_asset_directory_warns(self):
        self.build_happy_payload()
        self.write("optional/README.md", "# Optional bundles\n")
        self.write("optional/demo/README.md", "# Demo\n")
        findings = validate.check_structure(self.root, True)
        self.assertIn("bundle has no asset directory", messages(findings))

    def test_bundle_unexpected_directory_warns(self):
        self.build_happy_payload()
        self.write("optional/README.md", "# Optional bundles\n")
        self.write("optional/demo/README.md", "# Demo\n")
        self.write("optional/demo/skills/do-thing/SKILL.md", SKILL_BODY)
        (self.root / "optional" / "demo" / "extras").mkdir(parents=True)
        findings = validate.check_structure(self.root, True)
        self.assertIn("unexpected bundle directory", messages(findings))

    def test_optional_manifest_dependency_source_must_exist(self):
        self.build_happy_payload()
        self.write("optional/README.md", "# Optional bundles\n")
        self.write("optional/bundles.json", '{"dependencies": {"ghost": ["demo"]}}')
        self.write("optional/demo/README.md", "# Demo\n")
        self.write("optional/demo/skills/do-thing/SKILL.md", SKILL_BODY)
        findings = validate.check_structure(self.root, True)
        self.assertIn(
            "dependency source has no directory: ghost",
            messages(findings),
        )

    def test_optional_manifest_dependency_target_must_exist(self):
        self.build_happy_payload()
        self.write("optional/README.md", "# Optional bundles\n")
        self.write("optional/bundles.json", '{"dependencies": {"demo": ["missing"]}}')
        self.write("optional/demo/README.md", "# Demo\n")
        self.write("optional/demo/skills/do-thing/SKILL.md", SKILL_BODY)
        findings = validate.check_structure(self.root, True)
        self.assertIn(
            "dependency target has no directory: missing",
            messages(findings),
        )

    def test_optional_manifest_invalid_json_is_an_error(self):
        self.build_happy_payload()
        self.write("optional/README.md", "# Optional bundles\n")
        self.write("optional/bundles.json", "not json")
        findings = validate.check_structure(self.root, True)
        self.assertIn("invalid JSON", " ".join(messages(findings)))


class CheckNamingTests(FixtureTestCase):
    def test_happy_payload_has_no_findings(self):
        self.build_happy_payload()
        self.assertEqual(validate.check_naming(self.root, True), [])

    def test_skill_directory_must_be_kebab(self):
        self.write_payload(
            "skills/singleword/SKILL.md",
            "---\nname: singleword\ndescription: A skill.\n---\n# Skill\n",
        )
        findings = validate.check_naming(self.root, True)
        self.assertTrue(
            any("is not <verb>-<noun>" in m for m in messages(findings)),
            messages(findings),
        )

    def test_skill_declared_name_must_match_directory(self):
        self.write_payload(
            "skills/do-thing/SKILL.md",
            "---\nname: other-thing\ndescription: A skill.\n---\n# Skill\n",
        )
        findings = validate.check_naming(self.root, True)
        self.assertTrue(
            any("does not match directory" in m for m in messages(findings)),
            messages(findings),
        )

    def test_agent_file_must_end_with_agent_suffix(self):
        self.write_payload("agents/reviewer.md", "# Reviewer\n")
        findings = validate.check_naming(self.root, True)
        self.assertIn("agent file must end with .agent.md", messages(findings))

    def test_agent_stem_must_be_kebab(self):
        self.write_payload(
            "agents/reviewer.agent.md",
            "---\nname: reviewer\ndescription: Reviews.\n---\n# Reviewer\n",
        )
        findings = validate.check_naming(self.root, True)
        self.assertTrue(
            any("is not <workflow>-<actor>" in m for m in messages(findings)),
            messages(findings),
        )

    def test_agent_declared_name_must_match_filename(self):
        self.write_payload(
            "agents/docs-reviewer.agent.md",
            "---\nname: other-reviewer\ndescription: Reviews.\n---\n# Reviewer\n",
        )
        findings = validate.check_naming(self.root, True)
        self.assertTrue(
            any("does not match filename" in m for m in messages(findings)),
            messages(findings),
        )

    def test_prompt_rule_and_reference_suffixes(self):
        cases = [
            ("prompts/wrong.md", "prompt file must end with .prompt.md"),
            ("rules/wrong.md", "rule file must end with .rule.md"),
            ("references/wrong.md", "reference file must end with .reference.md"),
        ]
        for relative, expected in cases:
            with self.subTest(relative=relative):
                self.write_payload(relative, "# Wrong suffix\n")
                found = messages(validate.check_naming(self.root, True))
                self.assertIn(expected, found)

    def test_duplicate_skill_name_across_core_and_bundle(self):
        self.write_payload("skills/do-thing/SKILL.md", SKILL_BODY)
        self.write(
            "optional/demo/skills/do-thing/SKILL.md",
            "---\nname: do-thing\ndescription: Bundle copy.\n---\n# Skill\n",
        )
        findings = validate.check_naming(self.root, True)
        self.assertTrue(
            any("duplicate skill name 'do-thing'" in m for m in messages(findings)),
            messages(findings),
        )

    def test_duplicate_agent_name_across_core_and_bundle(self):
        self.write_payload("agents/docs-reviewer.agent.md", AGENT_BODY)
        self.write("optional/demo/agents/docs-reviewer.agent.md", AGENT_BODY)
        findings = validate.check_naming(self.root, True)
        self.assertTrue(
            any("duplicate agent name 'docs-reviewer'" in m for m in messages(findings)),
            messages(findings),
        )


class CheckFrontmatterTests(FixtureTestCase):
    def test_happy_payload_has_no_findings(self):
        self.build_happy_payload()
        self.assertEqual(validate.check_frontmatter(self.root, True), [])

    def test_skill_without_frontmatter_misses_name_and_description(self):
        self.write_payload("skills/do-thing/SKILL.md", "# No frontmatter\n")
        found = messages(validate.check_frontmatter(self.root, True))
        self.assertIn("missing frontmatter 'name'", found)
        self.assertIn("missing frontmatter 'description'", found)

    def test_skill_must_not_declare_mode(self):
        self.write_payload(
            "skills/do-thing/SKILL.md",
            "---\nname: do-thing\ndescription: A skill.\nmode: payload\n---\n# Skill\n",
        )
        found = messages(validate.check_frontmatter(self.root, True))
        self.assertIn("frontmatter must not declare 'mode'", found)

    def test_agent_without_frontmatter_errors(self):
        self.write_payload("agents/docs-reviewer.agent.md", "# No frontmatter\n")
        findings = validate.check_frontmatter(self.root, True)
        by_message = {}
        for _, severity, message in findings:
            by_message.setdefault(message, severity)
        self.assertEqual(by_message.get("missing frontmatter 'name'"), "error")
        self.assertEqual(by_message.get("missing frontmatter 'description'"), "error")
        for key in ("scope", "inputs", "outputs"):
            self.assertEqual(by_message.get(f"missing frontmatter '{key}'"), "error")

    def test_agent_must_not_declare_mode(self):
        body = AGENT_BODY.replace("outputs: review report\n", "outputs: report\nmode: x\n")
        self.write_payload("agents/docs-reviewer.agent.md", body)
        found = messages(validate.check_frontmatter(self.root, True))
        self.assertIn("frontmatter must not declare 'mode'", found)


class CheckMarkdownListsTests(FixtureTestCase):
    def test_all_ones_ordered_list_passes(self):
        self.write_payload("rules/example.rule.md", "# Rule\n\n1. First\n1. Second\n")
        self.assertEqual(validate.check_markdown_lists(self.root, True), [])

    def test_explicit_number_two_is_an_error_with_line_number(self):
        self.write_payload("rules/example.rule.md", "# Rule\n\n1. First\n2. Second\n")
        findings = validate.check_markdown_lists(self.root, True)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0][1], "error")
        self.assertIn("on line 4", findings[0][2])

    def test_two_digit_number_is_an_error(self):
        self.write_payload("rules/example.rule.md", "# Rule\n\n10. Tenth\n")
        found = messages(validate.check_markdown_lists(self.root, True))
        self.assertTrue(any("on line 3" in m for m in found), found)

    def test_number_inside_fenced_code_block_is_ignored(self):
        self.write_payload(
            "rules/example.rule.md",
            "# Rule\n\n```text\n2. Not a list\n```\n",
        )
        self.assertEqual(validate.check_markdown_lists(self.root, True), [])

    def test_number_inside_tilde_fence_is_ignored(self):
        self.write_payload(
            "rules/example.rule.md",
            "# Rule\n\n~~~text\n2. Not a list\n~~~\n",
        )
        self.assertEqual(validate.check_markdown_lists(self.root, True), [])

    def test_number_after_fenced_code_block_is_an_error(self):
        self.write_payload(
            "rules/example.rule.md",
            "# Rule\n\n```bash\n$ run\n```\n\n2. Second\n",
        )
        found = messages(validate.check_markdown_lists(self.root, True))
        self.assertTrue(any("on line 7" in m for m in found), found)

    def test_number_without_space_is_not_a_list_item(self):
        self.write_payload("rules/example.rule.md", "# Rule\n\n2.item\n")
        self.assertEqual(validate.check_markdown_lists(self.root, True), [])

    def test_non_markdown_files_are_ignored(self):
        self.write_payload("scripts/notes.txt", "2. Second\n")
        self.assertEqual(validate.check_markdown_lists(self.root, True), [])


class CheckReferencesTests(FixtureTestCase):
    def test_existing_payload_reference_resolves(self):
        self.build_happy_payload()
        self.write_payload(
            "rules/example.rule.md",
            "# Rule\n\nSee `.agents/references/topic.reference.md`.\n",
        )
        self.assertEqual(validate.check_references(self.root, True), [])

    def test_missing_reference_errors(self):
        self.build_happy_payload()
        self.write_payload(
            "rules/example.rule.md", "# Rule\n\nSee `.agents/references/absent.reference.md`.\n"
        )
        findings = validate.check_references(self.root, True)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0][1], "error")
        self.assertIn("reference not found: .agents/references/absent.reference.md", findings[0][2])

    def test_exempt_references_are_skipped(self):
        self.build_happy_payload()
        self.write_payload(
            "rules/example.rule.md",
            "# Rule\n\n"
            "Config `.agents/config.yaml`, "
            "context `.agents/context/note.md`, "
            "docs `.agents/docs/plan.md`, "
            "sessions `.agents/sessions/note.md`.\n",
        )
        self.assertEqual(validate.check_references(self.root, True), [])

    def test_trailing_sentence_punctuation_is_stripped(self):
        self.build_happy_payload()
        self.write_payload(
            "rules/example.rule.md",
            "# Rule\n\nSee .agents/references/topic.reference.md.\n",
        )
        self.assertEqual(validate.check_references(self.root, True), [])

    def test_agents_reference_maps_to_payload_agents_file(self):
        self.build_happy_payload()
        self.write_payload(
            "rules/example.rule.md", "# Rule\n\nSee `.agents/AGENTS.md`.\n"
        )
        self.assertEqual(validate.check_references(self.root, True), [])
        (self.root / "agents" / "AGENTS.md").unlink()
        findings = validate.check_references(self.root, True)
        self.assertTrue(
            any("reference not found: .agents/AGENTS.md" in m for m in messages(findings)),
            messages(findings),
        )

    def test_installed_mode_reference_resolves_under_dot_agents(self):
        self.build_happy_installed()
        self.write(".agents/rules/example.rule.md", "# Rule\n")
        self.write(
            ".agents/skills/do-thing/SKILL.md",
            "---\nname: do-thing\ndescription: A skill. See `.agents/rules/example.rule.md`.\n---\n# Skill\n",
        )
        self.assertEqual(validate.check_references(self.root, False), [])

    def test_optional_bundle_reference_resolves_inside_bundle(self):
        self.build_happy_payload()
        self.write("optional/demo/references/bundle-topic.reference.md", "# Bundle topic\n")
        self.write(
            "optional/demo/skills/do-thing/SKILL.md",
            "---\nname: do-thing\ndescription: A skill.\n---\n"
            "See `.agents/references/bundle-topic.reference.md`.\n",
        )
        self.assertEqual(validate.check_references(self.root, True), [])


class CheckSecretsTests(FixtureTestCase):
    def test_clean_text_has_no_findings(self):
        self.write_payload("rules/example.rule.md", "# Rule\n\nNothing secret here.\n")
        self.assertEqual(validate.check_secrets(self.root, True), [])

    def test_each_secret_pattern_is_reported(self):
        # Tokens are assembled at runtime so this file holds no literal secret.
        cases = [
            ("private key", "-----BEGIN " + "RSA PRIVATE KEY-----"),
            ("AWS access key", "AKIA" + "A" * 16),
            ("GitHub token", "ghp_" + "a" * 36),
            ("GitHub fine-grained token", "github_pat_" + "a" * 22),
            ("API key", "sk-" + "a" * 20),
        ]
        for label, token in cases:
            with self.subTest(label=label):
                self.write_payload("rules/example.rule.md", f"# Rule\n\n{token}\n")
                found = messages(validate.check_secrets(self.root, True))
                self.assertIn(f"possible secret: {label}", found)

    def test_non_text_suffix_is_ignored(self):
        self.write_payload("references/blob.dat", "AKIA" + "A" * 16 + "\n")
        self.assertEqual(validate.check_secrets(self.root, True), [])


class CheckConfigShapeTests(FixtureTestCase):
    """Config shape checks, exercised in installed mode (no git provenance)."""

    def check(self):
        return validate.check_config(self.root, False)

    def test_absent_config_has_no_findings(self):
        self.assertEqual(self.check(), [])

    def test_valid_minimal_config_has_no_findings(self):
        self.write_config(
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            f"  commit: {FAKE_COMMIT}\n"
        )
        self.assertEqual(self.check(), [])

    def test_missing_agents_section_is_an_error(self):
        self.write_config("other: value\n")
        found = messages(self.check())
        self.assertIn("missing 'agents' section", found)

    def test_missing_upstream_is_an_error(self):
        self.write_config(f"agents:\n  commit: {FAKE_COMMIT}\n")
        self.assertIn("missing agents.upstream", messages(self.check()))

    def test_missing_commit_and_tree_is_an_error(self):
        self.write_config("agents:\n  upstream: https://example.com/agents\n")
        self.assertIn("missing agents.commit or agents.tree", messages(self.check()))

    def test_invalid_commit_format_is_an_error(self):
        self.write_config(
            "agents:\n  upstream: https://example.com/agents\n  commit: abc123\n"
        )
        self.assertIn(
            "agents.commit must be 40 lowercase hex characters", messages(self.check())
        )

    def test_invalid_tree_format_is_an_error(self):
        self.write_config(
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            f"  commit: {FAKE_COMMIT}\n"
            "  tree: not-a-tree\n"
        )
        self.assertIn(
            "agents.tree must be 40 lowercase hex characters", messages(self.check())
        )

    def test_exclude_must_be_a_list(self):
        self.write_config(
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            f"  commit: {FAKE_COMMIT}\n"
            "  exclude: single/path\n"
        )
        self.assertIn("agents.exclude must be a list", messages(self.check()))

    def test_exclude_entries_must_be_strings(self):
        self.write_config(
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            f"  commit: {FAKE_COMMIT}\n"
            "  exclude:\n"
            "    - null\n"
        )
        self.assertIn("agents.exclude entries must be strings", messages(self.check()))

    def test_exclude_entry_must_not_escape(self):
        for entry in ("/absolute/path", "../outside"):
            with self.subTest(entry=entry):
                self.write_config(
                    "agents:\n"
                    "  upstream: https://example.com/agents\n"
                    f"  commit: {FAKE_COMMIT}\n"
                    "  exclude:\n"
                    f"    - {entry}\n"
                )
                found = messages(self.check())
                self.assertTrue(
                    any("exclude entry escapes the repository" in m for m in found), found
                )

    def test_optional_must_be_a_mapping(self):
        self.write_config(
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            f"  commit: {FAKE_COMMIT}\n"
            "optional: yes\n"
        )
        self.assertIn("optional must be a mapping", messages(self.check()))

    def test_optional_bundles_must_be_a_list(self):
        self.write_config(
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            f"  commit: {FAKE_COMMIT}\n"
            "optional:\n"
            "  bundles: jira\n"
        )
        self.assertIn("optional.bundles must be a list", messages(self.check()))

    def test_optional_bundle_entries_must_be_strings(self):
        self.write_config(
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            f"  commit: {FAKE_COMMIT}\n"
            "optional:\n"
            "  bundles:\n"
            "    - null\n"
        )
        self.assertIn("optional.bundles entries must be strings", messages(self.check()))

    def test_optional_bundle_name_must_not_escape(self):
        for entry in ("../evil", "nested/name"):
            with self.subTest(entry=entry):
                self.write_config(
                    "agents:\n"
                    "  upstream: https://example.com/agents\n"
                    f"  commit: {FAKE_COMMIT}\n"
                    "optional:\n"
                    "  bundles:\n"
                    f"    - {entry}\n"
                )
                found = messages(self.check())
                self.assertTrue(
                    any("optional bundle name escapes the repository" in m for m in found),
                    found,
                )

    def test_duplicate_optional_bundle_warns(self):
        self.write_config(
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            f"  commit: {FAKE_COMMIT}\n"
            "optional:\n"
            "  bundles:\n"
            "    - jira\n"
            "    - jira\n"
            f"  tree: {FAKE_TREE}\n"
        )
        self.assertIn("duplicate optional bundle: jira", messages(self.check()))

    def test_invalid_optional_tree_format_is_an_error(self):
        self.write_config(
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            f"  commit: {FAKE_COMMIT}\n"
            "optional:\n"
            "  tree: short\n"
        )
        self.assertIn(
            "optional.tree must be 40 lowercase hex characters", messages(self.check())
        )

    def test_forge_alone_without_provider_passes(self):
        self.write_config(
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            f"  commit: {FAKE_COMMIT}\n"
            "optional:\n"
            "  bundles:\n"
            "    - forge\n"
            f"  tree: {FAKE_TREE}\n"
        )
        self.assertEqual(self.check(), [])

    def test_forge_with_two_providers_passes(self):
        self.write_config(
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            f"  commit: {FAKE_COMMIT}\n"
            "optional:\n"
            "  bundles:\n"
            "    - forge\n"
            "    - github\n"
            "    - gitlab\n"
            f"  tree: {FAKE_TREE}\n"
        )
        self.assertEqual(self.check(), [])

    def test_bundles_without_optional_tree_warns(self):
        self.write_config(
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            f"  commit: {FAKE_COMMIT}\n"
            "optional:\n"
            "  bundles:\n"
            "    - jira\n"
        )
        self.assertIn(
            "optional.bundles is set but optional.tree is missing",
            messages(self.check()),
        )


def flipped(hex_hash: str) -> str:
    replacement = "0" if hex_hash[0] != "0" else "1"
    return replacement + hex_hash[1:]


@unittest.skipUnless(shutil.which("git"), "git is required for provenance tests")
class GitFixtureTestCase(FixtureTestCase):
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

    def init_repo_with_payload(self, with_optional: bool = True) -> dict:
        init = subprocess.run(
            ["git", "init", "--quiet", "--initial-branch=main", str(self.root)],
            capture_output=True,
            text=True,
            check=False,
        )
        if init.returncode != 0:
            self.fail(f"git init failed: {init.stderr}")
        self.write("agents/rules/example.rule.md", "# Example rule\n")
        if with_optional:
            self.write("optional/demo/README.md", "# Demo bundle\n")
            self.write(
                "optional/demo/skills/do-thing/SKILL.md",
                "---\nname: do-thing\ndescription: Bundle skill.\n---\n# Skill\n",
            )
        self.run_git("add", "--all")
        self.run_git(
            "-c", "user.name=Validator Tests",
            "-c", "user.email=validator-tests@example.com",
            "commit", "--quiet", "--message", "Initial fixture",
        )
        hashes = {
            "commit": self.run_git("rev-parse", "HEAD").strip(),
            "agents_tree": self.run_git("rev-parse", "HEAD:agents").strip(),
        }
        if with_optional:
            hashes["optional_tree"] = self.run_git(
                "rev-parse", "HEAD:optional"
            ).strip()
        return hashes

    def write_recorded_config(
        self,
        commit: str,
        tree: str,
        optional_tree: str | None = None,
    ) -> None:
        body = (
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            f"  commit: {commit}\n"
            f"  tree: {tree}\n"
        )
        if optional_tree is not None:
            body += f"optional:\n  tree: {optional_tree}\n"
        self.write_config(body)


class CheckConfigProvenanceTests(GitFixtureTestCase):
    def test_matching_reachable_commit_and_trees_pass(self):
        hashes = self.init_repo_with_payload(with_optional=True)
        self.write_recorded_config(
            hashes["commit"], hashes["agents_tree"], hashes["optional_tree"]
        )
        self.assertEqual(validate.check_config(self.root, True), [])

    def test_mismatched_agents_tree_is_an_error(self):
        hashes = self.init_repo_with_payload(with_optional=False)
        self.write_recorded_config(hashes["commit"], flipped(hashes["agents_tree"]))
        found = messages(validate.check_config(self.root, True))
        self.assertIn("agents.tree does not match agents.commit", found)

    def test_unreachable_commit_skips_provenance(self):
        hashes = self.init_repo_with_payload(with_optional=False)
        self.assertNotEqual(FAKE_COMMIT, hashes["commit"])
        self.write_recorded_config(FAKE_COMMIT, flipped(hashes["agents_tree"]))
        self.assertEqual(validate.check_config(self.root, True), [])

    def test_installed_mode_skips_provenance(self):
        hashes = self.init_repo_with_payload(with_optional=False)
        self.write_recorded_config(hashes["commit"], flipped(hashes["agents_tree"]))
        self.assertEqual(validate.check_config(self.root, False), [])

    def test_commit_without_agents_tree_reports_missing_tree(self):
        hashes = self.init_repo_with_payload(with_optional=False)
        # git rm has no long form for recursive removal.
        self.run_git("rm", "--quiet", "-r", "agents")
        self.run_git(
            "-c",
            "user.name=Validator Tests",
            "-c",
            "user.email=validator-tests@example.com",
            "commit",
            "--quiet",
            "--message",
            "Remove agents tree",
        )
        commit = self.run_git("rev-parse", "HEAD").strip()
        self.write_recorded_config(commit, hashes["agents_tree"])
        found = messages(validate.check_config(self.root, True))
        self.assertIn("agents.commit has no agents tree", found)
        self.assertNotIn("agents.commit is not reachable in this repository", found)

    def test_mismatched_optional_tree_is_an_error(self):
        hashes = self.init_repo_with_payload(with_optional=True)
        self.write_recorded_config(
            hashes["commit"],
            hashes["agents_tree"],
            flipped(hashes["optional_tree"]),
        )
        found = messages(validate.check_config(self.root, True))
        self.assertIn("optional.tree does not match agents.commit", found)

    def test_optional_tree_without_optional_tree_at_commit_is_an_error(self):
        hashes = self.init_repo_with_payload(with_optional=False)
        self.write_recorded_config(
            hashes["commit"], hashes["agents_tree"], optional_tree=FAKE_TREE
        )
        findings = validate.check_config(self.root, True)
        self.assertTrue(
            any("has no optional tree" in m for m in messages(findings)),
            messages(findings),
        )


class CheckSelfSyncTests(FixtureTestCase):
    def test_installed_mode_never_checks_self_sync(self):
        self.build_happy_installed()
        self.assertEqual(validate.check_self_sync(self.root, False), [])

    def test_payload_without_installed_tree_is_skipped(self):
        self.write("agents/rules/example.rule.md", "# Example\n")
        self.assertEqual(validate.check_self_sync(self.root, True), [])

    def test_fallback_matching_copies_pass(self):
        self.build_happy_payload()
        self.assertEqual(validate.check_self_sync(self.root, True), [])

    def test_fallback_missing_copy_is_an_error(self):
        self.build_happy_payload()
        (self.root / ".agents" / "rules" / "example.rule.md").unlink()
        found = messages(validate.check_self_sync(self.root, True))
        self.assertTrue(
            any("self-sync missing: .agents/rules/example.rule.md" in m for m in found),
            found,
        )

    def test_fallback_stale_copy_is_an_error(self):
        self.build_happy_payload()
        self.write(".agents/rules/example.rule.md", "# Stale copy\n")
        found = messages(validate.check_self_sync(self.root, True))
        self.assertTrue(
            any("self-sync stale: .agents/rules/example.rule.md" in m for m in found),
            found,
        )

    def test_fallback_applies_when_recorded_tree_is_unreachable(self):
        # The happy fixture records a fake tree in a non-git directory, so
        # ls-tree fails and drift is detected against the payload on disk.
        self.build_happy_payload()
        self.write("agents/rules/example.rule.md", "# Payload changed\n")
        found = messages(validate.check_self_sync(self.root, True))
        self.assertTrue(any("self-sync stale" in m for m in found), found)

    def test_optional_bundle_files_do_not_need_installed_copies(self):
        self.build_happy_payload()
        self.write("optional/demo/skills/do-thing/SKILL.md", SKILL_BODY)
        self.assertEqual(validate.check_self_sync(self.root, True), [])


@unittest.skipUnless(shutil.which("git"), "git is required for self-sync tests")
class CheckSelfSyncRecordedTreeTests(GitFixtureTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.hashes = self.init_repo_with_payload(with_optional=False)
        self.write_recorded_config(self.hashes["commit"], self.hashes["agents_tree"])
        self.write(".agents/rules/example.rule.md", "# Example rule\n")

    def test_installed_copy_matching_recorded_tree_passes(self):
        self.assertEqual(validate.check_self_sync(self.root, True), [])

    def test_recorded_tree_lags_payload_on_disk_and_still_passes(self):
        # Payload changes land before the follow-up self-sync, so the
        # installed copy must match the recorded tree, not the disk payload.
        self.write("agents/rules/example.rule.md", "# Example rule, ahead\n")
        self.assertEqual(validate.check_self_sync(self.root, True), [])

    def test_stale_copy_against_recorded_tree_is_an_error(self):
        self.write(".agents/rules/example.rule.md", "# Stale copy\n")
        found = messages(validate.check_self_sync(self.root, True))
        self.assertTrue(
            any("self-sync stale: .agents/rules/example.rule.md" in m for m in found),
            found,
        )

    def test_missing_copy_against_recorded_tree_is_an_error(self):
        (self.root / ".agents" / "rules" / "example.rule.md").unlink()
        found = messages(validate.check_self_sync(self.root, True))
        self.assertTrue(
            any("self-sync missing: .agents/rules/example.rule.md" in m for m in found),
            found,
        )


class CheckGenericityTests(FixtureTestCase):
    def test_clean_payload_has_no_findings(self):
        self.build_happy_payload()
        self.assertEqual(validate.check_genericity(self.root, True), [])

    def test_denylist_term_reports_line_number(self):
        self.write_payload(
            "rules/example.rule.md", "# Rule\n\nThis mentions Kubernetes.\n"
        )
        findings = validate.check_genericity(self.root, True)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0][1], "error")
        self.assertIn("on line 3", findings[0][2])

    def test_denylist_matching_is_case_insensitive(self):
        self.write_payload("rules/example.rule.md", "# Rule\n\nKUBERNETES notes.\n")
        found = messages(validate.check_genericity(self.root, True))
        self.assertTrue(any("repository-specific term" in m for m in found), found)

    def test_absolute_home_path_is_an_error(self):
        path_text = "/" + "home/someone/project"
        self.write_payload("rules/example.rule.md", f"# Rule\n\nSee {path_text}.\n")
        found = messages(validate.check_genericity(self.root, True))
        self.assertTrue(any("absolute path on line 3" in m for m in found), found)

    def test_absolute_windows_user_path_is_an_error(self):
        self.write_payload(
            "rules/example.rule.md", "# Rule\n\nSee C:\\Users\\someone.\n"
        )
        findings = validate.check_genericity(self.root, True)
        self.assertEqual(len(findings), 1, findings)
        self.assertIn("on line 3", findings[0][2])

    def test_validator_script_itself_is_exempt(self):
        self.write_payload("scripts/validate.py", "# Mentions kubernetes here.\n")
        self.assertEqual(validate.check_genericity(self.root, True), [])

    def test_optional_bundle_is_exempt_from_genericity(self):
        self.build_happy_payload()
        self.write(
            "optional/demo/references/provider.reference.md",
            "# Provider notes about Kubernetes.\n",
        )
        self.assertEqual(validate.check_genericity(self.root, True), [])


class CheckPayloadTests(FixtureTestCase):
    def test_happy_payload_has_no_findings(self):
        self.build_happy_payload()
        self.assertEqual(validate.check_payload(self.root, True), [])

    def test_empty_file_warns(self):
        self.write_payload("references/empty.reference.md", "")
        findings = validate.check_payload(self.root, True)
        self.assertTrue(
            any(sev == "warning" and msg == "empty file" for _, sev, msg in findings),
            findings,
        )

    def test_core_and_bundle_collision_is_an_error(self):
        self.build_happy_payload()
        self.write("optional/demo/skills/do-thing/SKILL.md", SKILL_BODY)
        findings = validate.check_payload(self.root, True)
        self.assertTrue(
            any("collides with" in m for m in messages(findings)), messages(findings)
        )

    def test_collision_is_case_insensitive(self):
        self.build_happy_payload()
        self.write_payload("references/Topic.reference.md", "# Topic\n")
        self.write("optional/demo/references/topic.reference.md", "# Bundle topic\n")
        findings = validate.check_payload(self.root, True)
        self.assertTrue(
            any("collides with" in m for m in messages(findings)), messages(findings)
        )

    def test_empty_optional_bundle_readme_is_exempt(self):
        self.build_happy_payload()
        self.write("optional/demo/README.md", "")
        self.assertEqual(validate.check_payload(self.root, True), [])


class CheckDuplicateProseTests(FixtureTestCase):
    PARAGRAPH = (
        "Alpha bravo charlie delta echo foxtrot golf hotel india juliet kilo.\n"
    )

    def test_happy_payload_has_no_findings(self):
        self.build_happy_payload()
        self.assertEqual(validate.check_duplicate_prose(self.root, True), [])

    def test_duplicate_paragraph_across_files_warns(self):
        self.build_happy_payload()
        self.write_payload("references/topic.reference.md", "# Topic\n\n" + self.PARAGRAPH)
        self.write_payload("rules/example.rule.md", "# Rule\n\n" + self.PARAGRAPH)
        findings = validate.check_duplicate_prose(self.root, True)
        self.assertEqual(len(findings), 1, findings)
        path, severity, message = findings[0]
        self.assertEqual(severity, "warning")
        self.assertTrue(path.as_posix().endswith("rules/example.rule.md"), path)
        self.assertIn("duplicate prose (11 words)", message)
        self.assertIn("agents/references/topic.reference.md:3", message)

    def test_formatting_differences_still_count_as_duplicate(self):
        self.build_happy_payload()
        self.write_payload("references/topic.reference.md", "# Topic\n\n" + self.PARAGRAPH)
        formatted = (
            "**ALPHA** bravo [charlie](https://example.com/charlie) delta\n"
            "echo foxtrot golf hotel india juliet kilo.\n"
        )
        self.write_payload("rules/example.rule.md", "# Rule\n\n" + formatted)
        findings = validate.check_duplicate_prose(self.root, True)
        self.assertEqual(len(findings), 1, findings)

    def test_duplicate_paragraph_within_one_file_warns(self):
        self.build_happy_payload()
        self.write_payload(
            "rules/example.rule.md",
            "# Rule\n\n" + self.PARAGRAPH + "\n" + self.PARAGRAPH,
        )
        findings = validate.check_duplicate_prose(self.root, True)
        self.assertEqual(len(findings), 1, findings)
        self.assertIn("also at agents/rules/example.rule.md:3", findings[0][2])

    def test_short_duplicate_is_ignored(self):
        self.build_happy_payload()
        short = "Alpha bravo charlie delta echo.\n"
        self.write_payload("references/topic.reference.md", "# Topic\n\n" + short)
        self.write_payload("rules/example.rule.md", "# Rule\n\n" + short)
        self.assertEqual(validate.check_duplicate_prose(self.root, True), [])

    def test_installed_mirror_copy_is_not_a_duplicate(self):
        self.build_happy_payload()
        self.write_payload("rules/example.rule.md", "# Rule\n\n" + self.PARAGRAPH)
        self.assertEqual(validate.check_duplicate_prose(self.root, True), [])

    def test_changelog_and_generated_catalog_are_skipped(self):
        self.build_happy_payload()
        self.write_payload("rules/example.rule.md", "# Rule\n\n" + self.PARAGRAPH)
        self.write("CHANGELOG.md", "# Changelog\n\n" + self.PARAGRAPH)
        self.write("docs/asset-catalog.md", "# Catalog\n\n" + self.PARAGRAPH)
        self.assertEqual(validate.check_duplicate_prose(self.root, True), [])

    def test_duplicate_only_inside_optional_bundles_is_skipped(self):
        self.build_happy_payload()
        self.write(
            "optional/demo/references/topic.reference.md",
            "# Topic\n\n" + self.PARAGRAPH,
        )
        self.write(
            "optional/other/references/topic.reference.md",
            "# Topic\n\n" + self.PARAGRAPH,
        )
        self.assertEqual(validate.check_duplicate_prose(self.root, True), [])

    def test_duplicate_between_core_and_optional_bundle_warns(self):
        self.build_happy_payload()
        self.write_payload("rules/example.rule.md", "# Rule\n\n" + self.PARAGRAPH)
        self.write(
            "optional/demo/references/topic.reference.md",
            "# Topic\n\n" + self.PARAGRAPH,
        )
        findings = validate.check_duplicate_prose(self.root, True)
        self.assertEqual(len(findings), 1, findings)
        self.assertEqual(findings[0][1], "warning")
        self.assertIn("agents/rules/example.rule.md", findings[0][2])

    def test_exempt_boilerplate_is_skipped(self):
        self.build_happy_payload()
        boilerplate = (
            "Use that prompt when you want a short reusable invocation for "
            "this workflow. Treat this skill as the procedural source of "
            "truth and keep the prompt concise.\n"
        )
        self.write_payload("references/topic.reference.md", "# Topic\n\n" + boilerplate)
        self.write_payload("rules/example.rule.md", "# Rule\n\n" + boilerplate)
        self.assertEqual(validate.check_duplicate_prose(self.root, True), [])

    def test_installed_mode_scans_root_agents_file(self):
        self.build_happy_installed()
        self.write("AGENTS.md", "# Agents\n\n" + self.PARAGRAPH)
        self.write(".agents/rules/example.rule.md", "# Rule\n\n" + self.PARAGRAPH)
        findings = validate.check_duplicate_prose(self.root, False)
        self.assertEqual(len(findings), 1, findings)
        self.assertEqual(findings[0][1], "warning")

    def test_warning_passes_without_strict_and_fails_with_strict(self):
        self.build_happy_payload()
        self.write_payload("references/topic.reference.md", "# Topic\n\n" + self.PARAGRAPH)
        self.write_payload("rules/example.rule.md", "# Rule\n\n" + self.PARAGRAPH)
        relaxed = self.run_validator()
        self.assertEqual(relaxed.returncode, 0, relaxed.stdout)
        self.assertIn("duplicate prose", relaxed.stdout)
        self.assertIn("0 error(s), 1 warning(s)", relaxed.stdout)
        strict = self.run_validator("--strict")
        self.assertEqual(strict.returncode, 1)
        self.assertIn("duplicate prose", strict.stdout)


class CheckReferenceCyclesTests(FixtureTestCase):
    def test_happy_payload_has_no_findings(self):
        self.build_happy_payload()
        self.assertEqual(validate.check_reference_cycles(self.root, True), [])

    def test_reference_to_skill_cycle_warns(self):
        self.build_happy_payload()
        self.write_payload(
            "references/topic.reference.md",
            "# Topic\n\nUse `.agents/skills/do-thing/SKILL.md`.\n",
        )
        self.write_payload(
            "skills/do-thing/SKILL.md",
            SKILL_BODY + "\nRead `.agents/references/topic.reference.md`.\n",
        )
        findings = validate.check_reference_cycles(self.root, True)
        self.assertEqual(len(findings), 1, findings)
        self.assertEqual(findings[0][1], "warning")
        self.assertIn("reference cycle", findings[0][2])
        self.assertIn(
            ".agents/references/runtime-references.reference.md", findings[0][2]
        )

    def test_prompt_skill_pair_is_accepted(self):
        self.build_happy_payload()
        self.write_payload(
            "prompts/do-thing.prompt.md",
            "# Do thing prompt\n\nWorkflow: `.agents/skills/do-thing/SKILL.md`.\n",
        )
        self.write_payload(
            "skills/do-thing/SKILL.md",
            SKILL_BODY + "\nPrompt: `.agents/prompts/do-thing.prompt.md`.\n",
        )
        self.assertEqual(validate.check_reference_cycles(self.root, True), [])

    def test_self_reference_warns(self):
        self.build_happy_payload()
        self.write_payload(
            "references/topic.reference.md",
            "# Topic\n\nSee `.agents/references/topic.reference.md`.\n",
        )
        findings = validate.check_reference_cycles(self.root, True)
        self.assertEqual(len(findings), 1, findings)
        self.assertEqual(findings[0][1], "warning")

    def test_installed_mode_skips_consumer_data(self):
        self.build_happy_installed()
        self.write(
            ".agents/references/topic.reference.md",
            "# Topic\n\nRecord values in `.agents/context/topic.md`.\n",
        )
        self.write(
            ".agents/context/topic.md",
            "# Topic\n\nSee `.agents/references/topic.reference.md`.\n",
        )
        self.assertEqual(validate.check_reference_cycles(self.root, False), [])


class OptionalBundleTests(FixtureTestCase):
    def test_asset_bases_include_bundles_only_in_payload_mode(self):
        self.build_happy_payload()
        self.write("optional/demo/README.md", "# Demo\n")
        payload_bases = validate.asset_bases(self.root, True)
        self.assertIn((self.root / "optional" / "demo", True), payload_bases)
        self.assertIn((self.root / "agents", False), payload_bases)
        installed_bases = validate.asset_bases(self.root, False)
        self.assertEqual(installed_bases, [(self.root / ".agents", False)])

    def test_bundle_skill_naming_is_checked(self):
        self.build_happy_payload()
        self.write(
            "optional/demo/skills/SingleWord/SKILL.md",
            "---\nname: SingleWord\ndescription: A skill.\n---\n# Skill\n",
        )
        found = messages(validate.check_naming(self.root, True))
        self.assertTrue(any("is not <verb>-<noun>" in m for m in found), found)

    def test_bundle_skill_frontmatter_is_checked(self):
        self.build_happy_payload()
        self.write(
            "optional/demo/skills/do-thing/SKILL.md",
            "---\nname: do-thing\n---\n# Skill\n",
        )
        found = messages(validate.check_frontmatter(self.root, True))
        self.assertIn("missing frontmatter 'description'", found)

    def test_bundle_secrets_are_checked(self):
        self.build_happy_payload()
        self.write(
            "optional/demo/references/notes.reference.md",
            "# Notes\n\n" + "AKIA" + "A" * 16 + "\n",
        )
        found = messages(validate.check_secrets(self.root, True))
        self.assertIn("possible secret: AWS access key", found)

    def test_bundle_markdown_lists_are_checked(self):
        self.build_happy_payload()
        self.write(
            "optional/demo/references/notes.reference.md",
            "# Notes\n\n2. Second\n",
        )
        found = messages(validate.check_markdown_lists(self.root, True))
        self.assertTrue(any("ordered list" in m for m in found), found)


class LintingTests(FixtureTestCase):
    """Linting section shape, installed drift, and payload parity checks."""

    PACKAGE_JSON = (
        '{"scripts": {"prepare": "husky"}, "devDependencies": '
        '{"prettier": "3.10.2", "markdownlint-cli2": "0.24.2"}}\n'
    )

    def write_linting_config(self, linting_body: str) -> None:
        self.write_config(
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            f"  commit: {FAKE_COMMIT}\n"
            "linting:\n"
            f"{linting_body}"
        )

    def write_installed_linting_files(self) -> None:
        self.write(".github/workflows/agents-lint.yml", "name: Agents lint\n")
        self.write("package.json", self.PACKAGE_JSON)
        self.write("prettier.config.ts", "export default {};\n")
        self.write(".markdownlint-cli2.jsonc", '{"config": {"MD013": false}}\n')
        self.write("lint-staged.config.ts", "export default {};\n")
        self.write(".prettierignore", "node_modules/\n")
        self.write(".husky/pre-commit", "bunx lint-staged\n")

    def build_linting_payload(self, *, mirror: bool = True) -> Path:
        self.build_happy_payload()
        files = {
            "prettier.config.ts": "export default {};\n",
            "lint-staged.config.ts": "export default {};\n",
            ".husky/pre-commit": "bunx lint-staged\n",
            "package.json": self.PACKAGE_JSON,
            ".markdownlint-cli2.jsonc": '{"config": {"MD013": false}}\n',
            ".prettierignore": "node_modules/\n",
            ".github/workflows/agents-lint.yml": "name: Agents lint\n",
            "bun.lock": '{"prettier": "3.10.2", "markdownlint-cli2": "0.24.2"}\n',
        }
        for relative, content in files.items():
            if mirror:
                self.write(relative, content)
            self.write(f"linting/{relative}", content)
        return self.root

    def test_valid_linting_section_has_no_findings(self):
        self.build_happy_installed()
        self.write_installed_linting_files()
        self.write_linting_config(
            f"  tree: {FAKE_TREE}\n  ci: github\n  pm: bun\n"
        )
        self.assertEqual(validate.check_config(self.root, False), [])
        self.assertEqual(validate.check_linting(self.root, False), [])

    def test_none_components_need_no_tree(self):
        self.build_happy_installed()
        self.write_linting_config("  ci: none\n  pm: none\n")
        self.assertEqual(validate.check_config(self.root, False), [])
        self.assertEqual(validate.check_linting(self.root, False), [])

    def test_adopted_component_without_tree_is_an_error(self):
        self.build_happy_installed()
        self.write_linting_config("  ci: github\n  pm: bun\n")
        found = messages(validate.check_config(self.root, False))
        self.assertIn(
            "linting.ci or linting.pm is set but linting.tree is missing", found
        )

    def test_unknown_ci_pm_and_key_are_errors(self):
        self.build_happy_installed()
        self.write_linting_config(
            f"  tree: {FAKE_TREE}\n  ci: gitlab\n  pm: yarn\n  bogus: x\n"
        )
        found = messages(validate.check_config(self.root, False))
        self.assertIn("unknown linting.ci: gitlab", found)
        self.assertIn("unknown linting.pm: yarn", found)
        self.assertIn("unknown linting key: bogus", found)

    def test_npm_pm_is_accepted(self):
        self.build_happy_installed()
        self.write_linting_config(
            f"  tree: {FAKE_TREE}\n  ci: github\n  pm: npm\n"
        )
        self.assertEqual(validate.check_config(self.root, False), [])

    def test_empty_linting_section_is_an_error(self):
        self.build_happy_installed()
        self.write_linting_config("")
        found = messages(validate.check_config(self.root, False))
        self.assertTrue(any("linting section is empty" in m for m in found), found)

    def test_malformed_linting_tree_is_an_error(self):
        self.build_happy_installed()
        self.write_linting_config("  tree: abc123\n  ci: github\n  pm: bun\n")
        found = messages(validate.check_config(self.root, False))
        self.assertIn(
            "linting.tree must be 40 lowercase hex characters", found
        )

    def test_installed_missing_workflow_and_package_are_errors(self):
        self.build_happy_installed()
        self.write_linting_config(
            f"  tree: {FAKE_TREE}\n  ci: github\n  pm: bun\n"
        )
        found = validate.check_linting(self.root, False)
        self.assertIn(
            "linting.ci is github but the workflow is missing", messages(found)
        )
        self.assertIn(
            "linting.pm is bun but package.json is missing", messages(found)
        )

    def test_installed_missing_dev_dependency_is_an_error(self):
        self.build_happy_installed()
        self.write_installed_linting_files()
        self.write(
            "package.json",
            '{"scripts": {"prepare": "husky"}, "devDependencies": '
            '{"prettier": "3.10.2"}}\n',
        )
        self.write_linting_config(
            f"  tree: {FAKE_TREE}\n  ci: github\n  pm: bun\n"
        )
        found = messages(validate.check_linting(self.root, False))
        self.assertIn(
            "package.json is missing the markdownlint-cli2 devDependency", found
        )

    def test_installed_missing_hook_warns(self):
        self.build_happy_installed()
        self.write_installed_linting_files()
        (self.root / ".husky" / "pre-commit").unlink()
        self.write_linting_config(
            f"  tree: {FAKE_TREE}\n  ci: github\n  pm: bun\n"
        )
        found = validate.check_linting(self.root, False)
        self.assertEqual(severities(found), ["warning"])
        self.assertIn("linting file missing: .husky/pre-commit", messages(found))

    def test_installed_npm_missing_package_is_an_error(self):
        self.build_happy_installed()
        self.write_linting_config(
            f"  tree: {FAKE_TREE}\n  ci: github\n  pm: npm\n"
        )
        found = validate.check_linting(self.root, False)
        self.assertIn(
            "linting.pm is npm but package.json is missing", messages(found)
        )

    def test_installed_npm_missing_dev_dependency_is_an_error(self):
        self.build_happy_installed()
        self.write_installed_linting_files()
        self.write(
            "package.json",
            '{"scripts": {"prepare": "husky"}, "devDependencies": '
            '{"prettier": "3.10.2"}}\n',
        )
        self.write_linting_config(
            f"  tree: {FAKE_TREE}\n  ci: github\n  pm: npm\n"
        )
        found = messages(validate.check_linting(self.root, False))
        self.assertIn(
            "package.json is missing the markdownlint-cli2 devDependency", found
        )

    def test_installed_npm_missing_hook_warns(self):
        self.build_happy_installed()
        self.write_installed_linting_files()
        (self.root / ".husky" / "pre-commit").unlink()
        self.write_linting_config(
            f"  tree: {FAKE_TREE}\n  ci: github\n  pm: npm\n"
        )
        found = validate.check_linting(self.root, False)
        self.assertEqual(severities(found), ["warning"])
        self.assertIn("linting file missing: .husky/pre-commit", messages(found))

    def test_installed_npm_linting_has_no_findings(self):
        self.build_happy_installed()
        self.write_installed_linting_files()
        self.write_linting_config(
            f"  tree: {FAKE_TREE}\n  ci: github\n  pm: npm\n"
        )
        self.assertEqual(validate.check_linting(self.root, False), [])

    def test_parity_happy_payload_has_no_findings(self):
        self.build_linting_payload()
        self.assertEqual(validate.check_linting(self.root, True), [])

    def test_parity_missing_template_is_an_error(self):
        self.build_happy_payload()
        self.write("linting/prettier.config.ts", "export default {};\n")
        found = messages(validate.check_linting(self.root, True))
        self.assertIn(
            "missing linting template: linting/package.json", found
        )

    def test_parity_template_drift_is_an_error(self):
        self.build_linting_payload()
        self.write("linting/prettier.config.ts", "export default {semi: false};\n")
        self.write(
            "linting/package.json",
            '{"scripts": {"prepare": "husky"}, "devDependencies": '
            '{"prettier": "0.0.0", "markdownlint-cli2": "0.24.2"}}\n',
        )
        found = messages(validate.check_linting(self.root, True))
        self.assertIn(
            "linting/prettier.config.ts differs from prettier.config.ts", found
        )
        self.assertIn(
            "linting/package.json devDependencies differ from package.json", found
        )

    def test_strip_jsonc_comments_preserves_urls_in_strings(self):
        text = '{"home": "https://example.com"} // trailing comment\n'
        self.assertEqual(
            validate.json.loads(validate._strip_jsonc_comments(text)),
            {"home": "https://example.com"},
        )


class CommandLineTests(FixtureTestCase):
    def test_happy_payload_exits_zero(self):
        self.build_happy_payload()
        result = self.run_validator("--strict")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("payload mode: 0 error(s), 0 warning(s)", result.stdout)

    def test_happy_installed_exits_zero(self):
        self.build_happy_installed()
        result = self.run_validator("--strict")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("installed mode: 0 error(s), 0 warning(s)", result.stdout)

    def test_error_exits_one_and_reports_message(self):
        self.build_happy_payload()
        self.write_payload(
            "rules/example.rule.md", "# Rule\n\n1. First\n2. Second\n"
        )
        result = self.run_validator("--strict")
        self.assertEqual(result.returncode, 1)
        self.assertIn("ordered list must use '1.' on line 4", result.stdout)
        self.assertIn("payload mode: 1 error(s), 0 warning(s)", result.stdout)

    def test_warning_only_passes_without_strict_and_fails_with_strict(self):
        self.build_happy_payload()
        shutil.rmtree(self.root / "agents" / "references")
        relaxed = self.run_validator()
        self.assertEqual(relaxed.returncode, 0, relaxed.stdout)
        self.assertIn("1 warning(s)", relaxed.stdout)
        strict = self.run_validator("--strict")
        self.assertEqual(strict.returncode, 1)
        self.assertIn("missing directory", strict.stdout)

    def test_quiet_hides_warnings_but_keeps_summary(self):
        self.build_happy_payload()
        shutil.rmtree(self.root / "agents" / "references")
        result = self.run_validator("--strict", "--quiet")
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("missing directory", result.stdout)
        self.assertIn("1 warning(s)", result.stdout)

    def test_empty_root_fails_in_installed_mode(self):
        result = self.run_validator()
        self.assertEqual(result.returncode, 1)
        self.assertIn("installed mode:", result.stdout)
        self.assertIn("AGENTS.md", result.stdout)


if __name__ == "__main__":
    unittest.main()
