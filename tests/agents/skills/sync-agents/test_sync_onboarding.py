#!/usr/bin/env python3
"""Fixture tests for the deterministic onboarding rules.

These tests cover the rules that the ``sync-agents`` skill applies before
it writes a file: origin parsing, provider detection, bundle selection,
the in-sync check, and the dedicated branch name.

Run with either command from the repository root:

    python3 tests/agents/skills/sync-agents/test_sync_onboarding.py
    python3 -m unittest discover --start-directory tests --pattern "test_*.py"

Standard library only. This file is repository-only test code; it does
not ship in the ``agents/`` payload.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sync_onboarding import (  # noqa: E402
    Origin,
    detect_provider,
    parse_origin_url,
    provider_needs_user,
    select_bundles,
    sync_branch,
    sync_state,
)

PAYLOAD_A = "a" * 40
PAYLOAD_B = "b" * 40
OPTIONAL_A = "c" * 40
OPTIONAL_B = "d" * 40

ALL_BUNDLES = frozenset({"forge", "issues", "github", "gitlab", "jira", "database"})


class ParseOriginUrlTest(unittest.TestCase):
    def test_https_url(self) -> None:
        origin = parse_origin_url("https://github.com/Owner/Repo.git")
        self.assertEqual(origin, Origin("github.com", "Owner/Repo"))

    def test_https_url_without_git_suffix(self) -> None:
        origin = parse_origin_url("https://gitlab.com/group/project")
        self.assertEqual(origin, Origin("gitlab.com", "group/project"))

    def test_scp_like_url(self) -> None:
        origin = parse_origin_url("git@bitbucket.org:team/repo.git")
        self.assertEqual(origin, Origin("bitbucket.org", "team/repo"))

    def test_ssh_url(self) -> None:
        origin = parse_origin_url("ssh://git@example.com:2222/group/repo.git")
        self.assertEqual(origin, Origin("example.com", "group/repo"))

    def test_host_is_lowercase(self) -> None:
        origin = parse_origin_url("https://GitHub.COM/Owner/Repo.git")
        self.assertEqual(origin.host, "github.com")

    def test_local_path_has_no_host(self) -> None:
        self.assertEqual(parse_origin_url("/srv/git/repo.git"), Origin(None, "srv/git/repo"))
        self.assertEqual(parse_origin_url("../repo"), Origin(None, "../repo"))

    def test_windows_drive_is_not_a_host(self) -> None:
        self.assertIsNone(parse_origin_url(r"C:\repos\project").host)

    def test_file_url_has_no_host(self) -> None:
        self.assertIsNone(parse_origin_url("file:///srv/git/repo.git").host)


class DetectProviderTest(unittest.TestCase):
    def provider(self, url: str) -> str | None:
        return detect_provider(parse_origin_url(url))

    def test_known_hosts(self) -> None:
        self.assertEqual(self.provider("https://github.com/o/r"), "github")
        self.assertEqual(self.provider("https://gitlab.com/o/r"), "gitlab")
        self.assertEqual(self.provider("https://bitbucket.org/o/r"), "bitbucket")

    def test_known_host_is_case_insensitive(self) -> None:
        self.assertEqual(self.provider("https://GitHub.com/o/r"), "github")

    def test_self_hosted_host_contains_provider_name(self) -> None:
        self.assertEqual(self.provider("https://github.example.com/o/r"), "github")
        self.assertEqual(self.provider("https://gitlab.internal/o/r"), "gitlab")

    def test_unmatched_host_needs_user(self) -> None:
        origin = parse_origin_url("https://code.example.com/o/r")
        self.assertIsNone(detect_provider(origin))
        self.assertTrue(provider_needs_user(origin))

    def test_no_host_does_not_need_user(self) -> None:
        origin = parse_origin_url("../repo")
        self.assertIsNone(detect_provider(origin))
        self.assertFalse(provider_needs_user(origin))


class SelectBundlesTest(unittest.TestCase):
    def test_git_target_with_provider_bundle(self) -> None:
        self.assertEqual(
            select_bundles("github", ALL_BUNDLES), ["forge", "github"]
        )

    def test_git_target_without_provider_bundle(self) -> None:
        self.assertEqual(select_bundles("bitbucket", ALL_BUNDLES), ["forge"])

    def test_git_target_without_origin(self) -> None:
        self.assertEqual(select_bundles(None, ALL_BUNDLES), ["forge"])

    def test_non_git_target_selects_nothing(self) -> None:
        self.assertEqual(select_bundles("github", ALL_BUNDLES, is_git=False), [])


class SyncBranchTest(unittest.TestCase):
    def test_without_issue(self) -> None:
        self.assertEqual(sync_branch(), "chore/sync-agents")

    def test_with_issue(self) -> None:
        self.assertEqual(sync_branch("45"), "chore/45--sync-agents")


class SyncStateTest(unittest.TestCase):
    def state(self, **overrides):
        values = {
            "recorded_payload_tree": PAYLOAD_A,
            "new_payload_tree": PAYLOAD_A,
            "recorded_bundles": ["forge"],
            "selected_bundles": ["forge"],
            "recorded_optional_tree": OPTIONAL_A,
            "bundle_subtrees": {"forge": (OPTIONAL_A, OPTIONAL_A)},
        }
        values.update(overrides)
        return sync_state(**values)

    def test_in_sync(self) -> None:
        result = self.state()
        self.assertTrue(result.in_sync)
        self.assertEqual(result.reasons, ())

    def test_not_onboarded(self) -> None:
        result = self.state(recorded_payload_tree=None)
        self.assertFalse(result.in_sync)
        self.assertIn("not onboarded", result.reasons)

    def test_payload_tree_differs(self) -> None:
        result = self.state(new_payload_tree=PAYLOAD_B)
        self.assertFalse(result.in_sync)
        self.assertIn("payload tree differs", result.reasons)

    def test_selected_bundle_not_recorded(self) -> None:
        result = self.state(selected_bundles=["forge", "github"])
        self.assertFalse(result.in_sync)
        self.assertIn(
            "selected bundle not recorded: github", result.reasons
        )

    def test_optional_tree_missing_with_recorded_bundles(self) -> None:
        result = self.state(recorded_optional_tree=None)
        self.assertFalse(result.in_sync)
        self.assertIn("optional.tree is missing", result.reasons)

    def test_bundle_subtree_differs(self) -> None:
        result = self.state(bundle_subtrees={"forge": (OPTIONAL_A, OPTIONAL_B)})
        self.assertFalse(result.in_sync)
        self.assertIn("bundle subtree differs: forge", result.reasons)

    def test_bundle_subtree_missing_upstream(self) -> None:
        result = self.state(bundle_subtrees={"forge": (OPTIONAL_A, None)})
        self.assertFalse(result.in_sync)
        self.assertIn("bundle subtree missing: forge", result.reasons)

    def test_unrelated_bundle_change_does_not_matter(self) -> None:
        result = self.state(
            bundle_subtrees={
                "forge": (OPTIONAL_A, OPTIONAL_A),
                "github": (OPTIONAL_A, OPTIONAL_B),
            }
        )
        self.assertTrue(result.in_sync)


if __name__ == "__main__":
    unittest.main(verbosity=2)
