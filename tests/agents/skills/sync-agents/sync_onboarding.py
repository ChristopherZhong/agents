"""Deterministic onboarding helpers for the fixture tests.

This module is repository-only. It does not ship with the payload under
``agents/``. See ``sync_classify.py`` for the placement rationale (ADR
0012, one shipped validator; the non-goals defer a CLI).

The helpers implement the deterministic rules that the ``sync-agents``
skill applies before it writes a file:

- origin URL parsing and provider detection;
- bundle selection;
- the in-sync state check;
- the dedicated sync branch name.

Every rule that needs a human decision stays out of this module. An
unmatched origin host is reported as a question, not guessed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

PROVIDERS = ("github", "gitlab", "bitbucket")

KNOWN_HOSTS = {
    "github.com": "github",
    "gitlab.com": "gitlab",
    "bitbucket.org": "bitbucket",
}


@dataclass(frozen=True)
class Origin:
    """One parsed origin URL. ``host`` is None for a local path."""

    host: str | None
    path: str


@dataclass(frozen=True)
class SyncState:
    """The result of the in-sync check and the reason for each failure."""

    in_sync: bool
    reasons: tuple[str, ...] = ()


def _clean_path(path: str) -> str:
    cleaned = path.strip().lstrip("/")
    if cleaned.endswith(".git"):
        cleaned = cleaned[: -len(".git")]
    return cleaned.rstrip("/")


def parse_origin_url(url: str) -> Origin:
    """Split an origin URL into a lowercase host and a path.

    Handles ``scheme://host/path``, ``[user@]host:path`` (scp-like), and
    local paths. A local path has no host.
    """
    text = url.strip()
    match = re.match(r"^([A-Za-z][A-Za-z0-9+.-]*)://([^/]*)(/.*)?$", text)
    if match:
        scheme = match.group(1).lower()
        authority = match.group(2)
        path = match.group(3) or ""
        if scheme == "file":
            return Origin(None, _clean_path(path))
        host = authority.rsplit("@", 1)[-1]
        if host.startswith("["):
            end = host.find("]")
            host = host[1:end] if end != -1 else host
        else:
            host = host.split(":", 1)[0]
        return Origin(host.lower(), _clean_path(path))

    match = re.match(r"^(?:[^@/]+@)?([^/:]+):(.*)$", text)
    if match and not (len(match.group(1)) == 1 and match.group(1).isalpha()):
        # A single letter before the colon is a Windows drive, not a host.
        return Origin(match.group(1).lower(), _clean_path(match.group(2)))

    return Origin(None, _clean_path(text))


def detect_provider(origin: Origin) -> str | None:
    """Return the provider name for an origin host, or None.

    None means no host or no match. Use ``provider_needs_user`` to tell
    the two apart.
    """
    host = origin.host
    if host is None:
        return None
    if host in KNOWN_HOSTS:
        return KNOWN_HOSTS[host]
    for provider in PROVIDERS:
        if provider in host:
            return provider
    return None


def provider_needs_user(origin: Origin) -> bool:
    """True when a host exists but matches no provider."""
    return origin.host is not None and detect_provider(origin) is None


def select_bundles(
    provider: str | None,
    available: set[str] | frozenset[str],
    is_git: bool = True,
) -> list[str]:
    """Return the selected bundles, sorted.

    A non-git target selects nothing. A git target selects ``forge`` and
    adds the provider bundle only when it is available.
    """
    if not is_git:
        return []
    selected = {"forge"}
    if provider is not None and provider in available:
        selected.add(provider)
    return sorted(selected)


def sync_branch(issue_id: str | None = None) -> str:
    """The dedicated sync branch name. The type is always ``chore``."""
    prefix = f"{issue_id}--" if issue_id else ""
    return f"chore/{prefix}sync-agents"


def sync_state(
    recorded_payload_tree: str | None,
    new_payload_tree: str | None,
    recorded_bundles: list[str],
    selected_bundles: list[str],
    recorded_optional_tree: str | None,
    bundle_subtrees: dict[str, tuple[str | None, str | None]],
) -> SyncState:
    """Apply the in-sync definition and collect one reason per failure.

    ``bundle_subtrees`` maps a recorded bundle name to the pair
    ``(subtree at the recorded optional tree, subtree at the upstream
    optional tree)``. A change in a bundle that is not recorded does not
    change the result.
    """
    reasons: list[str] = []
    if recorded_payload_tree is None:
        reasons.append("not onboarded")
    elif recorded_payload_tree != new_payload_tree:
        reasons.append("payload tree differs")

    missing = sorted(set(selected_bundles) - set(recorded_bundles))
    if missing:
        reasons.append("selected bundle not recorded: " + ", ".join(missing))

    if recorded_bundles and recorded_optional_tree is None:
        reasons.append("optional.tree is missing")

    for bundle in recorded_bundles:
        base, head = bundle_subtrees.get(bundle, (None, None))
        if base is None or head is None:
            reasons.append(f"bundle subtree missing: {bundle}")
        elif base != head:
            reasons.append(f"bundle subtree differs: {bundle}")

    return SyncState(not reasons, tuple(reasons))
