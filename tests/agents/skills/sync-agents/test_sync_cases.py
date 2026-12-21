#!/usr/bin/env python3
"""Reproducible fixture tests for the ``sync-agents`` classification table.

These tests replace the uncommitted harness recorded in
``docs/sync-cases.md``. Each test builds real scratch git repositories
inside a temporary directory, runs the same git commands the
``sync-agents`` skill prescribes, and asserts the result. Nothing is
written outside the temporary directory.

Run with either command from the repository root:

    python3 tests/agents/skills/sync-agents/test_sync_cases.py
    python3 -m unittest discover --start-directory tests --pattern "test_*.py"

Standard library only. This file is repository-only test code; it does
not ship in the ``agents/`` payload. See ``sync_classify.py`` for the
placement rationale (ADR 0012, one shipped validator; the non-goals
defer a CLI).
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sync_classify import (  # noqa: E402
    check_merged_file,
    classify_bundle,
    classify_one,
    classify_tree,
    detect_renames,
    is_ambiguous,
    list_tree,
    load_config,
    resolve_base_tree,
    show_blob,
    try_three_way_merge,
)

GIT_ENV = {
    "GIT_AUTHOR_NAME": "Sync Fixture",
    "GIT_AUTHOR_EMAIL": "sync-fixture@example.invalid",
    "GIT_COMMITTER_NAME": "Sync Fixture",
    "GIT_COMMITTER_EMAIL": "sync-fixture@example.invalid",
    "GIT_AUTHOR_DATE": "2005-04-07T22:13:13 +0000",
    "GIT_COMMITTER_DATE": "2005-04-07T22:13:13 +0000",
}

EXCLUDE = frozenset({"rules/excluded.rule.md"})

SKILL_BASE = "".join(f"skill line {index:02d}\n" for index in range(1, 21))
SKILL_LOCAL = SKILL_BASE.replace("skill line 02\n", "skill line 02 local\n")
SKILL_HEAD = SKILL_BASE.replace("skill line 19\n", "skill line 19 upstream\n")
SKILL_MERGED = SKILL_LOCAL.replace(
    "skill line 19\n", "skill line 19 upstream\n"
)

BASE_FILES: dict[str, str] = {
    "AGENTS.md": "root v1\n",
    "rules/unchanged.rule.md": "unchanged\n",
    "rules/clean-merge.rule.md": "alpha\ncommon\nomega\n",
    "rules/conflict-merge.rule.md": "line1\nshared\nline3\n",
    "rules/removed.rule.md": "removed upstream\n",
    "rules/local-deleted.rule.md": "base text\nshared tail\n",
    "rules/excluded.rule.md": "excluded base\n",
    "rules/keep-local.rule.md": "keep base\n",
    "rules/upstream-modify.rule.md": "upstream base\n",
    "skills/old-skill/SKILL.md": SKILL_BASE,
}

# Consumer divergence from the base sync, keyed by payload-relative path.
# A value of None deletes the local file; paths absent from BASE_FILES
# are local-only files.
LOCAL_DIVERGENCE: dict[str, str | None] = {
    "rules/clean-merge.rule.md": "alpha local\ncommon\nomega\n",
    "rules/conflict-merge.rule.md": "line1\nshared local\nline3\n",
    "rules/local-deleted.rule.md": None,
    "rules/excluded.rule.md": "excluded local\n",
    "rules/keep-local.rule.md": "keep local\n",
    "rules/collision.rule.md": "collision local\n",
    "rules/consumer-owned.rule.md": "consumer owned\n",
    "skills/old-skill/SKILL.md": SKILL_LOCAL,
}

# Upstream changes from commit A to commit B, keyed by payload-relative
# path. A value of None deletes the upstream file or directory entry.
HEAD_CHANGES: dict[str, str | None] = {
    "rules/created.rule.md": "created upstream\n",
    "rules/collision.rule.md": "collision upstream\n",
    "rules/removed.rule.md": None,
    "rules/local-deleted.rule.md": "upstream rewrite\nshared tail\n",
    "rules/clean-merge.rule.md": "alpha\ncommon\nomega upstream\n",
    "rules/conflict-merge.rule.md": "line1\nshared upstream\nline3\n",
    "rules/excluded.rule.md": "excluded upstream\n",
    "rules/upstream-modify.rule.md": "upstream changed\n",
    "skills/old-skill/SKILL.md": None,
    "skills/new-skill/SKILL.md": SKILL_HEAD,
}


def run_git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, **GIT_ENV}
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        env=env,
        check=False,
    )


def git_text(repo: Path, *args: str) -> str:
    result = run_git(repo, *args)
    if result.returncode != 0:
        raise AssertionError(
            f"git {' '.join(args)} failed: {result.stderr.decode('utf-8', 'replace')}"
        )
    return result.stdout.decode("utf-8").strip()


def init_repo(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        ["git", "init", "--quiet", "--initial-branch=main", str(path)],
        capture_output=True,
        env={**os.environ, **GIT_ENV},
        check=False,
    )
    if result.returncode != 0:
        raise AssertionError(result.stderr.decode("utf-8", "replace"))
    return path


def write_payload(repo: Path, relative: str, text: str) -> None:
    target = repo / "agents" / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")


def commit_all(repo: Path, message: str) -> str:
    if run_git(repo, "add", "--all").returncode != 0:
        raise AssertionError("git add --all failed")
    result = run_git(repo, "commit", "--quiet", "--message", message, "--allow-empty")
    if result.returncode != 0:
        raise AssertionError(result.stderr.decode("utf-8", "replace"))
    return git_text(repo, "rev-parse", "HEAD")


def local_target(consumer: Path, relative: str) -> Path:
    if relative == "AGENTS.md":
        return consumer / "AGENTS.md"
    return consumer / ".agents" / relative


def write_local(consumer: Path, relative: str, text: str) -> None:
    target = local_target(consumer, relative)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")


class ClassifyOneTableTest(unittest.TestCase):
    """Every row of the Step 4 table, as a pure function."""

    def test_repository_owned(self) -> None:
        self.assertEqual(
            classify_one(False, False, None, None, b"local\n"),
            "ignore-repository-owned",
        )

    def test_create(self) -> None:
        self.assertEqual(
            classify_one(False, True, None, b"head\n", None), "create"
        )

    def test_new_file_already_equal(self) -> None:
        self.assertEqual(
            classify_one(False, True, None, b"same\n", b"same\n"), "no-write"
        )

    def test_collision(self) -> None:
        self.assertEqual(
            classify_one(False, True, None, b"head\n", b"local\n"),
            "ask-collision",
        )

    def test_removed_upstream_and_locally(self) -> None:
        self.assertEqual(
            classify_one(True, False, b"base\n", None, None), "nothing-to-do"
        )

    def test_upstream_removal_with_local_file(self) -> None:
        self.assertEqual(
            classify_one(True, False, b"base\n", None, b"base\n"),
            "ask-delete-or-exclude",
        )

    def test_local_deletion_with_upstream_file(self) -> None:
        self.assertEqual(
            classify_one(True, True, b"base\n", b"head\n", None),
            "ask-restore-or-exclude",
        )

    def test_unchanged_both_sides(self) -> None:
        self.assertEqual(
            classify_one(True, True, b"base\n", b"base\n", b"base\n"), "no-op"
        )

    def test_upstream_only_change(self) -> None:
        self.assertEqual(
            classify_one(True, True, b"base\n", b"head\n", b"base\n"),
            "write-payload",
        )

    def test_local_only_change(self) -> None:
        self.assertEqual(
            classify_one(True, True, b"base\n", b"base\n", b"local\n"),
            "keep-local",
        )

    def test_both_changed_is_three_way_merge(self) -> None:
        self.assertEqual(
            classify_one(True, True, b"base\n", b"head\n", b"local\n"),
            "three-way-merge",
        )


class SyncFixtureTest(unittest.TestCase):
    """The docs/sync-cases.md scenarios against real scratch repositories."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)

        # Upstream commit A.
        self.upstream = init_repo(root / "upstream")
        for relative, text in BASE_FILES.items():
            write_payload(self.upstream, relative, text)
        self.commit_a = commit_all(self.upstream, "payload A")
        self.tree_a = git_text(self.upstream, "rev-parse", "HEAD:agents")

        # Upstream commit B.
        for relative, text in HEAD_CHANGES.items():
            target = self.upstream / "agents" / relative
            if text is None:
                target.unlink()
            else:
                write_payload(self.upstream, relative, text)
        self.commit_b = commit_all(self.upstream, "payload B")
        self.tree_b = git_text(self.upstream, "rev-parse", "HEAD:agents")

        # Consumer synced from A, then diverged locally.
        self.consumer = init_repo(root / "consumer")
        for relative, text in BASE_FILES.items():
            write_local(self.consumer, relative, text)
        for relative, text in LOCAL_DIVERGENCE.items():
            target = local_target(self.consumer, relative)
            if text is None:
                target.unlink()
            else:
                write_local(self.consumer, relative, text)
        commit_all(self.consumer, "consumer base")

        self.classified = {
            item.path: item
            for item in classify_tree(
                self.upstream,
                self.tree_a,
                self.tree_b,
                self.consumer,
                exclude=EXCLUDE,
            )
        }

    def action(self, path: str) -> str:
        self.assertIn(path, self.classified, f"{path} was not classified")
        return self.classified[path].action

    def test_create(self) -> None:
        self.assertEqual(self.action("rules/created.rule.md"), "create")

    def test_collision_asks(self) -> None:
        item = self.classified["rules/collision.rule.md"]
        self.assertEqual(item.action, "ask-collision")
        self.assertTrue(is_ambiguous(item))

    def test_upstream_removal_asks(self) -> None:
        self.assertEqual(
            self.action("rules/removed.rule.md"), "ask-delete-or-exclude"
        )

    def test_local_deletion_asks(self) -> None:
        self.assertEqual(
            self.action("rules/local-deleted.rule.md"),
            "ask-restore-or-exclude",
        )

    def test_unchanged_is_noop_twice(self) -> None:
        # The recorded case ran the unchanged check twice. Classification
        # is read-only, so both runs must agree and change nothing.
        before = local_target(
            self.consumer, "rules/unchanged.rule.md"
        ).read_bytes()
        first = self.action("rules/unchanged.rule.md")
        again = {
            item.path: item.action
            for item in classify_tree(
                self.upstream,
                self.tree_a,
                self.tree_b,
                self.consumer,
                exclude=EXCLUDE,
            )
        }
        self.assertEqual(first, "no-op")
        self.assertEqual(again["rules/unchanged.rule.md"], "no-op")
        self.assertEqual(
            before,
            local_target(self.consumer, "rules/unchanged.rule.md").read_bytes(),
        )

    def test_upstream_only_change_writes_payload(self) -> None:
        self.assertEqual(
            self.action("rules/upstream-modify.rule.md"), "write-payload"
        )
        self.assertEqual(
            self.action("AGENTS.md"), "no-op"
        )

    def test_local_only_change_keeps_local(self) -> None:
        self.assertEqual(self.action("rules/keep-local.rule.md"), "keep-local")

    def test_repository_owned_file_is_ignored(self) -> None:
        self.assertEqual(
            self.action("rules/consumer-owned.rule.md"),
            "ignore-repository-owned",
        )

    def test_excluded_path_is_never_reported(self) -> None:
        self.assertNotIn("rules/excluded.rule.md", self.classified)
        target = local_target(self.consumer, "rules/excluded.rule.md")
        self.assertEqual(target.read_text(encoding="utf-8"), "excluded local\n")

    def test_clean_merge_combines_both_edits(self) -> None:
        self.assertEqual(
            self.action("rules/clean-merge.rule.md"), "three-way-merge"
        )
        base = show_blob(self.upstream, self.tree_a, "rules/clean-merge.rule.md")
        theirs = show_blob(
            self.upstream, self.tree_b, "rules/clean-merge.rule.md"
        )
        local = local_target(
            self.consumer, "rules/clean-merge.rule.md"
        ).read_bytes()
        assert base is not None and theirs is not None
        clean, merged = try_three_way_merge(base, local, theirs)
        self.assertTrue(clean)
        self.assertEqual(merged, b"alpha local\ncommon\nomega upstream\n")
        # Step 7: move the scratch copy over only on a clean merge.
        local_target(self.consumer, "rules/clean-merge.rule.md").write_bytes(
            merged
        )
        self.assertEqual(
            local_target(self.consumer, "rules/clean-merge.rule.md").read_bytes(),
            b"alpha local\ncommon\nomega upstream\n",
        )

    def test_conflicting_merge_leaves_local_byte_identical(self) -> None:
        self.assertEqual(
            self.action("rules/conflict-merge.rule.md"), "three-way-merge"
        )
        base = show_blob(
            self.upstream, self.tree_a, "rules/conflict-merge.rule.md"
        )
        theirs = show_blob(
            self.upstream, self.tree_b, "rules/conflict-merge.rule.md"
        )
        target = local_target(self.consumer, "rules/conflict-merge.rule.md")
        before = target.read_bytes()
        assert base is not None and theirs is not None
        clean, scratch = try_three_way_merge(base, before, theirs)
        self.assertFalse(clean)
        self.assertIn(b"<<<<<<<", scratch)
        # Step 7: a non-zero exit means stop without writing.
        if clean:  # pragma: no cover - guards the prescribed procedure
            target.write_bytes(scratch)
        self.assertEqual(target.read_bytes(), before)
        self.assertNotIn(b"<<<<<<<", target.read_bytes())

    def test_rename_detected_moved_and_merged_clean(self) -> None:
        renames = detect_renames(self.upstream, self.tree_a, self.tree_b)
        self.assertIn(
            ("skills/old-skill/SKILL.md", "skills/new-skill/SKILL.md"), renames
        )
        # One decision at the destination; the source is not a delete.
        item = self.classified["skills/new-skill/SKILL.md"]
        self.assertEqual(item.action, "rename")
        self.assertEqual(item.detail, "renamed from skills/old-skill/SKILL.md")
        self.assertNotIn("skills/old-skill/SKILL.md", self.classified)

        base = show_blob(
            self.upstream, self.tree_a, "skills/old-skill/SKILL.md"
        )
        theirs = show_blob(
            self.upstream, self.tree_b, "skills/new-skill/SKILL.md"
        )
        old_local = local_target(self.consumer, "skills/old-skill/SKILL.md")
        new_local = local_target(self.consumer, "skills/new-skill/SKILL.md")
        assert base is not None and theirs is not None
        clean, merged = try_three_way_merge(
            base, old_local.read_bytes(), theirs
        )
        self.assertTrue(clean)
        self.assertEqual(merged.decode("utf-8"), SKILL_MERGED)

        # Step 5: move, write the merged scratch, remove the empty
        # source directory with rmdir only (never a recursive removal).
        new_local.parent.mkdir(parents=True, exist_ok=True)
        new_local.write_bytes(merged)
        old_local.unlink()
        try:
            old_local.parent.rmdir()
        except OSError:
            pass
        self.assertFalse(old_local.exists())
        self.assertFalse(old_local.parent.exists())
        self.assertEqual(new_local.read_text(encoding="utf-8"), SKILL_MERGED)

    def test_first_run_has_no_base(self) -> None:
        first_run = {
            item.path: item.action
            for item in classify_tree(
                self.upstream, None, self.tree_b, self.consumer, exclude=EXCLUDE
            )
        }
        self.assertEqual(first_run["rules/created.rule.md"], "create")
        self.assertEqual(first_run["rules/collision.rule.md"], "ask-collision")
        self.assertEqual(
            first_run["rules/consumer-owned.rule.md"], "ignore-repository-owned"
        )
        # With no base, a local file upstream no longer has is simply
        # repository-owned: B and H are both false on a first run.
        self.assertEqual(
            first_run["rules/removed.rule.md"], "ignore-repository-owned"
        )
        self.assertNotIn("rules/excluded.rule.md", first_run)


