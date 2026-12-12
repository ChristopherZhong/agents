#!/usr/bin/env python3
"""Install or remove recorded optional bundles in a consumer repository.

The manage-optional-bundles skill invokes this helper with one of two
subcommands. Both directions share the same safety contract: dry-run
first, refuse rather than overwrite or delete anything that differs from
the recorded snapshot, and never execute fetched content.

  install    Copy named bundles into .agents/ and record them.
             Hard dependencies from the manifest are added
             automatically (installing github also installs forge).
  remove     Delete named bundles' files from .agents/ and unrecord
             them. Only files byte-identical to the recorded snapshot
             are deleted, never a path the core payload or a remaining
             bundle also provides, and never while a remaining bundle
             depends on a removed one.

The consumer needs no clone of the upstream repository. By default both
subcommands read `agents.upstream` from the target's
`.agents/config.yaml` and fetch that upstream into a temporary clone the
script creates and deletes itself. Pass `--upstream` with a local clone
path or URL to choose the source. `--target` defaults to the repository
that holds this script's installed tree. Install reads at the recorded
`agents.commit` unless `--commit` overrides it; remove reads at the
recorded `optional.tree`.

The script reads files from the git object store with `git show` and
writes them as plain files. It refuses to run when:

- a requested bundle does not exist in the upstream optional/ tree;
- a destination file already exists with different content (resolve it
  by hand or with the sync-agents skill, which merges three-way);
- bundles are already recorded at a different optional tree and an
  install does not re-install every recorded bundle at the new commit;
- a removal names a bundle that is not recorded, or a remaining bundle
  depends on a bundle the removal would delete;
- the target has no .agents/config.yaml yet (run the core sync first).

Examples:

    $ python3 .agents/skills/manage-optional-bundles/manage-optional-bundles.py install --bundle forge --bundle github --dry-run
    $ python3 .agents/skills/manage-optional-bundles/manage-optional-bundles.py install --bundle jira
    $ python3 .agents/skills/manage-optional-bundles/manage-optional-bundles.py remove --bundle forge --bundle github --dry-run
    $ python3 .agents/skills/manage-optional-bundles/manage-optional-bundles.py remove --target /path/to/consumer --upstream /path/to/agents-clone --bundle jira

Standard library only. Git is required and is used read-only against
the upstream repository.
"""

from __future__ import annotations

import argparse
import contextlib
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ASSET_DIRS = ("agents", "prompts", "references", "skills")


class Refusal(Exception):
    """Stop before writing anything."""

def git_bytes(repo: Path, *args: str) -> bytes:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise Refusal(f"git {' '.join(args)} failed: {detail}")
    return result.stdout

def git_text(repo: Path, *args: str) -> str:
    return git_bytes(repo, *args).decode("utf-8").strip()

def valid_bundle_name(name: str) -> bool:
    return bool(name) and name not in (".", "..") and "/" not in name and "\\" not in name

def parse_manifest(text: str) -> dict[str, str]:
    """Return {bundle: install-with} from the optional/README.md table."""
    rows: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip().strip("`") for cell in stripped.strip("|").split("|")]
        if len(cells) < 4 or cells[0] in ("Bundle", "---", "") or cells[1] == "---":
            continue
        rows[cells[0]] = cells[2]
    return rows

def bundle_dependencies(manifest: dict[str, str]) -> tuple[dict[str, set[str]], set[str]]:
    """Return (hard dependencies, provider-neutral bundles) from a manifest.

    The "Install with" column decides. One provider marks a
    provider-neutral bundle. Neutrality is descriptive, not a
    requirement: forge installs alone, with a provider bundle, or with a
    bring-your-own provider reference.
    Another bundle name is a hard dependency: installing the bundle
    always installs that bundle too. A dash marks a standalone bundle.
    """
    dependencies: dict[str, set[str]] = {}
    neutral: set[str] = set()
    for name, with_ in manifest.items():
        value = with_.strip()
        if value in ("one provider", "a provider"):
            neutral.add(name)
            dependencies[name] = set()
        elif value in ("", "—", "-"):
            dependencies[name] = set()
        else:
            dependencies[name] = {value}
    return dependencies, neutral

def with_dependencies(requested: list[str], dependencies: dict[str, set[str]]) -> set[str]:
    """Expand requested bundles with every transitive hard dependency."""
    expanded = set(requested)
    pending = list(requested)
    while pending:
        name = pending.pop()
        for dependency in dependencies.get(name, set()):
            if dependency not in expanded:
                expanded.add(dependency)
                pending.append(dependency)
    return expanded

