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
``sync-agents`` skill: base-tree resolution (Step 2), config loading
(Step 1), the B/H/L classification table for the payload and for one
recorded bundle (Step 4), rename detection (Step 5), the scratch-copy
three-way merge prescribed in Step 7, and the Step 8 completeness
heuristics. Every ambiguous outcome keeps an ``ask-`` action. A human
makes those decisions; this prototype never resolves them.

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


def list_tree(
    repo: Path, tree: str | None, pathspec: str | None = None
) -> set[str]:
    """Tree-relative paths in a tree, optionally limited to a pathspec."""
    if tree is None:
        return set()
    args = ["ls-tree", "-r", "--name-only", "-z", "--full-tree", tree]
    if pathspec is not None:
        args.extend(["--", pathspec])
    result = _git(repo, *args)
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
    repo: Path,
    base_tree: str | None,
    new_tree: str | None,
    pathspec: str | None = None,
) -> list[tuple[str, str]]:
    """``(old, new)`` pairs from ``git diff --name-status --find-renames``."""
    if base_tree is None or new_tree is None:
        return []
    args = [
        "diff",
        "--name-status",
        "--find-renames",
        "-z",
        "--full-index",
        base_tree,
        new_tree,
    ]
    if pathspec is not None:
        args.extend(["--", pathspec])
    result = _git(repo, *args)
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



