#!/usr/bin/env python3
"""Install recorded optional bundles into a consumer repository.

This helper does the manual steps in optional/README.md ("Install" and
"Recording an installed bundle") in one dry-runnable command:

- Copy each named bundle's asset directories (agents/, prompts/,
  references/, skills/) from the upstream git tree at the chosen commit
  into the consumer's .agents/ tree. The bundle README.md is never
  copied; it is documentation, not an installed file.
- Record the union of the requested bundles and the bundles already
  recorded in .agents/config.yaml, sorted, under optional.bundles.
- Set optional.tree to `git rev-parse <commit>:optional` in the
  upstream repository, so every recorded bundle shares one snapshot.

The script never executes upstream content. It reads files from the git
object store with `git show` and writes them as plain files. It refuses
to run when:

- a requested bundle does not exist in the upstream optional/ tree;
- a bundle that installs with a provider is recorded without exactly
  one provider bundle, or a provider bundle is recorded with no
  provider-neutral bundle (the manifest in optional/README.md decides);
- a destination file already exists with different content (resolve it
  by hand or with the sync-agents skill, which merges three-way);
- bundles are already recorded at a different optional tree and the
  request does not re-install every recorded bundle at the new commit;
- the consumer has no .agents/config.yaml yet (run the core sync first).

Examples:

    $ python3 scripts/install-optional-bundle.py --target /path/to/consumer --bundle forge --bundle github --dry-run
    $ python3 scripts/install-optional-bundle.py --target /path/to/consumer --bundle forge --bundle github
    $ python3 scripts/install-optional-bundle.py --target /path/to/consumer --upstream /path/to/agents-clone --commit <full-sha> --bundle jira

Standard library only. Git is required and is used read-only against
the upstream repository.
"""

from __future__ import annotations

import argparse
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


def write_atomic(destination: Path, content: bytes, executable: bool) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    handle, tmp_name = tempfile.mkstemp(dir=destination.parent, prefix=".install-")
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


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Install optional bundles into a consumer .agents/ tree."
    )
    parser.add_argument(
        "--bundle",
        action="append",
        required=True,
        metavar="NAME",
        help="bundle to install; repeat for each bundle (for example, --bundle forge --bundle github)",
    )
    parser.add_argument(
        "--target",
        required=True,
        metavar="PATH",
        help="consumer repository root; the tree .agents/config.yaml must already exist",
    )
    parser.add_argument(
        "--upstream",
        default=str(Path(__file__).resolve().parent.parent),
        metavar="PATH",
        help="agents harness clone that holds optional/ (default: this script's repository)",
    )
    parser.add_argument(
        "--commit",
        default="HEAD",
        metavar="SHA",
        help="upstream commit to copy bundles from and record (default: HEAD)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the plan and write nothing",
    )
    args = parser.parse_args()

    upstream = Path(args.upstream).resolve()
    target = Path(args.target).resolve()

    try:
        requested = args.bundle
        for name in requested:
            if not valid_bundle_name(name):
                raise Refusal(f"invalid bundle name: {name!r}")

        commit = git_text(upstream, "rev-parse", "--verify", f"{args.commit}^{{commit}}")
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
        neutral = {name for name, with_ in manifest.items() if with_ == "one provider"}
        providers = {name for name, with_ in manifest.items() if with_ in neutral}

        config_path = target / ".agents" / "config.yaml"
        if not config_path.is_file():
            raise Refusal(
                f"{config_path} does not exist; run the core sync first "
                "so the consumer records the payload commit"
            )
        config_text = config_path.read_text(encoding="utf-8")
        config_lines = config_text.splitlines()
        existing = recorded_bundles(config_lines)
        existing_tree = recorded_tree(config_lines)

        recorded = sorted(set(existing) | set(requested))
        if neutral & set(recorded) and len(providers & set(recorded)) != 1:
            raise Refusal(
                "a provider-neutral bundle needs exactly one provider bundle; "
                f"recorded set would be {recorded}, providers are {sorted(providers)}"
            )
        if providers & set(recorded) and not (neutral & set(recorded)):
            raise Refusal(
                "a provider bundle installs with a provider-neutral bundle; "
                f"recorded set would be {recorded}, neutral bundles are {sorted(neutral)}"
            )
        if (
            existing
            and existing_tree != optional_tree
            and not set(existing) <= set(requested)
        ):
            raise Refusal(
                "bundles are already recorded at a different optional tree; "
                "re-install every recorded bundle at the new commit in one run, "
                "or update them with the sync-agents skill"
            )

        # Plan: read every file from the chosen commit's optional tree.
        plan: list[tuple[Path, bytes, bool, str]] = []
        for bundle in requested:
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
        if args.dry_run:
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


if __name__ == "__main__":
    sys.exit(main())