def optional_block(lines: list[str]) -> tuple[int, int] | None:
    """Return (start, end) of the top-level optional: block, or None."""
    start = None
    for index, line in enumerate(lines):
        if re.match(r"^optional:\s*(#.*)?$", line):
            start = index
            break
    if start is None:
        return None
    end = start + 1
    while end < len(lines):
        line = lines[end]
        if line.strip() and not line[0].isspace():
            break
        end += 1
    return start, end

def recorded_bundles(lines: list[str]) -> list[str]:
    """Read optional.bundles from config lines (block or flow style)."""
    block = optional_block(lines)
    if block is None:
        return []
    start, end = block
    block_lines = lines[start + 1:end]
    bundles: list[str] = []
    for index, line in enumerate(block_lines):
        match = re.match(r"^(\s*)bundles:\s*(.*?)\s*$", line)
        if not match:
            continue
        value = match.group(2)
        if value.startswith("["):
            inner = value.strip("[]")
            bundles = [
                part.strip().strip("\"'")
                for part in inner.split(",")
                if part.strip()
            ]
        else:
            indent = len(match.group(1))
            for following in block_lines[index + 1:]:
                item = re.match(r"^(\s*)-\s*(.+?)\s*$", following)
                if item and len(item.group(1)) > indent:
                    bundles.append(item.group(2).strip().strip("\"'"))
                elif following.strip():
                    break
        break
    return [name for name in bundles if name]

def recorded_tree(lines: list[str]) -> str | None:
    block = optional_block(lines)
    if block is None:
        return None
    start, end = block
    for line in lines[start + 1:end]:
        match = re.match(r"^\s*tree:\s*(\S+)\s*$", line)
        if match:
            return match.group(1)
    return None

def preserved_block_lines(lines: list[str]) -> list[str]:
    """Keep unknown keys inside the optional block when rewriting it."""
    block = optional_block(lines)
    if block is None:
        return []
    start, end = block
    kept: list[str] = []
    skipping_list = False
    for line in lines[start + 1:end]:
        if re.match(r"^\s*bundles:", line):
            skipping_list = True
            continue
        if re.match(r"^\s*tree:", line):
            skipping_list = False
            continue
        if skipping_list and re.match(r"^\s*-\s", line):
            continue
        skipping_list = False
        if line.strip():
            kept.append(line)
    return kept

def agents_value(lines: list[str], key: str) -> str | None:
    """Read one scalar under the top-level agents: block, or None."""
    in_agents = False
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        if indent == 0:
            in_agents = stripped == "agents:"
            continue
        if in_agents:
            found, separator, value = stripped.partition(":")
            if separator and found.strip() == key:
                return value.strip().strip("\"'")
    return None