def _classify_paths(
    base_paths: set[str],
    head_paths: set[str],
    disk_paths: set[str],
    excluded: set[str],
    renames: dict[str, str],
    base_blob,
    head_blob,
    consumer_root: Path,
) -> list[Classification]:
    """Shared Step 4/5 loop for the payload and for one bundle.

    Paths are already mapped to consumer-relative form. ``base_blob`` and
    ``head_blob`` return the upstream bytes for a path.
    """
    rename_destinations = set(renames.values())

    def classify_path(path: str) -> Classification:
        local_file = consumer_root / local_target(path)
        local_bytes = local_file.read_bytes() if local_file.is_file() else None
        action = classify_one(
            path in base_paths,
            path in head_paths,
            base_blob(path),
            head_blob(path),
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
    return _classify_paths(
        base_paths,
        head_paths,
        disk_paths,
        excluded,
        renames,
        lambda path: show_blob(upstream, base_tree, path),
        lambda path: show_blob(upstream, new_tree, path),
        consumer_root,
    )


def classify_bundle(
    upstream: Path,
    base_optional: str | None,
    new_optional: str | None,
    bundle: str,
    consumer_root: Path,
    exclude: frozenset[str] | set[str] = frozenset(),
) -> list[Classification]:
    """Classify one recorded optional bundle.

    A bundle path ``optional/<bundle>/<path>`` maps to ``.agents/<path>``.
    The bundle README is documentation and is skipped. Exclude entries are
    bundle-relative. Rename detection stays inside the bundle (Step 5).
    Only paths present upstream are candidates, so unrelated installed
    files do not appear as repository-owned rows.
    """
    prefix = f"{bundle}/"
    excluded = set(exclude)

    def relative(paths: set[str]) -> set[str]:
        return {
            path[len(prefix):]
            for path in paths
            if path.startswith(prefix) and path != f"{prefix}README.md"
        }

    base_paths = relative(list_tree(upstream, base_optional, bundle))
    head_paths = relative(list_tree(upstream, new_optional, bundle))
    disk_paths = (base_paths | head_paths) & disk_payload_paths(consumer_root)
    renames = {
        old[len(prefix):]: new[len(prefix):]
        for old, new in detect_renames(
            upstream, base_optional, new_optional, bundle
        )
        if old.startswith(prefix)
        and new.startswith(prefix)
        and old != f"{prefix}README.md"
        and new != f"{prefix}README.md"
    }
    renames = {
        old: new
        for old, new in renames.items()
        if old not in excluded and new not in excluded
    }
    return _classify_paths(
        base_paths,
        head_paths,
        disk_paths,
        excluded,
        renames,
        lambda path: show_blob(upstream, base_optional, prefix + path),
        lambda path: show_blob(upstream, new_optional, prefix + path),
        consumer_root,
    )


@dataclass(frozen=True)
class SyncConfig:
    """The subset of ``.agents/config.yaml`` this prototype reads."""

    commit: str | None = None
    tree: str | None = None
    exclude: frozenset[str] = frozenset()
    optional_bundles: tuple[str, ...] = ()
    optional_tree: str | None = None


def _validator_parser():
    """Load ``parse_simple_yaml`` from the shipped validator by path.

    The validator is the canonical implementation of the YAML subset this
    project writes, so the prototype reuses it instead of drifting with a
    duplicate parser.
    """
    import importlib.util

    root = Path(__file__).resolve().parents[4]
    path = root / "agents" / "scripts" / "validate.py"
    spec = importlib.util.spec_from_file_location("sync_classify_validate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.parse_simple_yaml


def load_config(consumer_root: Path) -> SyncConfig:
    """Read ``.agents/config.yaml``. A missing file yields empty defaults."""
    path = consumer_root / ".agents" / "config.yaml"
    if not path.is_file():
        return SyncConfig()
    data = _validator_parser()(path.read_text(encoding="utf-8"))
    agents = data.get("agents") or {}
    optional = data.get("optional") or {}
    exclude = agents.get("exclude") or []
    bundles = optional.get("bundles") or []
    return SyncConfig(
        commit=agents.get("commit"),
        tree=agents.get("tree"),
        exclude=frozenset(str(entry) for entry in exclude),
        optional_bundles=tuple(sorted(str(bundle) for bundle in bundles)),
        optional_tree=optional.get("tree"),
    )


HUNK_START = re.compile(r"^<{7}(?: |$)")
HUNK_END = re.compile(r"^>{7}(?: |$)")
HEADING = re.compile(r"^#{1,6} \S")
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")


def _outside_segments(scratch: str) -> tuple[list[str], bool]:
    """Text outside conflict hunks, in order, and whether a hunk is open."""
    segments: list[str] = []
    current: list[str] = []
    inside = False
    for line in scratch.splitlines(keepends=True):
        stripped = line.rstrip("\n")
        if not inside and HUNK_START.match(stripped):
            segments.append("".join(current))
            current = []
            inside = True
            continue
        if inside and HUNK_END.match(stripped):
            inside = False
            continue
        if not inside:
            current.append(line)
    segments.append("".join(current))
    return segments, inside


def _headings(text: str) -> list[str]:
    """Markdown headings outside fenced code blocks, in order."""
    headings: list[str] = []
    fence: tuple[str, int] | None = None
    for line in text.splitlines():
        opener = FENCE.match(line)
        if fence is not None:
            if (
                opener is not None
                and opener.group(1)[0] == fence[0]
                and len(opener.group(1)) >= fence[1]
                and line.strip() == opener.group(1)
            ):
                fence = None
            continue
        if opener is not None:
            fence = (opener.group(1)[0], len(opener.group(1)))
            continue
        if HEADING.match(line):
            headings.append(line.strip())
    return headings


def check_merged_file(
    resolved: str,
    scratch: str,
    local: str,
    payload: str,
    allowed_missing_headings: frozenset[str] = frozenset(),
) -> list[str]:
    """Heuristic Step 8 checks on a resolved merge.

    Returns human-readable findings. An empty list means the checks
    passed. This is a heuristic, not a proof: it verifies that text
    outside the conflict hunks is unchanged, that local and payload
    headings survive, and that the line count did not collapse.
    """
    findings: list[str] = []
    segments, unterminated = _outside_segments(scratch)
    if unterminated:
        findings.append("scratch output has an unterminated conflict hunk")
    if len(segments) > 1 or unterminated:
        position = 0
        for segment in segments:
            if not segment:
                continue
            index = resolved.find(segment, position)
            if index < 0:
                findings.append("text outside a conflict hunk changed")
                break
            position = index + len(segment)
    elif resolved != scratch:
        findings.append(
            "no conflict hunk, but the resolved file differs from the merge output"
        )

    resolved_headings = set(_headings(resolved))
    for heading in _headings(local) + _headings(payload):
        if heading not in resolved_headings and heading not in allowed_missing_headings:
            findings.append(f"missing heading: {heading}")

    payload_headings = _headings(payload)
    if payload_headings and payload_headings[-1] not in resolved_headings:
        findings.append(f"missing final section: {payload_headings[-1]}")

    shortest = min(len(local.splitlines()), len(payload.splitlines()))
    resolved_lines = len(resolved.splitlines())
    if shortest and resolved_lines < shortest / 2:
        findings.append(
            f"line count dropped sharply: {resolved_lines} from at least {shortest}"
        )
    return findings