class BaseResolutionTest(unittest.TestCase):
    """Step 2 base resolution, including the recorded-commit-missing case."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        self.upstream = init_repo(root / "upstream")
        write_payload(self.upstream, "rules/one.rule.md", "one\n")
        self.commit_a = commit_all(self.upstream, "payload A")
        self.tree_a = git_text(self.upstream, "rev-parse", "HEAD:agents")
        write_payload(self.upstream, "rules/one.rule.md", "one changed\n")
        self.commit_b = commit_all(self.upstream, "payload B")
        self.tree_b = git_text(self.upstream, "rev-parse", "HEAD:agents")

    def test_commit_preferred_when_it_names_recorded_tree(self) -> None:
        base, source = resolve_base_tree(
            self.upstream, self.commit_a, self.tree_a
        )
        self.assertEqual((base, source), (self.tree_a, "commit"))

    def test_tree_fallback_when_recorded_commit_missing(self) -> None:
        # Replay the payload tree onto a new base commit, as a rebase
        # merge would. A fresh repository holds only the replayed
        # history: the recorded commit object is absent, the recorded
        # tree object is present.
        replay_root = Path(self._tmp.name) / "replayed"
        replay = init_repo(replay_root)
        (replay / "README.md").write_text("different base\n", encoding="utf-8", newline="\n")
        # Build a commit whose agents/ subtree is exactly tree A by
        # writing commit A content into the replay repository.
        for relative in list_tree(self.upstream, self.tree_a):
            content = show_blob(self.upstream, self.tree_a, relative)
            assert content is not None
            target = replay / "agents" / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        commit_all(replay, "replayed A on a new base")
        replayed_tree = git_text(replay, "rev-parse", "HEAD:agents")
        self.assertEqual(replayed_tree, self.tree_a)

        missing_by_git = run_git(
            replay, "cat-file", "-e", f"{self.commit_a}^{{commit}}"
        )
        self.assertNotEqual(missing_by_git.returncode, 0)
        kind = git_text(replay, "cat-file", "-t", self.tree_a)
        self.assertEqual(kind, "tree")

        base, source = resolve_base_tree(replay, self.commit_a, self.tree_a)
        self.assertEqual((base, source), (self.tree_a, "tree"))

        # The payload at the resolved base compares unchanged.
        self.assertEqual(list_tree(replay, base), {"rules/one.rule.md"})
        self.assertEqual(
            show_blob(replay, base, "rules/one.rule.md"), b"one\n"
        )

    def test_tree_fallback_when_commit_names_other_tree(self) -> None:
        base, source = resolve_base_tree(
            self.upstream, self.commit_b, self.tree_a
        )
        self.assertEqual((base, source), (self.tree_a, "tree"))

    def test_no_usable_base(self) -> None:
        base, source = resolve_base_tree(
            self.upstream, "0" * 40, "1" * 40
        )
        self.assertEqual((base, source), (None, "none"))

    def test_invalid_sha_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            resolve_base_tree(self.upstream, "not-a-sha", self.tree_a)


class ConfigLoadingTest(unittest.TestCase):
    """Step 1 config loading, reusing the shipped YAML subset parser."""

    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name)
        (self.root / ".agents").mkdir()

    def write_config(self, body: str) -> None:
        (self.root / ".agents" / "config.yaml").write_text(body, encoding="utf-8", newline="\n")

    def test_missing_config_yields_defaults(self) -> None:
        config = load_config(self.root)
        self.assertIsNone(config.commit)
        self.assertIsNone(config.tree)
        self.assertEqual(config.exclude, frozenset())
        self.assertEqual(config.optional_bundles, ())
        self.assertIsNone(config.optional_tree)

    def test_reads_exclude_and_sorts_bundles(self) -> None:
        commit, tree, optional_tree = "a" * 40, "b" * 40, "c" * 40
        self.write_config(
            "agents:\n"
            "  upstream: https://example.invalid/agents\n"
            f"  commit: {commit}\n"
            f"  tree: {tree}\n"
            "  exclude:\n"
            "    - rules/second.rule.md\n"
            "    - rules/first.rule.md\n"
            "optional:\n"
            "  bundles:\n"
            "    - github\n"
            "    - forge\n"
            f"  tree: {optional_tree}\n"
        )
        config = load_config(self.root)
        self.assertEqual(config.commit, commit)
        self.assertEqual(config.tree, tree)
        self.assertEqual(
            config.exclude,
            frozenset({"rules/first.rule.md", "rules/second.rule.md"}),
        )
        self.assertEqual(config.optional_bundles, ("forge", "github"))
        self.assertEqual(config.optional_tree, optional_tree)

    def test_empty_optional_section(self) -> None:
        self.write_config(
            "agents:\n"
            "  upstream: https://example.invalid/agents\n"
            f"  commit: {'a' * 40}\n"
            f"  tree: {'b' * 40}\n"
            "optional:\n"
            "  bundles: []\n"
        )
        config = load_config(self.root)
        self.assertEqual(config.optional_bundles, ())
        self.assertIsNone(config.optional_tree)


class BundleClassificationTest(unittest.TestCase):
    """Step 4/5 for one recorded optional bundle."""

    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name)
        self.upstream = init_repo(self.root / "upstream")
        self.consumer = self.root / "consumer"
        (self.consumer / ".agents").mkdir(parents=True)
        self.bundle = "demo"
        self.write_bundle(
            "skills/old-skill/SKILL.md", "line 1\nline 2\nline 3\nline 4\n"
        )
        self.write_bundle("skills/unchanged/SKILL.md", "unchanged\n")
        self.write_bundle("skills/excluded/SKILL.md", "excluded base\n")
        self.write_bundle("README.md", "# Demo bundle\n")
        write_payload(self.upstream, "rules/core.rule.md", "core\n")
        commit_all(self.upstream, "base")
        self.base_optional = git_text(self.upstream, "rev-parse", "HEAD:optional")

    def write_bundle(self, relative: str, text: str) -> None:
        path = self.upstream / "optional" / self.bundle / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    def remove_bundle(self, relative: str) -> None:
        (self.upstream / "optional" / self.bundle / relative).unlink()

    def advance(self) -> str:
        commit_all(self.upstream, "head")
        return git_text(self.upstream, "rev-parse", "HEAD:optional")

    def actions(self, exclude=frozenset()) -> dict[str, str]:
        head = self.advance()
        results = classify_bundle(
            self.upstream,
            self.base_optional,
            head,
            self.bundle,
            self.consumer,
            exclude,
        )
        return {item.path: item.action for item in results}

    def test_create_collision_and_no_write(self) -> None:
        self.write_bundle("skills/created/SKILL.md", "created\n")
        self.write_bundle("skills/collision/SKILL.md", "upstream\n")
        self.write_bundle("skills/equal/SKILL.md", "same\n")
        write_local(self.consumer, "skills/collision/SKILL.md", "local\n")
        write_local(self.consumer, "skills/equal/SKILL.md", "same\n")
        actions = self.actions()
        self.assertEqual(actions["skills/created/SKILL.md"], "create")
        self.assertEqual(actions["skills/collision/SKILL.md"], "ask-collision")
        self.assertEqual(actions["skills/equal/SKILL.md"], "no-write")

    def test_unchanged_bundle_file_is_noop(self) -> None:
        write_local(self.consumer, "skills/unchanged/SKILL.md", "unchanged\n")
        actions = self.actions()
        self.assertEqual(actions["skills/unchanged/SKILL.md"], "no-op")

    def test_bundle_readme_is_skipped(self) -> None:
        self.write_bundle("README.md", "# Demo bundle updated\n")
        actions = self.actions()
        self.assertNotIn("README.md", actions)

    def test_exclude_is_bundle_relative(self) -> None:
        self.write_bundle("skills/excluded/SKILL.md", "excluded head\n")
        actions = self.actions(exclude=frozenset({"skills/excluded/SKILL.md"}))
        self.assertNotIn("skills/excluded/SKILL.md", actions)

    def test_rename_inside_bundle_folds_to_one_decision(self) -> None:
        self.remove_bundle("skills/old-skill/SKILL.md")
        self.write_bundle(
            "skills/new-skill/SKILL.md", "line 1\nline 2\nline 3\nline 4 changed\n"
        )
        write_local(
            self.consumer, "skills/old-skill/SKILL.md", "line 1\nline 2\nline 3\nline 4\n"
        )
        actions = self.actions()
        self.assertEqual(actions["skills/new-skill/SKILL.md"], "rename")
        self.assertNotIn("skills/old-skill/SKILL.md", actions)

    def test_local_modification_is_three_way_merge(self) -> None:
        self.write_bundle("skills/unchanged/SKILL.md", "unchanged upstream\n")
        write_local(self.consumer, "skills/unchanged/SKILL.md", "unchanged local\n")
        actions = self.actions()
        self.assertEqual(actions["skills/unchanged/SKILL.md"], "three-way-merge")


class MergedFileCheckTest(unittest.TestCase):
    """The heuristic Step 8 completeness checks."""

    LOCAL = "# Title\n\nintro\n\n## Keep\n\nlocal only\n\n## Tail\n"
    PAYLOAD = "# Title\n\nintro\n\n## Keep\n\npayload only\n\n## Tail\n"
    SCRATCH = (
        "# Title\n\nintro\n\n## Keep\n\n"
        "<<<<<<< scratch\nlocal only\n||||||| base\nbase\n=======\npayload only\n>>>>>>> theirs\n"
        "\n## Tail\n"
    )

    def test_good_resolution_has_no_findings(self) -> None:
        resolved = "# Title\n\nintro\n\n## Keep\n\nlocal only\npayload only\n\n## Tail\n"
        self.assertEqual(
            check_merged_file(
                resolved, self.SCRATCH, self.LOCAL, self.PAYLOAD
            ),
            [],
        )

    def test_change_outside_hunk_is_reported(self) -> None:
        resolved = (
            "# Title\n\nintro changed\n\n## Keep\n\n"
            "local only\npayload only\n\n## Tail\n"
        )
        findings = check_merged_file(
            resolved, self.SCRATCH, self.LOCAL, self.PAYLOAD
        )
        self.assertIn("text outside a conflict hunk changed", findings)

    def test_missing_heading_is_reported(self) -> None:
        resolved = "# Title\n\nintro\n\nlocal only\npayload only\n\n## Tail\n"
        findings = check_merged_file(
            resolved, self.SCRATCH, self.LOCAL, self.PAYLOAD
        )
        self.assertTrue(any("missing heading: ## Keep" in f for f in findings), findings)

    def test_allowed_missing_heading_is_suppressed(self) -> None:
        resolved = "# Title\n\nintro\n\nlocal only\npayload only\n\n## Tail\n"
        findings = check_merged_file(
            resolved,
            self.SCRATCH,
            self.LOCAL,
            self.PAYLOAD,
            allowed_missing_headings=frozenset({"## Keep"}),
        )
        self.assertFalse(any("## Keep" in f for f in findings), findings)

    def test_missing_final_section_is_reported(self) -> None:
        resolved = "# Title\n\nintro\n\n## Keep\n\nlocal only\npayload only\n"
        findings = check_merged_file(
            resolved, self.SCRATCH, self.LOCAL, self.PAYLOAD
        )
        self.assertTrue(any("missing final section: ## Tail" in f for f in findings), findings)

    def test_sharp_line_drop_is_reported(self) -> None:
        resolved = "# Title\n"
        findings = check_merged_file(
            resolved, self.SCRATCH, self.LOCAL, self.PAYLOAD
        )
        self.assertTrue(any("line count dropped sharply" in f for f in findings), findings)

    def test_no_hunk_requires_identical_output(self) -> None:
        findings = check_merged_file(
            "changed\n", "unchanged\n", "unchanged\n", "unchanged\n"
        )
        self.assertIn(
            "no conflict hunk, but the resolved file differs from the merge output",
            findings,
        )

    def test_unterminated_hunk_is_reported(self) -> None:
        findings = check_merged_file(
            "resolved\n", "<<<<<<< scratch\nlocal\n", "local\n", "payload\n"
        )
        self.assertIn("scratch output has an unterminated conflict hunk", findings)


if __name__ == "__main__":
    unittest.main(verbosity=2)