@contextlib.contextmanager
def resolve_upstream(value: str):
    """Yield a local upstream repository for one recorded upstream value.

    An existing directory is used in place. Anything else is treated as a
    clone source (URL or path): the script clones it into a temporary
    directory, yields the clone, and deletes the clone on exit. Fetched
    content is read with git only; nothing fetched is ever executed.
    """
    path = Path(value).expanduser()
    if path.is_dir():
        yield path.resolve()
        return
    with tempfile.TemporaryDirectory(prefix="agents-upstream-") as temp:
        clone = Path(temp) / "repo"
        result = subprocess.run(
            ["git", "clone", "--quiet", value, str(clone)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            detail = result.stderr.strip()
            raise Refusal(f"git clone {value} failed: {detail}")
        yield clone

def write_atomic(destination: Path, content: bytes, executable: bool) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    handle, tmp_name = tempfile.mkstemp(dir=destination.parent, prefix=".manage-")
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(content)
        os.chmod(tmp_name, 0o755 if executable else 0o644)
        os.replace(tmp_name, destination)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise

def rewrite_config(text: str, bundles: list[str], tree: str) -> str:
    lines = text.splitlines()
    block_lines = [
        "optional:",
        "  bundles:",
        *[f"    - {name}" for name in bundles],
        f"  tree: {tree}",
        *preserved_block_lines(lines),
    ]
    span = optional_block(lines)
    if span is None:
        merged = [*lines, *block_lines]
    else:
        start, end = span
        merged = [*lines[:start], *block_lines, *lines[end:]]
    return "\n".join(merged) + "\n"

def remove_from_config(text: str, remaining: list[str], tree: str | None) -> str:
    """Rewrite the optional block without the removed bundles.

    When no bundle remains and no unknown key survives, the whole optional
    block is removed.
    """
    lines = text.splitlines()
    preserved = preserved_block_lines(lines)
    block_lines: list[str] = []
    if remaining or preserved:
        block_lines.append("optional:")
        if remaining:
            block_lines.append("  bundles:")
            block_lines.extend(f"    - {name}" for name in remaining)
            if tree:
                block_lines.append(f"  tree: {tree}")
        block_lines.extend(preserved)
    span = optional_block(lines)
    if span is None:
        return text
    start, end = span
    merged = [*lines[:start], *block_lines, *lines[end:]]
    return "\n".join(merged) + "\n"

def bundle_inner_paths(
    upstream: Path, tree: str, bundle: str
) -> list[tuple[str, bytes]]:
    """Return (inner path, content) for one bundle at one optional tree."""
    listing = git_bytes(upstream, "ls-tree", "-r", "-z", tree, "--", bundle)
    entries: list[tuple[str, bytes]] = []
    for entry in listing.split(b"\0"):
        if not entry:
            continue
        _meta, _, path = entry.partition(b"\t")
        relative = path.decode("utf-8")
        inner = relative[len(bundle) + 1:]
        if inner == "README.md":
            continue
        if inner.split("/", 1)[0] not in ASSET_DIRS:
            continue
        content = git_bytes(upstream, "show", f"{tree}:{relative}")
        entries.append((inner, content))
    return entries

def shared_inner_paths(
    upstream: Path, config_lines: list[str], optional_tree: str, remaining: list[str]
) -> set[str]:
    """Paths still provided by the core payload or a remaining bundle."""
    shared: set[str] = set()
    commit = agents_value(config_lines, "commit")
    if commit:
        core_tree = git_text(upstream, "rev-parse", f"{commit}:agents")
        listing = git_bytes(upstream, "ls-tree", "-r", "-z", core_tree)
        for entry in listing.split(b"\0"):
            if not entry:
                continue
            _meta, _, path = entry.partition(b"\t")
            shared.add(path.decode("utf-8"))
    for bundle in remaining:
        for inner, _content in bundle_inner_paths(upstream, optional_tree, bundle):
            shared.add(inner)
    return shared

def run_install(
    upstream: Path,
    target: Path,
    requested: list[str],
    commit_arg: str,
    dry_run: bool,
    config_text: str,
) -> int:
    """Plan and apply one bundle install against a resolved upstream."""
    config_path = target / ".agents" / "config.yaml"
    try:
        commit = git_text(upstream, "rev-parse", "--verify", f"{commit_arg}^{{commit}}")
        optional_tree = git_text(upstream, "rev-parse", f"{commit}:optional")

        top_entries = git_text(upstream, "ls-tree", optional_tree)
        available = [
            line.split("\t", 1)[1].strip()
            for line in top_entries.splitlines()
            if "\t" in line and line.split()[1] == "tree"
        ]
        unknown = [name for name in requested if name not in available]
        if unknown:
            raise Refusal(
                "unknown bundle(s): "
                + ", ".join(unknown)
                + f"; available bundles in {upstream}: "
                + ", ".join(sorted(available))
            )

        manifest_text = git_bytes(
            upstream, "show", f"{commit}:optional/README.md"
        ).decode("utf-8")
        manifest = parse_manifest(manifest_text)
        if not manifest:
            raise Refusal("could not read the bundle manifest at optional/README.md")
        dependencies, _neutral = bundle_dependencies(manifest)

        expanded = with_dependencies(requested, dependencies)
        unavailable = sorted(name for name in expanded if name not in available)
        if unavailable:
            raise Refusal(
                "bundle dependencies are not available at this commit: "
                + ", ".join(unavailable)
                + f"; available bundles in {upstream}: "
                + ", ".join(sorted(available))
            )
        for name in sorted(expanded - set(requested)):
            print(f"include {name} (dependency)")

        config_lines = config_text.splitlines()
        existing = recorded_bundles(config_lines)
        existing_tree = recorded_tree(config_lines)

        recorded = sorted(set(existing) | expanded)
        if (
            existing
            and existing_tree != optional_tree
            and not set(existing) <= expanded
        ):
            raise Refusal(
                "bundles are already recorded at a different optional tree; "
                "re-install every recorded bundle at the new commit in one run, "
                "or update them with the sync-agents skill"
            )

        # Plan: read every file from the chosen commit's optional tree.
        plan: list[tuple[Path, bytes, bool, str]] = []
        for bundle in sorted(expanded):
            listing = git_bytes(
                upstream, "ls-tree", "-r", "-z", commit, "--", f"optional/{bundle}"
            )
            bundle_files = 0
            for entry in listing.split(b"\0"):
                if not entry:
                    continue
                meta, _, path = entry.partition(b"\t")
                parts = meta.decode("ascii").split()
                relative = path.decode("utf-8")
                inner = relative[len("optional/") + len(bundle) + 1:]
                if inner == "README.md":
                    continue
                asset_dir = inner.split("/", 1)[0]
                if asset_dir not in ASSET_DIRS:
                    continue
                bundle_files += 1
                content = git_bytes(upstream, "show", f"{commit}:{relative}")
                destination = target / ".agents" / inner
                if target.resolve() not in destination.resolve().parents:
                    raise Refusal(f"destination escapes the target repository: {relative}")
                plan.append((destination, content, parts[0] == "100755", inner))
            if bundle_files == 0:
                raise Refusal(f"bundle {bundle} has no asset directory to install")

        collisions: list[str] = []
        creates = 0
        identical = 0
        for destination, content, _executable, relative in plan:
            label = f".agents/{relative}"
            if destination.is_file():
                if destination.read_bytes() == content:
                    identical += 1
                    print(f"skip identical {label}")
                else:
                    collisions.append(label)
                    print(f"collision {label}")
            else:
                creates += 1
                print(f"create {label}")
        if collisions:
            raise Refusal(
                "destination file(s) differ from the bundle content; "
                "resolve them by hand or with the sync-agents skill instead: "
                + ", ".join(sorted(collisions))
            )

        print(f"record optional.bundles: {recorded}")
        print(f"record optional.tree: {optional_tree} (from {commit}:optional)")
        if dry_run:
            print(
                f"dry-run: would create {creates} file(s), skip {identical} identical "
                "file(s), and update .agents/config.yaml; nothing was written"
            )
            return 0

        for destination, content, executable, _relative in plan:
            if destination.is_file() and destination.read_bytes() == content:
                continue
            write_atomic(destination, content, executable)
        config_path.write_text(
            rewrite_config(config_text, recorded, optional_tree), encoding="utf-8"
        )
        print(
            f"installed {creates} file(s), skipped {identical} identical file(s), "
            "and recorded the bundles in .agents/config.yaml"
        )
        print(f"next: python3 {target / '.agents' / 'scripts' / 'validate.py'} --strict")
        return 0
    except Refusal as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

def run_remove(
    upstream: Path,
    target: Path,
    requested: list[str],
    dry_run: bool,
    config_text: str,
) -> int:
    """Plan and apply one bundle removal against a resolved upstream."""
    config_path = target / ".agents" / "config.yaml"
    config_lines = config_text.splitlines()
    try:
        recorded = recorded_bundles(config_lines)
        optional_tree = recorded_tree(config_lines)
        not_recorded = [name for name in requested if name not in recorded]
        if not_recorded:
            raise Refusal(
                "bundle(s) not recorded in optional.bundles: "
                + ", ".join(not_recorded)
                + f"; recorded bundles: {sorted(recorded)}"
            )
        if recorded and not optional_tree:
            raise Refusal(
                "optional.bundles is recorded but optional.tree is missing; "
                "repair .agents/config.yaml or update it with the sync-agents skill"
            )
        assert optional_tree is not None

        manifest_text = git_bytes(
            upstream, "show", f"{optional_tree}:README.md"
        ).decode("utf-8")
        manifest = parse_manifest(manifest_text)
        if not manifest:
            raise Refusal("could not read the bundle manifest at optional/README.md")
        dependencies, _neutral = bundle_dependencies(manifest)

        remaining = sorted(set(recorded) - set(requested))
        for bundle in remaining:
            for dependency in sorted(dependencies.get(bundle, set())):
                if dependency in requested:
                    raise Refusal(
                        f"{bundle} depends on {dependency}; remove {bundle} "
                        "first or in the same run"
                    )

        shared = shared_inner_paths(upstream, config_lines, optional_tree, remaining)

        plan: list[tuple[Path, bytes, str]] = []
        for bundle in requested:
            entries = bundle_inner_paths(upstream, optional_tree, bundle)
            if not entries:
                raise Refusal(f"bundle {bundle} has no asset files at the recorded tree")
            for inner, content in entries:
                destination = target / ".agents" / inner
                if target.resolve() not in destination.resolve().parents:
                    raise Refusal(f"destination escapes the target repository: {inner}")
                plan.append((destination, content, inner))

        removals: list[Path] = []
        absent = 0
        kept_shared = 0
        collisions: list[str] = []
        for destination, content, inner in plan:
            label = f".agents/{inner}"
            if not destination.is_file():
                absent += 1
                print(f"absent {label}")
            elif inner in shared:
                kept_shared += 1
                print(f"keep shared {label}")
            elif destination.read_bytes() == content:
                removals.append(destination)
                print(f"remove {label}")
            else:
                collisions.append(label)
                print(f"collision {label}")
        if collisions:
            raise Refusal(
                "destination file(s) differ from the recorded bundle content; "
                "resolve them by hand or with the sync-agents skill instead: "
                + ", ".join(sorted(collisions))
            )

        new_config = remove_from_config(
            config_text, remaining, optional_tree if remaining else None
        )
        if remaining:
            print(f"record optional.bundles: {remaining}")
        else:
            print("record optional: removed (no bundles remain)")
        if dry_run:
            print(
                f"dry-run: would remove {len(removals)} file(s), skip {absent} "
                f"absent file(s) and {kept_shared} shared file(s), and update "
                ".agents/config.yaml; nothing was written"
            )
            return 0

        removed_dirs: list[Path] = []
        for destination in removals:
            destination.unlink()
            removed_dirs.append(destination.parent)
        agents_root = target / ".agents"
        for directory in removed_dirs:
            current = directory
            while current != agents_root and agents_root in current.parents:
                try:
                    current.rmdir()
                except OSError:
                    break
                current = current.parent
        if new_config != config_text:
            write_atomic(config_path, new_config.encode("utf-8"), executable=False)
        print(
            f"removed {len(removals)} file(s), skipped {absent} absent file(s) "
            f"and {kept_shared} shared file(s), and updated .agents/config.yaml"
        )
        print(f"next: python3 {target / '.agents' / 'scripts' / 'validate.py'} --strict")
        return 0
    except Refusal as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Install or remove optional bundles in a consumer .agents/ tree."
    )
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--bundle",
        action="append",
        required=True,
        metavar="NAME",
        help="bundle to install or remove; repeat for each bundle"
        " (for example, --bundle forge --bundle github)",
    )
    common.add_argument(
        "--target",
        metavar="PATH",
        help="consumer repository root (default: the repository that holds"
        " this script's installed tree); .agents/config.yaml must already exist",
    )
    common.add_argument(
        "--upstream",
        metavar="PATH_OR_URL",
        help="upstream clone path or clone URL holding optional/ (default:"
        " agents.upstream recorded in the target config; a URL or path is"
        " cloned into a temporary directory automatically)",
    )
    common.add_argument(
        "--dry-run",
        action="store_true",
        help="print the plan and write nothing",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    install_parser = subparsers.add_parser(
        "install", parents=[common], help="install named bundles"
    )
    install_parser.add_argument(
        "--commit",
        metavar="SHA",
        help="upstream commit to copy bundles from and record (default:"
        " agents.commit recorded in the target config, else upstream HEAD)",
    )
    subparsers.add_parser("remove", parents=[common], help="remove named bundles")
    args = parser.parse_args()

    # This file sits at <root>/.agents/skills/manage-optional-bundles/ in a
    # consumer tree and at <root>/agents/skills/manage-optional-bundles/
    # in the payload. Both layouts put the repository root three parents up.
    target = (
        Path(args.target).resolve()
        if args.target
        else Path(__file__).resolve().parents[3]
    )

    try:
        requested = args.bundle
        for name in requested:
            if not valid_bundle_name(name):
                raise Refusal(f"invalid bundle name: {name!r}")

        config_path = target / ".agents" / "config.yaml"
        if not config_path.is_file():
            raise Refusal(
                f"{config_path} does not exist; run the core sync first "
                "so the consumer records the payload commit"
            )
        config_text = config_path.read_text(encoding="utf-8")

        upstream_value = args.upstream or agents_value(
            config_text.splitlines(), "upstream"
        )
        if not upstream_value:
            raise Refusal(
                "no upstream recorded in .agents/config.yaml; "
                "pass --upstream with a clone path or URL"
            )

        with resolve_upstream(upstream_value) as upstream:
            if args.command == "install":
                commit_arg = (
                    args.commit or agents_value(config_text.splitlines(), "commit") or "HEAD"
                )
                return run_install(
                    upstream, target, requested, commit_arg, args.dry_run, config_text
                )
            return run_remove(upstream, target, requested, args.dry_run, config_text)
    except Refusal as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
