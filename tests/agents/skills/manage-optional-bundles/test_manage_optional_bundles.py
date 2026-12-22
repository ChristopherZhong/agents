"""Tests for the manage-optional-bundles skill helper.

The helper ships to consumers in
``agents/skills/manage-optional-bundles/``. These tests mirror that payload
path. This file lives under ``tests/`` so the test does not ship inside the
payload.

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

REPO_ROOT = Path(__file__).resolve().parents[4]
SCRIPT_PATH = (
    REPO_ROOT
    / "agents"
    / "skills"
    / "manage-optional-bundles"
    / "manage-optional-bundles.py"
)

spec = importlib.util.spec_from_file_location(
    "manage_optional_bundles", SCRIPT_PATH
)
assert spec is not None and spec.loader is not None
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)
remover = installer

FAKE_COMMIT = "a" * 40
FAKE_TREE = "b" * 40

MANIFEST = (
    "# Optional bundles\n\n"
    "| Bundle | Kind | Install with | Contents |\n"
    "|---|---|---|---|\n"
    "| `forge` | Change requests | a provider | Neutral workflow |\n"
    "| `github` | Provider | `forge` | GitHub commands |\n"
    "| `gitlab` | Provider | `forge` | GitLab commands |\n"
    "| `jira` | Issue tracking | — | Jira specialist |\n"
    "| `demo` | Demo | — | Demo bundle |\n"
    "| `other` | Demo | — | Other bundle |\n"
)

BUNDLE_SKILL = "---\nname: demo-skill\ndescription: Demo.\n---\n# Demo\n"
FORGE_SKILL = "---\nname: forge-skill\ndescription: Forge.\n---\n# Forge\n"
GITHUB_REF = "# GitHub reference\n"
GITLAB_REF = "# GitLab reference\n"
OTHER_SKILL = "---\nname: other-skill\ndescription: Other.\n---\n# Other\n"
SHARED_REF = "# Shared reference\n"
CORE_REF = "# Core topic\n"

# bundle name -> {installed relative path: content}
BUNDLE_FILES = {
    "demo": {
        "skills/demo-skill/SKILL.md": BUNDLE_SKILL,
        "references/shared.reference.md": SHARED_REF,
    },
    "other": {
        "skills/other-skill/SKILL.md": OTHER_SKILL,
        "references/shared.reference.md": SHARED_REF,
    },
    "forge": {
        "skills/forge-skill/SKILL.md": FORGE_SKILL,
    },
    "github": {
        "references/github.reference.md": GITHUB_REF,
    },
}


def write_file(root: Path, relative: str, content: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    return path


class ValidBundleNameTests(unittest.TestCase):
    def test_plain_names_pass(self):
        for name in ("jira", "forge", "data-base1"):
            with self.subTest(name=name):
                self.assertTrue(installer.valid_bundle_name(name))

    def test_escaping_names_fail(self):
        for name in ("", ".", "..", "../evil", "nested/name", "a\\b"):
            with self.subTest(name=name):
                self.assertFalse(installer.valid_bundle_name(name))

class ParseManifestTests(unittest.TestCase):
    def test_reads_bundle_and_install_with_columns(self):
        self.assertEqual(
            installer.parse_manifest(MANIFEST),
            {
                "forge": "a provider",
                "github": "forge",
                "gitlab": "forge",
                "jira": "—",
                "demo": "—",
                "other": "—",
            },
        )

    def test_non_table_lines_are_ignored(self):
        self.assertEqual(installer.parse_manifest("no table here\n"), {})

class BundleDependenciesTests(unittest.TestCase):
    def test_manifest_columns_become_dependencies(self):
        manifest = installer.parse_manifest(MANIFEST)
        dependencies, neutral = installer.bundle_dependencies(manifest)
        self.assertEqual(dependencies["github"], {"forge"})
        self.assertEqual(dependencies["jira"], set())
        self.assertEqual(neutral, {"forge"})

    def test_jira_installs_issues(self):
        manifest = installer.parse_manifest(
            "| Bundle | Kind | Install with | Contents |\n"
            "|---|---|---|---|\n"
            "| `issues` | Issue management | a provider | Neutral workflow |\n"
            "| `jira` | Provider | `issues` | Jira commands |\n"
        )
        dependencies, neutral = installer.bundle_dependencies(manifest)
        self.assertEqual(dependencies["jira"], {"issues"})
        self.assertEqual(neutral, {"issues"})

    def test_closure_includes_transitive_dependencies(self):
        dependencies = {"a": {"b"}, "b": {"c"}, "c": set()}
        self.assertEqual(
            installer.with_dependencies(["a"], dependencies), {"a", "b", "c"}
        )

    def test_closure_terminates_on_a_cycle(self):
        dependencies = {"a": {"b"}, "b": {"a"}}
        self.assertEqual(
            installer.with_dependencies(["a"], dependencies), {"a", "b"}
        )

class RecordedConfigTests(unittest.TestCase):
    def test_recorded_bundles_block_style(self):
        lines = [
            "agents:",
            "  upstream: https://example.com/agents",
            "optional:",
            "  bundles:",
            "    - jira",
            "    - forge",
            f"  tree: {FAKE_TREE}",
        ]
        self.assertEqual(installer.recorded_bundles(lines), ["jira", "forge"])
        self.assertEqual(installer.recorded_tree(lines), FAKE_TREE)

    def test_recorded_bundles_flow_style(self):
        lines = ["optional:", "  bundles: [jira, forge]", f"  tree: {FAKE_TREE}"]
        self.assertEqual(installer.recorded_bundles(lines), ["jira", "forge"])

    def test_absent_optional_block(self):
        lines = ["agents:", "  upstream: https://example.com/agents"]
        self.assertEqual(installer.recorded_bundles(lines), [])
        self.assertIsNone(installer.recorded_tree(lines))

    def test_preserved_block_lines_keep_unknown_keys(self):
        lines = [
            "optional:",
            "  bundles:",
            "    - jira",
            f"  tree: {FAKE_TREE}",
            "  note: keep me",
        ]
        self.assertEqual(installer.preserved_block_lines(lines), ["  note: keep me"])

class RewriteConfigTests(unittest.TestCase):
    def test_appends_optional_block_when_absent(self):
        text = "agents:\n  upstream: https://example.com/agents\n"
        result = installer.rewrite_config(text, ["jira"], FAKE_TREE)
        self.assertEqual(
            result,
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            "optional:\n"
            "  bundles:\n"
            "    - jira\n"
            f"  tree: {FAKE_TREE}\n",
        )

    def test_replaces_existing_block_and_keeps_other_lines(self):
        text = (
            "agents:\n"
            f"  commit: {FAKE_COMMIT}\n"
            "optional:\n"
            "  bundles:\n"
            "    - jira\n"
            f"  tree: {'c' * 40}\n"
            "  note: keep me\n"
            "other: tail\n"
        )
        result = installer.rewrite_config(text, ["forge", "jira"], FAKE_TREE)
        self.assertIn(f"  commit: {FAKE_COMMIT}\n", result)
        self.assertIn("    - forge\n    - jira\n", result)
        self.assertIn(f"  tree: {FAKE_TREE}\n", result)
        self.assertIn("  note: keep me\n", result)
        self.assertIn("other: tail\n", result)
        self.assertNotIn("c" * 40, result)

class AgentsValueTests(unittest.TestCase):
    LINES = [
        "agents:",
        "  upstream: https://example.com/agents.git",
        f"  commit: '{FAKE_COMMIT}'",
        "optional:",
        "  tree: abc",
    ]

    def test_reads_upstream_and_commit(self):
        self.assertEqual(
            installer.agents_value(self.LINES, "upstream"),
            "https://example.com/agents.git",
        )
        self.assertEqual(installer.agents_value(self.LINES, "commit"), FAKE_COMMIT)

    def test_missing_key_returns_none(self):
        self.assertIsNone(installer.agents_value(self.LINES, "nope"))
        self.assertIsNone(installer.agents_value([], "upstream"))

class RemoveFromConfigTests(unittest.TestCase):
    def test_remaining_bundle_keeps_block_and_tree(self):
        text = (
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            "optional:\n"
            "  bundles:\n"
            "    - demo\n"
            "    - other\n"
            f"  tree: {FAKE_TREE}\n"
        )
        self.assertEqual(
            remover.remove_from_config(text, ["other"], FAKE_TREE),
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            "optional:\n"
            "  bundles:\n"
            "    - other\n"
            f"  tree: {FAKE_TREE}\n",
        )

    def test_last_removal_drops_optional_block(self):
        text = (
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            "optional:\n"
            "  bundles:\n"
            "    - demo\n"
            f"  tree: {FAKE_TREE}\n"
        )
        self.assertEqual(
            remover.remove_from_config(text, [], None),
            "agents:\n  upstream: https://example.com/agents\n",
        )

    def test_unknown_keys_survive_an_empty_bundle_list(self):
        text = (
            "agents:\n"
            "  upstream: https://example.com/agents\n"
            "optional:\n"
            "  bundles:\n"
            "    - demo\n"
            f"  tree: {FAKE_TREE}\n"
            "  note: keep me\n"
        )
        result = remover.remove_from_config(text, [], None)
        self.assertIn("optional:\n  note: keep me\n", result)
        self.assertNotIn("bundles:", result)

    def test_missing_optional_block_is_unchanged(self):
        text = "agents:\n  upstream: https://example.com/agents\n"
        self.assertEqual(remover.remove_from_config(text, [], None), text)

@unittest.skipUnless(shutil.which("git"), "git is required for installer tests")
class InstallIntegrationTests(unittest.TestCase):
    """Run the installer against a fixture upstream and consumer repo."""

    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.base = Path(self._temp.name)
        self.upstream = self.base / "upstream"
        self.consumer = self.base / "consumer"
        self._make_upstream()
        self._make_consumer()

    def run_git(self, repo: Path, *args: str) -> str:
        result = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            self.fail(f"git {' '.join(args)} failed: {result.stderr}")
        return result.stdout

    def _make_upstream(self) -> None:
        init = subprocess.run(
            ["git", "init", "--quiet", "--initial-branch=main", str(self.upstream)],
            capture_output=True,
            text=True,
            check=False,
        )
        if init.returncode != 0:
            self.fail(f"git init failed: {init.stderr}")
        write_file(self.upstream, "optional/README.md", MANIFEST)
        write_file(self.upstream, "optional/jira/README.md", "# Jira bundle\n")
        write_file(
            self.upstream,
            "optional/jira/skills/jira-specialist/SKILL.md",
            BUNDLE_SKILL,
        )
        write_file(
            self.upstream,
            "optional/jira/references/jira.reference.md",
            "# Jira reference\n",
        )
        write_file(
            self.upstream,
            "optional/forge/skills/forge-skill/SKILL.md",
            FORGE_SKILL,
        )
        write_file(
            self.upstream,
            "optional/github/references/github.reference.md",
            GITHUB_REF,
        )
        write_file(
            self.upstream,
            "optional/gitlab/references/gitlab.reference.md",
            GITLAB_REF,
        )
        self.run_git(self.upstream, "add", "--all")
        self.run_git(
            self.upstream,
            "-c", "user.name=Installer Tests",
            "-c", "user.email=installer-tests@example.com",
            "commit", "--quiet", "--message", "Fixture upstream",
        )
        self.commit = self.run_git(self.upstream, "rev-parse", "HEAD").strip()
        self.optional_tree = self.run_git(
            self.upstream, "rev-parse", "HEAD:optional"
        ).strip()

    def consumer_config(
        self, upstream: str | None = None, commit: str | None = None
    ) -> str:
        body = "agents:\n"
        if upstream is None:
            upstream = str(self.upstream)
        if upstream:
            body += f"  upstream: {upstream}\n"
        body += f"  commit: {commit or self.commit}\n"
        write_file(self.consumer, ".agents/config.yaml", body)
        return body

    def _make_consumer(self) -> None:
        self.consumer.mkdir(parents=True)
        self.consumer_config()

    def run_installer(
        self, bundles: tuple[str, ...] = ("jira",), extra: tuple[str, ...] = ()
    ) -> subprocess.CompletedProcess:
        # No --upstream or --commit: both defaults come from the recorded
        # consumer config (agents.upstream and agents.commit).
        args = [
            sys.executable,
            str(SCRIPT_PATH), "install",
            "--target",
            str(self.consumer),
        ]
        for bundle in bundles:
            args += ["--bundle", bundle]
        args += list(extra)
        return subprocess.run(
            args, capture_output=True, text=True, check=False
        )

    def test_dry_run_writes_nothing(self):
        before = (self.consumer / ".agents" / "config.yaml").read_text(
            encoding="utf-8"
        )
        result = self.run_installer(extra=("--dry-run",))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("dry-run:", result.stdout)
        self.assertFalse((self.consumer / ".agents" / "skills").exists())
        self.assertEqual(
            (self.consumer / ".agents" / "config.yaml").read_text(encoding="utf-8"),
            before,
        )

    def test_install_copies_assets_and_records_bundle(self):
        result = self.run_installer()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        skill = (
            self.consumer / ".agents" / "skills" / "jira-specialist" / "SKILL.md"
        )
        self.assertEqual(skill.read_text(encoding="utf-8"), BUNDLE_SKILL)
        reference = (
            self.consumer / ".agents" / "references" / "jira.reference.md"
        )
        self.assertEqual(reference.read_text(encoding="utf-8"), "# Jira reference\n")
        # The bundle README is documentation, not an installed file.
        self.assertFalse((self.consumer / ".agents" / "README.md").exists())
        config = (self.consumer / ".agents" / "config.yaml").read_text(
            encoding="utf-8"
        )
        self.assertIn("    - jira\n", config)
        self.assertIn(f"  tree: {self.optional_tree}\n", config)

    def test_unknown_bundle_is_refused(self):
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_PATH), "install",
                "--target",
                str(self.consumer),
                "--upstream",
                str(self.upstream),
                "--bundle",
                "nosuchbundle",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("unknown bundle", result.stderr)

    def test_collision_is_refused_without_writing(self):
        existing = write_file(
            self.consumer,
            ".agents/skills/jira-specialist/SKILL.md",
            "local divergence\n",
        )
        result = self.run_installer()
        self.assertEqual(result.returncode, 1)
        self.assertIn("differ from the bundle content", result.stderr)
        self.assertEqual(existing.read_text(encoding="utf-8"), "local divergence\n")
        config = (self.consumer / ".agents" / "config.yaml").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("jira", config)

    def test_install_provider_auto_includes_neutral_bundle(self):
        result = self.run_installer(bundles=("github",))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("include forge (dependency)", result.stdout)
        forge_skill = (
            self.consumer / ".agents" / "skills" / "forge-skill" / "SKILL.md"
        )
        self.assertEqual(forge_skill.read_text(encoding="utf-8"), FORGE_SKILL)
        github_ref = (
            self.consumer / ".agents" / "references" / "github.reference.md"
        )
        self.assertEqual(github_ref.read_text(encoding="utf-8"), GITHUB_REF)
        config = (self.consumer / ".agents" / "config.yaml").read_text(
            encoding="utf-8"
        )
        self.assertIn("    - forge\n    - github\n", config)

    def test_install_forge_alone_allowed(self):
        result = self.run_installer(bundles=("forge",))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        forge_skill = (
            self.consumer / ".agents" / "skills" / "forge-skill" / "SKILL.md"
        )
        self.assertEqual(forge_skill.read_text(encoding="utf-8"), FORGE_SKILL)
        config = (self.consumer / ".agents" / "config.yaml").read_text(
            encoding="utf-8"
        )
        self.assertIn("    - forge\n", config)
        self.assertNotIn("github", config)

    def test_install_forge_with_byop_reference(self):
        write_file(
            self.consumer,
            ".agents/references/bitbucket.reference.md",
            "# Bitbucket reference\n",
        )
        write_file(
            self.consumer,
            ".agents/context/forge.md",
            "# Forge profile\n\n"
            "reference: .agents/references/bitbucket.reference.md\n",
        )
        result = self.run_installer(bundles=("forge",))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        forge_skill = (
            self.consumer / ".agents" / "skills" / "forge-skill" / "SKILL.md"
        )
        self.assertEqual(forge_skill.read_text(encoding="utf-8"), FORGE_SKILL)
        config = (self.consumer / ".agents" / "config.yaml").read_text(
            encoding="utf-8"
        )
        self.assertIn("    - forge\n", config)
        self.assertNotIn("github", config)

    def test_install_both_providers_allowed(self):
        result = self.run_installer(bundles=("github", "gitlab"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("include forge (dependency)", result.stdout)
        config = (self.consumer / ".agents" / "config.yaml").read_text(
            encoding="utf-8"
        )
        self.assertIn("    - forge\n    - github\n    - gitlab\n", config)

    def test_missing_consumer_config_is_refused(self):
        (self.consumer / ".agents" / "config.yaml").unlink()
        result = self.run_installer()
        self.assertEqual(result.returncode, 1)
        self.assertIn("run the core sync first", result.stderr)

    def test_url_upstream_is_cloned_automatically(self):
        # A file:// URL is not a local directory, so the helper must clone
        # it into a temporary directory itself. The verbatim upstream path
        # is passed nowhere; only the recorded config names it.
        self.consumer_config(upstream=f"file://{self.upstream}")
        result = self.run_installer(extra=("--dry-run",))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("dry-run:", result.stdout)

    def test_missing_recorded_upstream_is_refused(self):
        self.consumer_config(upstream="")
        result = self.run_installer()
        self.assertEqual(result.returncode, 1)
        self.assertIn("pass --upstream", result.stderr)
        self.assertFalse((self.consumer / ".agents" / "skills").exists())

@unittest.skipUnless(shutil.which("git"), "git is required for remover tests")
class RemoveIntegrationTests(unittest.TestCase):
    """Run the remover against fixture upstream and consumer repos."""

    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.base = Path(self._temp.name)
        self.upstream = self.base / "upstream"
        self.consumer = self.base / "consumer"
        self._make_upstream()
        self.consumer.mkdir(parents=True)

    def run_git(self, repo: Path, *args: str) -> str:
        result = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            self.fail(f"git {' '.join(args)} failed: {result.stderr}")
        return result.stdout

    def _make_upstream(self) -> None:
        init = subprocess.run(
            ["git", "init", "--quiet", "--initial-branch=main", str(self.upstream)],
            capture_output=True,
            text=True,
            check=False,
        )
        if init.returncode != 0:
            self.fail(f"git init failed: {init.stderr}")
        write_file(self.upstream, "optional/README.md", MANIFEST)
        write_file(self.upstream, "agents/references/topic.reference.md", CORE_REF)
        for bundle, files in BUNDLE_FILES.items():
            write_file(
                self.upstream, f"optional/{bundle}/README.md", f"# {bundle}\n"
            )
            for relative, content in files.items():
                write_file(self.upstream, f"optional/{bundle}/{relative}", content)
        self.run_git(self.upstream, "add", "--all")
        self.run_git(
            self.upstream,
            "-c", "user.name=Remover Tests",
            "-c", "user.email=remover-tests@example.com",
            "commit", "--quiet", "--message", "Fixture upstream",
        )
        self.commit = self.run_git(self.upstream, "rev-parse", "HEAD").strip()
        self.optional_tree = self.run_git(
            self.upstream, "rev-parse", "HEAD:optional"
        ).strip()

    def record_bundles(self, bundles: list[str]) -> str:
        """Install bundle files into the consumer and record them."""
        for bundle in bundles:
            for relative, content in BUNDLE_FILES[bundle].items():
                write_file(self.consumer, f".agents/{relative}", content)
        # A core file that no bundle may delete.
        write_file(self.consumer, ".agents/references/topic.reference.md", CORE_REF)
        body = (
            "agents:\n"
            f"  upstream: {self.upstream}\n"
            f"  commit: {self.commit}\n"
            "optional:\n"
            "  bundles:\n"
            + "".join(f"    - {name}\n" for name in sorted(bundles))
            + f"  tree: {self.optional_tree}\n"
        )
        write_file(self.consumer, ".agents/config.yaml", body)
        return body

    def run_remover(self, *bundles: str, dry_run: bool = False) -> subprocess.CompletedProcess:
        args = [
            sys.executable,
            str(SCRIPT_PATH), "remove",
            "--target",
            str(self.consumer),
        ]
        for bundle in bundles:
            args += ["--bundle", bundle]
        if dry_run:
            args.append("--dry-run")
        return subprocess.run(
            args, capture_output=True, text=True, check=False
        )

    def installed(self, relative: str) -> Path:
        return self.consumer / ".agents" / relative

    def read_config(self) -> str:
        return (self.consumer / ".agents" / "config.yaml").read_text(encoding="utf-8")

    def test_dry_run_removes_nothing(self):
        before = self.record_bundles(["demo"])
        result = self.run_remover("demo", dry_run=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("dry-run:", result.stdout)
        self.assertTrue(self.installed("skills/demo-skill/SKILL.md").is_file())
        self.assertEqual(self.read_config(), before)

    def test_remove_one_bundle_keeps_other_and_shared_files(self):
        self.record_bundles(["demo", "other"])
        result = self.run_remover("demo")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(self.installed("skills/demo-skill/SKILL.md").exists())
        self.assertFalse((self.consumer / ".agents" / "skills" / "demo-skill").exists())
        # The other bundle and the shared path stay.
        self.assertTrue(self.installed("skills/other-skill/SKILL.md").is_file())
        self.assertTrue(self.installed("references/shared.reference.md").is_file())
        self.assertTrue(self.installed("references/topic.reference.md").is_file())
        config = self.read_config()
        self.assertIn("    - other\n", config)
        self.assertNotIn("- demo", config)
        self.assertIn(f"  tree: {self.optional_tree}\n", config)

    def test_remove_last_bundle_drops_optional_block(self):
        self.record_bundles(["demo"])
        result = self.run_remover("demo")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(self.installed("skills/demo-skill/SKILL.md").exists())
        self.assertFalse(self.installed("references/shared.reference.md").exists())
        config = self.read_config()
        self.assertNotIn("optional:", config)
        self.assertIn("agents:", config)
        self.assertTrue(self.installed("references/topic.reference.md").is_file())

    def test_differing_file_is_refused_without_writing(self):
        self.record_bundles(["demo"])
        diverged = self.installed("skills/demo-skill/SKILL.md")
        diverged.write_text("local divergence\n", encoding="utf-8", newline="\n")
        before = self.read_config()
        result = self.run_remover("demo")
        self.assertEqual(result.returncode, 1)
        self.assertIn("differ from the recorded bundle content", result.stderr)
        self.assertEqual(diverged.read_text(encoding="utf-8"), "local divergence\n")
        self.assertTrue(self.installed("references/shared.reference.md").is_file())
        self.assertEqual(self.read_config(), before)

    def test_absent_file_is_skipped(self):
        self.record_bundles(["demo"])
        self.installed("skills/demo-skill/SKILL.md").unlink()
        result = self.run_remover("demo")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("absent .agents/skills/demo-skill/SKILL.md", result.stdout)
        self.assertNotIn("optional:", self.read_config())

    def test_not_recorded_bundle_is_refused(self):
        self.record_bundles(["demo"])
        result = self.run_remover("jira")
        self.assertEqual(result.returncode, 1)
        self.assertIn("not recorded", result.stderr)
        self.assertTrue(self.installed("skills/demo-skill/SKILL.md").is_file())

    def test_dependency_refusal_keeps_everything(self):
        self.record_bundles(["forge", "github"])
        result = self.run_remover("forge")
        self.assertEqual(result.returncode, 1)
        self.assertIn("github depends on forge", result.stderr)
        self.assertTrue(self.installed("skills/forge-skill/SKILL.md").is_file())
        self.assertTrue(self.installed("references/github.reference.md").is_file())
        self.assertIn("- forge", self.read_config())

    def test_remove_provider_with_byop_reference_allowed(self):
        self.record_bundles(["forge", "github"])
        write_file(
            self.consumer,
            ".agents/references/bitbucket.reference.md",
            "# Bitbucket reference\n",
        )
        write_file(
            self.consumer,
            ".agents/context/forge.md",
            "# Forge profile\n\n"
            "reference: .agents/references/bitbucket.reference.md\n",
        )
        result = self.run_remover("github")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(self.installed("references/github.reference.md").exists())
        self.assertTrue(self.installed("skills/forge-skill/SKILL.md").is_file())
        self.assertIn("    - forge\n", self.read_config())

    def test_remove_provider_then_forge_sequentially(self):
        self.record_bundles(["forge", "github"])
        # Forge alone is valid: removing the provider needs no replacement.
        removed = self.run_remover("github")
        self.assertEqual(removed.returncode, 0, removed.stdout + removed.stderr)
        self.assertFalse(self.installed("references/github.reference.md").exists())
        self.assertTrue(self.installed("skills/forge-skill/SKILL.md").is_file())
        self.assertIn("    - forge\n", self.read_config())

        removed = self.run_remover("forge")
        self.assertEqual(removed.returncode, 0, removed.stdout + removed.stderr)
        self.assertFalse(self.installed("skills/forge-skill/SKILL.md").exists())
        self.assertNotIn("optional:", self.read_config())

if __name__ == "__main__":
    unittest.main()
