"""Deterministic sync classification prototype for the fixture tests.

This module is repository-only. It does not ship with the payload under
``agents/``. Placement rationale:

- ADR 0012 ships one validator, ``agents/scripts/validate.py``. A second
  shipped script would expand the consumer surface and drift from it.
- ``docs/non-goals.md`` defers a CLI. This module is an importable
  prototype inside the test harness, not a CLI and not an installer.
- ``tests/`` at the repository root is never mapped by ``sync-agents``:
  only ``agents/`` (and recorded optional bundles) install into a
  consumer. Tests here therefore stay in this repository.

The module implements only the deterministic parts of the
``sync-agents`` skill: base-tree resolution (Step 2), the B/H/L
classification table (Step 4), rename detection (Step 5), and the
scratch-copy three-way merge prescribed in Step 7. Every ambiguous
outcome keeps an ``ask-`` action. A human makes those decisions;
this prototype never resolves them.

Standard library only. Git does the object, rename, and merge work
(ADR 0003); nothing is reimplemented here.
"""

from __future__ import annotations

import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

FULL_SHA = re.compile(r"^[0-9a-f]{40}$")

# Actions that need a human decision. The prototype emits these and
# stops; it never picks a side.
AMBIGUOUS_ACTIONS = frozenset(
    {
        "ask-collision",
        "ask-delete-or-exclude",
        "ask-restore-or-exclude",
        "ask-rename-collision",
    }
)


@dataclass(frozen=True)
class Classification:
    """One payload-relative path and the action the table prescribes."""

    path: str
    action: str
    in_base: bool
    in_head: bool
    on_disk: bool
    detail: str = ""


def _git(repo: Path, *args: str, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        check=False,
    )


def _git_text(repo: Path, *args: str) -> str | None:
    result = _git(repo, *args)
    if result.returncode != 0:
        return None
    return result.stdout.decode("utf-8")


def is_ambiguous(classification: Classification) -> bool:
    return classification.action in AMBIGUOUS_ACTIONS


def resolve_base_tree(
    repo: Path,
    commit: str | None,
    tree: str | None,
    subtree: str = "agents",
) -> tuple[str | None, str]:
    """Resolve the base tree following Step 2 of the skill.

    Returns ``(base_tree, source)`` where source is ``"commit"``,
    ``"tree"``, or ``"none"``. ``"none"`` means a first run: callers
    treat B as false for every path. Raises ``ValueError`` when a
    present value is not a full 40-character lowercase hex string;
    the skill says stop and ask rather than guess in that case.
    """
    for label, value in (("commit", commit), ("tree", tree)):
        if value is not None and not FULL_SHA.match(value):
            raise ValueError(f"{label} is not a full 40-character lowercase hex string")

    if commit is not None:
        exists = _git(repo, "cat-file", "-e", f"{commit}^{{commit}}").returncode == 0
        if exists:
            actual = _git_text(repo, "rev-parse", f"{commit}:{subtree}")
            # ``rev-parse <commit>:<subtree>`` fails when the subtree is
            # absent; only a match (or an absent recorded tree) qualifies.
            if tree is None or (actual is not None and actual.strip() == tree):
                resolved = actual.strip() if actual is not None else None
                if resolved is not None:
                    return resolved, "commit"
                # Tree is absent and the subtree is absent too: no base.
                return None, "none"

    if tree is not None:
        kind = _git_text(repo, "cat-file", "-t", tree)
        if kind is not None and kind.strip() == "tree":
            return tree, "tree"

    return None, "none"


def list_tree(repo: Path, tree: str | None) -> set[str]:
    """Payload-relative paths in a tree. Empty when there is no tree."""
    if tree is None:
        return set()
    result = _git(repo, "ls-tree", "-r", "--name-only", "-z", "--full-tree", tree)
    if result.returncode != 0:
        return set()
    return {part for part in result.stdout.decode("utf-8").split("\0") if part}


def show_blob(repo: Path, tree: str | None, path: str) -> bytes | None:
    """Bytes at ``<tree>:<path>``, or None when the path is absent."""
    if tree is None:
        return None
    result = _git(repo, "show", f"{tree}:{path}")
    if result.returncode != 0:
        return None
    return result.stdout


def classify_one(
    in_base: bool,
    in_head: bool,
    base_bytes: bytes | None,
    head_bytes: bytes | None,
    local_bytes: bytes | None,
) -> str:
    """Apply the Step 4 table to one path. Local presence is ``is not None``.

    The table is implemented literally, including the row where the
    local file and the payload both differ from the base: that row is
    a three-way merge even when both sides made the same edit.
    """
    on_disk = local_bytes is not None
    if not in_base and not in_head:
        return "ignore-repository-owned"
    if not in_base and in_head and not on_disk:
        return "create"
    if not in_base and in_head and on_disk:
        if local_bytes == head_bytes:
            return "no-write"
        return "ask-collision"
    if in_base and not in_head and not on_disk:
        return "nothing-to-do"
    if in_base and not in_head and on_disk:
        return "ask-delete-or-exclude"
    if in_base and in_head and not on_disk:
        return "ask-restore-or-exclude"
    # Remaining rows: in base, in head, and on disk.
    if local_bytes == base_bytes:
        if head_bytes == base_bytes:
            return "no-op"
        return "write-payload"
    if head_bytes == base_bytes:
        return "keep-local"
    return "three-way-merge"


def local_target(payload_relative: str) -> Path:
    """Map a payload-relative path to its consumer-relative location."""
    if payload_relative == "AGENTS.md":
        return Path("AGENTS.md")
    return Path(".agents") / payload_relative


def disk_payload_paths(consumer_root: Path) -> set[str]:
    """Payload-relative paths already present on disk in a consumer.

    ``AGENTS.md`` maps to itself; everything under ``.agents/`` maps
    back by stripping that prefix. ``.agents/config.yaml`` therefore
    appears as ``config.yaml`` and classifies as repository-owned,
    which is the table's protection for consumer-owned files.
    """
    found: set[str] = set()
    if (consumer_root / "AGENTS.md").is_file():
        found.add("AGENTS.md")
    agents_dir = consumer_root / ".agents"
    if agents_dir.is_dir():
        for path in sorted(agents_dir.rglob("*")):
            if path.is_file():
                found.add(path.relative_to(agents_dir).as_posix())
    return found


def detect_renames(
    repo: Path, base_tree: str | None, new_tree: str | None
) -> list[tuple[str, str]]:
    """``(old, new)`` pairs from ``git diff --name-status --find-renames``."""
    if base_tree is None or new_tree is None:
        return []
    result = _git(
        repo,
        "diff",
        "--name-status",
        "--find-renames",
        "-z",
        "--full-index",
        base_tree,
        new_tree,
    )
    if result.returncode != 0:
        return []
    tokens = [part for part in result.stdout.decode("utf-8").split("\0") if part]
    renames: list[tuple[str, str]] = []
    index = 0
    while index < len(tokens):
        status = tokens[index]
        index += 1
        if status.startswith("R"):
            old_path, new_path = tokens[index], tokens[index + 1]
            index += 2
            renames.append((old_path, new_path))
        elif status.startswith("C"):
            index += 2
        else:
            index += 1
    return renames


def try_three_way_merge(
    base_bytes: bytes, local_bytes: bytes, theirs_bytes: bytes
) -> tuple[bool, bytes]:
    """Merge into a scratch copy, exactly as Step 7 prescribes.

    ``git merge-file`` rewrites its first argument, so the local file
    is copied to scratch first. Returns ``(clean, scratch_bytes)``.
    Callers write the scratch bytes over the local file only when
    ``clean`` is true; on conflict the local file stays untouched.
    """
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp) / "scratch"
        base = Path(tmp) / "base"
        theirs = Path(tmp) / "theirs"
        scratch.write_bytes(local_bytes)
        base.write_bytes(base_bytes)
        theirs.write_bytes(theirs_bytes)
        result = subprocess.run(
            ["git", "merge-file", "--diff3", str(scratch), str(base), str(theirs)],
            capture_output=True,
            check=False,
        )
        return result.returncode == 0, scratch.read_bytes()


def classify_tree(
    upstream: Path,
    base_tree: str | None,
    new_tree: str | None,
    consumer_root: Path,
    exclude: frozenset[str] | set[str] = frozenset(),
) -> list[Classification]:
    """Classify every candidate path, sorted by payload-relative path.

    Candidates are the union of the base tree, the new tree, and the
    mapped on-disk paths (Step 4). Excluded paths are skipped
    entirely: never created, modified, or reported. Detected renames
    fold the delete-plus-add pair into one decision at the new path
    (Step 5); a rename whose new target already exists locally is a
    collision and stays ``ask-`` for a human.
    """
    excluded = set(exclude)
    base_paths = list_tree(upstream, base_tree)
    head_paths = list_tree(upstream, new_tree)
    disk_paths = disk_payload_paths(consumer_root)

    renames = {
        old: new
        for old, new in detect_renames(upstream, base_tree, new_tree)
        if old not in excluded and new not in excluded
    }
    rename_destinations = set(renames.values())

    def classify_path(path: str) -> Classification:
        local_file = consumer_root / local_target(path)
        local_bytes = local_file.read_bytes() if local_file.is_file() else None
        action = classify_one(
            path in base_paths,
            path in head_paths,
            show_blob(upstream, base_tree, path),
            show_blob(upstream, new_tree, path),
            local_bytes,
        )
        return Classification(
            path=path,
            action=action,
            in_base=path in base_paths,
            in_head=path in head_paths,
            on_disk=local_bytes is not None,
        )

    results: list[Classification] = []
    for path in sorted((base_paths | head_paths | disk_paths) - excluded):
        if path in renames:
            continue  # Reported once, at the destination, below.
        if path in rename_destinations:
            old_path = next(old for old, new in renames.items() if new == path)
            destination = consumer_root / local_target(path)
            source = consumer_root / local_target(old_path)
            if destination.is_file():
                results.append(
                    Classification(
                        path=path,
                        action="ask-rename-collision",
                        in_base=False,
                        in_head=True,
                        on_disk=True,
                        detail=f"renamed from {old_path}",
                    )
                )
            elif not source.is_file():
                results.append(
                    Classification(
                        path=path,
                        action="ask-restore-or-exclude",
                        in_base=False,
                        in_head=True,
                        on_disk=False,
                        detail=f"renamed from {old_path}; local file deleted",
                    )
                )
            else:
                results.append(
                    Classification(
                        path=path,
                        action="rename",
                        in_base=False,
                        in_head=True,
                        on_disk=False,
                        detail=f"renamed from {old_path}",
                    )
                )
            continue
        results.append(classify_path(path))
    return results
