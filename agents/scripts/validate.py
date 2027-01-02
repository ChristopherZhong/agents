#!/usr/bin/env python3
"""Validate an agents tree.

Two modes, detected by the presence of agents/:

  payload    validate the distributable payload, including genericity
  installed  validate the installed .agents/ tree

Standard library only. Git is used read-only in payload mode to verify
that the recorded trees come from the recorded commit and that the
installed copy matches the recorded payload tree.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SEVERITY_ORDER = {"error": 0, "warning": 1}
SKIP_DIRS = {".git", "node_modules", "__pycache__"}

# Files exempt from the genericity scan. The validator must name the terms
# it forbids, so it cannot pass its own check.
GENERICITY_EXEMPT = {"scripts/validate.py"}

DENYLIST = [
    r"home[\s_-]?lab",
    r"\bk3s\b",
    r"\bkubernetes\b",
    r"\bkubectl\b",
    r"\bargo\s?cd\b",
    r"\bargocd\b",
    r"kube-system",
    r"\btailscale\b",
    r"\btraefik\b",
]

ABSOLUTE_PATHS = [
    r"/home/[A-Za-z0-9_.-]+",
    r"/Users/[A-Za-z0-9_.-]+",
    r"[A-Za-z]:[\\/]Users[\\/]",
]

SECRETS = [
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "private key"),
    (r"\bAKIA[0-9A-Z]{16}\b", "AWS access key"),
    (r"\bghp_[A-Za-z0-9]{36}\b", "GitHub token"),
    (r"\bgithub_pat_[A-Za-z0-9_]{22,}\b", "GitHub fine-grained token"),
    (r"\bsk-[A-Za-z0-9]{20,}\b", "API key"),
]

# Frontmatter keys that must never appear. A file's state is derived from
# presence at the recorded commit, at HEAD, and on disk. Nothing declares it.
FORBIDDEN_FRONTMATTER = {"mode"}

KEBAB = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)+$")
COMMIT = re.compile(r"^[0-9a-f]{40}$")
REFERENCE = re.compile(r"\.agents/[A-Za-z0-9_.\-/]+")
EXPLICIT_ORDER = re.compile(r"^\s*(?:[2-9]|[1-9][0-9]+)\.\s")
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
TEXT_SUFFIXES = {".md", ".py", ".sh", ".yml", ".yaml", ".json", ".jsonc", ".ts", ".txt"}

# References that are created by sync or on demand rather than shipped in the
# payload.
REFERENCE_EXEMPT = {".agents/config.yaml"}
REFERENCE_EXEMPT_PREFIXES = (
    ".agents/context/",
    ".agents/docs/",
    ".agents/sessions/",
)

# Optional bundles known to an installed tree. The payload manifest at
# optional/bundles.json records dependencies only; the bundle list comes from
# the optional/ directory tree.
# Keep this set in step with that index. A recorded bundle the validator
# does not know is an error, not a warning: a typo would otherwise make
# sync silently skip a bundle the user meant to install and update.
KNOWN_OPTIONAL_BUNDLES = {"database", "forge", "github", "gitlab", "issues", "jira"}
# No forge/provider pairing set: forge needs no provider bundle to record.

# The linting/ tree ships lint, format, hook, and CI templates that
# sync installs at the consumer repository root (ADR 0024). Version
# one supports GitHub Actions, Bun or npm, and Husky; a consumer on
# another platform, package manager, or hook system records "none"
# for that component. A shipped adapter adds one enum value here and
# one in the sync skill at the same time.
LINTING_CI_VALUES = {"github", "none"}
LINTING_PM_VALUES = {"bun", "npm", "none"}
LINTING_TEMPLATE_FILES = [
    "package.json",
    "bun.lock",
    "prettier.config.ts",
    ".markdownlint-cli2.jsonc",
    "lint-staged.config.ts",
    ".prettierignore",
    ".husky/pre-commit",
    ".github/workflows/agents-lint.yml",
]
# Dev dependencies every Bun or npm linting install must carry. The
# parity check compares the template against this repository's root
# pins; the installed check requires only that the tools are present.
LINTING_REQUIRED_DEV_DEPS = ("markdownlint-cli2", "prettier")


# --- parsing ---------------------------------------------------------------


def _scalar(text: str):
    text = text.strip()
    if text in ("", "null", "~"):
        return None
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1]
    return text


def parse_simple_yaml_with_errors(
    text: str, first_line: int = 1
) -> tuple[dict, list[str]]:
    """Parse the YAML subset this project uses, reporting malformed lines.

    Supports scalars, block and flow lists, and one level of nesting. A
    line the parser cannot place — a list item with no parent key, a line
    without a colon, an empty key, or tab indentation — is reported in the error
    list instead of being silently dropped. Callers that validate a
    config or frontmatter surface each entry as an error, so a malformed
    recorded value fails closed rather than parsing to a partial value.
    """
    root: dict = {}
    errors: list[str] = []
    stack: list[tuple[int, dict]] = [(-1, root)]
    pending: tuple[dict, str, int] | None = None
    list_indent: int | None = None

    for offset, raw in enumerate(text.splitlines()):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        lineno = first_line + offset
        indent = len(raw) - len(raw.lstrip())
        if "\t" in raw[:indent]:
            errors.append(f"line {lineno}: tab indentation is not allowed")
        stripped = raw.strip()

        while stack and indent <= stack[-1][0]:
            stack.pop()
        container = stack[-1][1] if stack else root

        if stripped == "-" or stripped.startswith("- "):
            if pending is None or indent < pending[2]:
                errors.append(f"line {lineno}: list item without a parent key")
                continue
            if list_indent is not None and indent != list_indent:
                errors.append(
                    f"line {lineno}: list item indentation does not match the list"
                )
                continue
            if list_indent is None:
                list_indent = indent
            parent, key, _ = pending
            if not isinstance(parent.get(key), list):
                parent[key] = []
            parent[key].append(_scalar(stripped[2:]))
            continue

        if ":" not in stripped:
            errors.append(f"line {lineno}: expected 'key: value'")
            continue

        key, _, value = stripped.partition(":")
        key, value = key.strip(), value.strip()
        if not key:
            errors.append(f"line {lineno}: empty key")
            continue

        if value == "":
            child: dict = {}
            container[key] = child
            stack.append((indent, child))
            pending = (container, key, indent)
            list_indent = None
        elif value.startswith("["):
            # Flow list, as in the documented `bundles: [<bundle>, ...]`
            # schematic. Parse the simple comma-separated form; anything
            # else starting with `[` is reported, not guessed at.
            if not value.endswith("]"):
                errors.append(f"line {lineno}: unterminated flow list")
                container[key] = _scalar(value)
            else:
                inner = value[1:-1].strip()
                entries = (
                    []
                    if not inner
                    else [_scalar(entry) for entry in inner.split(",")]
                )
                if any(entry is None or not str(entry).strip() for entry in entries):
                    errors.append(f"line {lineno}: malformed flow list")
                container[key] = entries
            pending = None
            list_indent = None
        else:
            container[key] = _scalar(value)
            pending = None
            list_indent = None

    return root, errors


def parse_simple_yaml(text: str) -> dict:
    """Parse the YAML subset this project uses. Malformed lines are dropped.

    Kept for callers that only need the parsed value. Validating callers
    use parse_simple_yaml_with_errors so malformed lines fail closed.
    """
    data, _ = parse_simple_yaml_with_errors(text)
    return data


def read_frontmatter_with_errors(path: Path) -> tuple[dict, list[str]]:
    """Read frontmatter, reporting malformed lines and unterminated blocks.

    A file without an opening fence reports no parse error here; the
    missing-key checks downstream report the absence.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return {}, []
    if not text.startswith("---"):
        return {}, []
    end = text.find("\n---", 3)
    if end == -1:
        return {}, ["unterminated frontmatter"]
    return parse_simple_yaml_with_errors(text[3:end], first_line=2)


def read_frontmatter(path: Path) -> dict:
    meta, _ = read_frontmatter_with_errors(path)
    return meta


def walk_dir(path: Path) -> list[Path]:
    if not path.is_dir():
        return []
    return [
        child
        for child in sorted(path.rglob("*"))
        if child.is_file() and not any(part in SKIP_DIRS for part in child.parts)
    ]


def assets_base(root: Path, payload_mode: bool) -> Path:
    """The directory that holds rules/, skills/, prompts/, and agents/."""
    return root / "agents" if payload_mode else root / ".agents"


def optional_base(root: Path) -> Path | None:
    """The opt-in bundle root, when it exists."""
    path = root / "optional"
    return path if path.is_dir() else None


def optional_bundles(root: Path) -> list[Path]:
    """Return the optional bundle directories, sorted."""
    optional = optional_base(root)
    if optional is None:
        return []
    return sorted(
        child
        for child in optional.iterdir()
        if child.is_dir() and child.name not in SKIP_DIRS
    )


def asset_bases(root: Path, payload_mode: bool) -> list[tuple[Path, bool]]:
    """Return (base, is_optional) pairs to scan.

    Each optional bundle is its own asset root. Optional bundles are checked
    for layout, naming, frontmatter, and references. They are exempt from
    genericity and self-sync because they exist to hold platform and stack
    assets on purpose.
    """
    bases = [(assets_base(root, payload_mode), False)]
    if payload_mode:
        bases.extend((bundle, True) for bundle in optional_bundles(root))
    return bases


def resolve_reference(
    root: Path,
    reference: str,
    payload_mode: bool,
    is_optional: bool = False,
    base: Path | None = None,
) -> Path:
    """Map a .agents/ reference to the file that should exist.

    An optional asset may point at a core asset or at a file in its own
    bundle. The core tree is checked first, then the bundle root.
    """
    if not payload_mode:
        return root / reference
    if reference == ".agents/AGENTS.md":
        return root / "agents" / "AGENTS.md"
    if reference.startswith(".agents/"):
        relative = reference[len(".agents/"):]
        candidate = root / "agents" / relative
        if not candidate.exists():
            if is_optional and base is not None:
                alternative = base / relative
                if alternative.exists():
                    return alternative
            alternative = root / "optional" / relative
            if alternative.exists():
                return alternative
        return candidate
    return root / reference


def payload_target(relative: str) -> str:
    if relative == "AGENTS.md":
        return "AGENTS.md"
    return f".agents/{relative}"


def git_output(root: Path, *args: str) -> str | None:
    """Run a read-only git command in the repository. None on failure."""
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
            # Git writes UTF-8. The default text encoding is the locale
            # encoding, which is cp1252 on Windows and cannot decode it.
            encoding="utf-8",
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    return result.stdout


def recorded_config(root: Path) -> dict:
    """Read .agents/config.yaml once. Empty dict when absent or unreadable."""
    path = root / ".agents" / "config.yaml"
    if not path.is_file():
        return {}
    try:
        return parse_simple_yaml(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return {}


def recorded_trees(root: Path, data: dict) -> tuple[str | None, str | None]:
    """Return (agents.tree, optional.tree) from the recorded config."""
    agents = data.get("agents") or {}
    optional = data.get("optional") or {}
    agents_tree = agents.get("tree") or None
    optional_tree = optional.get("tree") or None
    return (
        str(agents_tree) if agents_tree is not None else None,
        str(optional_tree) if optional_tree is not None else None,
    )


# --- checks ----------------------------------------------------------------


def check_structure(root: Path, payload_mode: bool):
    findings = []
    if payload_mode:
        payload = root / "agents"
        if not payload.is_dir():
            findings.append((Path("agents"), "error", "missing payload directory"))
            return findings
        for name in ("rules", "skills", "prompts", "agents", "references", "scripts"):
            if not (payload / name).is_dir():
                findings.append((Path(f"agents/{name}"), "warning", "missing directory"))
        optional = optional_base(root)
        if optional is not None:
            index = optional / "README.md"
            if not index.is_file():
                findings.append((Path("optional/README.md"), "error", "missing"))
            manifest_path = optional / "bundles.json"
            dependencies: dict[str, set[str]] = {}
            if not manifest_path.is_file():
                findings.append((Path("optional/bundles.json"), "error", "missing"))
            else:
                try:
                    manifest_data = json.loads(
                        manifest_path.read_text(encoding="utf-8")
                    )
                except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
                    findings.append(
                        (
                            Path("optional/bundles.json"),
                            "error",
                            f"invalid JSON: {error}",
                        )
                    )
                    manifest_data = {}
                entries = (
                    manifest_data.get("dependencies", {})
                    if isinstance(manifest_data, dict)
                    else None
                )
                if not isinstance(entries, dict):
                    findings.append(
                        (
                            Path("optional/bundles.json"),
                            "error",
                            "missing dependencies object",
                        )
                    )
                    entries = {}
                for name, value in entries.items():
                    if isinstance(value, str):
                        names = [value]
                    elif isinstance(value, list) and all(
                        isinstance(item, str) for item in value
                    ):
                        names = value
                    else:
                        findings.append(
                            (
                                Path("optional/bundles.json"),
                                "error",
                                "dependency must be a name or a list of names: "
                                f"{name}",
                            )
                        )
                        continue
                    dependencies[name] = set(names)
            for child in optional.iterdir():
                if child.is_file() and child.name not in ("README.md", "bundles.json"):
                    findings.append(
                        (
                            child.relative_to(root),
                            "warning",
                            "unexpected file at optional root",
                        )
                    )
            for bundle in optional_bundles(root):
                relative = bundle.relative_to(root)
                if not (bundle / "README.md").is_file():
                    findings.append(
                        (relative, "warning", "missing bundle README.md")
                    )
                asset_dirs = [
                    name
                    for name in ("skills", "prompts", "agents", "references")
                    if (bundle / name).is_dir()
                ]
                if not asset_dirs:
                    findings.append(
                        (relative, "warning", "bundle has no asset directory")
                    )
                for child in bundle.iterdir():
                    if child.is_dir() and child.name not in {
                        "skills",
                        "prompts",
                        "agents",
                        "references",
                    }:
                        findings.append(
                            (
                                child.relative_to(root),
                                "warning",
                                "unexpected bundle directory",
                            )
                        )
            directories = {bundle.name for bundle in optional_bundles(root)}
            for name, names in sorted(dependencies.items()):
                if name not in directories:
                    findings.append(
                        (
                            Path("optional/bundles.json"),
                            "error",
                            f"dependency source has no directory: {name}",
                        )
                    )
                for target in sorted(names):
                    if target not in directories:
                        findings.append(
                            (
                                Path("optional/bundles.json"),
                                "error",
                                f"dependency target has no directory: {target}",
                            )
                        )
        return findings

    if not (root / "AGENTS.md").is_file():
        findings.append((Path("AGENTS.md"), "error", "missing"))
    if not (root / ".agents").is_dir():
        findings.append((Path(".agents"), "error", "missing directory"))
    if not (root / ".agents" / "config.yaml").is_file():
        findings.append((Path(".agents/config.yaml"), "error", "missing"))
    for name in ("rules", "skills", "prompts", "agents", "references", "scripts"):
        if not (root / ".agents" / name).is_dir():
            findings.append((Path(f".agents/{name}"), "warning", "missing directory"))
    return findings


def check_naming(root: Path, payload_mode: bool):
    findings = []
    seen: dict[str, dict[str, list[Path]]] = {}

    for base, _ in asset_bases(root, payload_mode):
        for path in walk_dir(base / "skills"):
            if path.name != "SKILL.md":
                continue
            directory = path.parent.name
            if not KEBAB.match(directory):
                findings.append(
                    (path, "error", f"skill directory '{directory}' is not <verb>-<noun>")
                )
            declared = read_frontmatter(path).get("name")
            if declared and declared != directory:
                findings.append(
                    (path, "error", f"name '{declared}' does not match directory '{directory}'")
                )
            if declared:
                seen.setdefault("skill", {}).setdefault(str(declared), []).append(path)

        for path in walk_dir(base / "agents"):
            if not path.name.endswith(".agent.md"):
                findings.append((path, "error", "agent file must end with .agent.md"))
                continue
            stem = path.name[: -len(".agent.md")]
            if not KEBAB.match(stem):
                findings.append(
                    (path, "error", f"agent name '{stem}' is not <workflow>-<actor>")
                )
            declared = read_frontmatter(path).get("name")
            if declared and declared != stem:
                findings.append(
                    (path, "error", f"name '{declared}' does not match filename '{stem}'")
                )
            if declared:
                seen.setdefault("agent", {}).setdefault(str(declared), []).append(path)

        for path in walk_dir(base / "prompts"):
            if not path.name.endswith(".prompt.md"):
                findings.append((path, "error", "prompt file must end with .prompt.md"))

        for path in walk_dir(base / "rules"):
            if not path.name.endswith(".rule.md"):
                findings.append((path, "error", "rule file must end with .rule.md"))

        for path in walk_dir(base / "references"):
            if not path.name.endswith(".reference.md"):
                findings.append(
                    (path, "error", "reference file must end with .reference.md")
                )

    for kind, mapping in seen.items():
        for name, paths in mapping.items():
            if len(paths) > 1:
                findings.append((paths[1], "error", f"duplicate {kind} name '{name}'"))

    return findings


def check_frontmatter(root: Path, payload_mode: bool):
    findings = []

    for base, _ in asset_bases(root, payload_mode):
        for path in walk_dir(base / "skills"):
            if path.name != "SKILL.md":
                continue
            meta, parse_errors = read_frontmatter_with_errors(path)
            for error in parse_errors:
                findings.append((path, "error", f"malformed frontmatter: {error}"))
            for key in ("name", "description"):
                if not meta.get(key):
                    findings.append((path, "error", f"missing frontmatter '{key}'"))
            for key in sorted(FORBIDDEN_FRONTMATTER):
                if key in meta:
                    findings.append(
                        (path, "error", f"frontmatter must not declare '{key}'")
                    )

        for path in walk_dir(base / "agents"):
            if not path.name.endswith(".agent.md"):
                continue
            meta, parse_errors = read_frontmatter_with_errors(path)
            for error in parse_errors:
                findings.append((path, "error", f"malformed frontmatter: {error}"))
            for key in ("name", "description"):
                if not meta.get(key):
                    findings.append((path, "error", f"missing frontmatter '{key}'"))
            for key in ("scope", "inputs", "outputs"):
                if not meta.get(key):
                    findings.append((path, "error", f"missing frontmatter '{key}'"))
            for key in sorted(FORBIDDEN_FRONTMATTER):
                if key in meta:
                    findings.append(
                        (path, "error", f"frontmatter must not declare '{key}'")
                    )

    return findings


def check_markdown_lists(root: Path, payload_mode: bool):
    """Ordered lists use 1. for every item, per the markdown rule.

    Lines inside fenced code blocks are not Markdown lists, so they are
    skipped. A fence opens with three or more backticks or tildes and
    closes with the same character, repeated at least as many times.
    """
    findings = []
    for base, _ in asset_bases(root, payload_mode):
        for path in walk_dir(base):
            if path.suffix != ".md":
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            fence: tuple[str, int] | None = None
            for number, line in enumerate(text.splitlines(), start=1):
                opener = FENCE.match(line)
                if fence is not None:
                    if opener is not None:
                        marker = opener.group(1)
                        if (
                            marker[0] == fence[0]
                            and len(marker) >= fence[1]
                            and line.strip() == marker
                        ):
                            fence = None
                    continue
                if opener is not None:
                    fence = (opener.group(1)[0], len(opener.group(1)))
                    continue
                if EXPLICIT_ORDER.match(line):
                    findings.append(
                        (path, "error", f"ordered list must use '1.' on line {number}")
                    )
    return findings


def check_references(root: Path, payload_mode: bool):
    findings = []
    for base, is_optional in asset_bases(root, payload_mode):
        for path in walk_dir(base):
            if path.suffix != ".md":
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            for match in REFERENCE.finditer(text):
                reference = match.group(0).rstrip(".,;:)`'\"")
                if reference in REFERENCE_EXEMPT:
                    continue
                if reference.startswith(REFERENCE_EXEMPT_PREFIXES):
                    continue
                if not resolve_reference(
                    root, reference, payload_mode, is_optional, base
                ).exists():
                    findings.append(
                        (path, "error", f"reference not found: {reference}")
                    )
    return findings


def check_secrets(root: Path, payload_mode: bool):
    findings = []
    for base, _ in asset_bases(root, payload_mode):
        for path in walk_dir(base):
            if path.suffix not in TEXT_SUFFIXES:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            for pattern, label in SECRETS:
                if re.search(pattern, text):
                    findings.append((path, "error", f"possible secret: {label}"))
    return findings


def check_config(root: Path, payload_mode: bool):
    findings = []
    path = root / ".agents" / "config.yaml"
    if not path.is_file():
        return findings
    try:
        config_text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        findings.append((path, "error", "cannot read config"))
        return findings
    data, parse_errors = parse_simple_yaml_with_errors(config_text)
    for error in parse_errors:
        findings.append((path, "error", f"malformed config: {error}"))

    agents = data.get("agents")
    if not isinstance(agents, dict):
        findings.append((path, "error", "missing 'agents' section"))
        return findings

    if not agents.get("upstream"):
        findings.append((path, "error", "missing agents.upstream"))

    commit = agents.get("commit") or None
    tree = agents.get("tree") or None
    if not commit and not tree:
        findings.append((path, "error", "missing agents.commit or agents.tree"))
    if commit is not None and not COMMIT.match(str(commit)):
        findings.append(
            (path, "error", "agents.commit must be 40 lowercase hex characters")
        )
    if tree is not None and not COMMIT.match(str(tree)):
        findings.append(
            (path, "error", "agents.tree must be 40 lowercase hex characters")
        )

    exclude = agents.get("exclude")
    if exclude is not None and not isinstance(exclude, list):
        findings.append((path, "warning", "agents.exclude must be a list"))
    elif isinstance(exclude, list):
        for entry in exclude:
            if not isinstance(entry, str):
                findings.append(
                    (path, "warning", "agents.exclude entries must be strings")
                )
            elif entry.startswith("/") or ".." in entry.split("/"):
                findings.append(
                    (path, "error", f"exclude entry escapes the repository: {entry}")
                )

    optional = data.get("optional")
    if optional is not None:
        if not isinstance(optional, dict):
            findings.append((path, "error", "optional must be a mapping"))
        else:
            bundles = optional.get("bundles")
            if bundles is not None:
                if not isinstance(bundles, list):
                    findings.append(
                        (path, "error", "optional.bundles must be a list")
                    )
                else:
                    # Bundles on disk in payload mode supplement the index
                    # set, so a bundle shipped in optional/ is known even
                    # before its index row lands in this validator copy.
                    known_bundles = KNOWN_OPTIONAL_BUNDLES | {
                        bundle.name for bundle in optional_bundles(root)
                    }
                    seen: set[str] = set()
                    for entry in bundles:
                        if not isinstance(entry, str):
                            findings.append(
                                (
                                    path,
                                    "error",
                                    "optional.bundles entries must be strings",
                                )
                            )
                        elif (
                            not entry
                            or entry in (".", "..")
                            or "/" in entry
                            or "\\" in entry
                        ):
                            findings.append(
                                (
                                    path,
                                    "error",
                                    f"optional bundle name escapes the repository: {entry}",
                                )
                            )
                        elif entry in seen:
                            findings.append(
                                (
                                    path,
                                    "error",
                                    f"duplicate optional bundle: {entry}",
                                )
                            )
                        else:
                            seen.add(entry)
                            if entry not in known_bundles:
                                findings.append(
                                    (
                                        path,
                                        "error",
                                        f"unknown optional bundle: {entry}",
                                    )
                                )
                    if all(isinstance(entry, str) for entry in bundles) and (
                        list(bundles) != sorted(bundles)
                    ):
                        findings.append(
                            (path, "error", "optional.bundles is not sorted")
                        )
                    # No pairing invariant: forge installs alone (its skills
                    # degrade to the local path or ask the user), and a
                    # provider bundle may be recorded without forge. Bundle
                    # dependencies are resolved at install time and guarded
                    # at removal time; the recorded set itself is shape-
                    # checked only (known, sorted, tree present).

            optional_tree = optional.get("tree") or None
            if optional_tree is not None and not COMMIT.match(str(optional_tree)):
                findings.append(
                    (path, "error", "optional.tree must be 40 lowercase hex characters")
                )
            if bundles and optional_tree is None:
                findings.append(
                    (
                        path,
                        "error",
                        "optional.bundles is set but optional.tree is missing",
                    )
                )

    linting = data.get("linting")
    if linting is not None:
        if not isinstance(linting, dict):
            findings.append((path, "error", "linting must be a mapping"))
        elif not linting:
            findings.append(
                (
                    path,
                    "error",
                    "linting section is empty; record tree, ci, and pm or remove it",
                )
            )
        else:
            for key in sorted(linting):
                if key not in ("tree", "ci", "pm"):
                    findings.append(
                        (path, "error", f"unknown linting key: {key}")
                    )
            linting_ci = linting.get("ci")
            if linting_ci is not None and linting_ci not in LINTING_CI_VALUES:
                findings.append(
                    (path, "error", f"unknown linting.ci: {linting_ci}")
                )
            linting_pm = linting.get("pm")
            if linting_pm is not None and linting_pm not in LINTING_PM_VALUES:
                findings.append(
                    (path, "error", f"unknown linting.pm: {linting_pm}")
                )
            linting_tree = linting.get("tree") or None
            if linting_tree is not None and not COMMIT.match(str(linting_tree)):
                findings.append(
                    (
                        path,
                        "error",
                        "linting.tree must be 40 lowercase hex characters",
                    )
                )
            adopted = linting_ci not in (None, "none") or linting_pm not in (
                None,
                "none",
            )
            if adopted and linting_tree is None:
                findings.append(
                    (
                        path,
                        "error",
                        "linting.ci or linting.pm is set but linting.tree is missing",
                    )
                )

    # The recorded trees must come from the recorded commit. Git is the only
    # source that can prove provenance, so this runs in payload mode, where
    # the repository and its history are present. Installed trees are
    # checked with shapes above only; their provenance is not provable
    # without the upstream clone. When the recorded commit is unreachable,
    # provenance cannot be checked; the recorded tree remains the usable
    # base.
    if payload_mode and commit is not None and COMMIT.match(str(commit)):
        commit_text = str(commit)
        reachable = git_output(
            root, "cat-file", "-e", f"{commit_text}^{{commit}}"
        ) is not None
        if reachable and tree is not None and COMMIT.match(str(tree)):
            actual = git_output(root, "rev-parse", f"{commit_text}:agents")
            if actual is None:
                findings.append(
                    (
                        path,
                        "error",
                        "agents.commit has no agents tree",
                    )
                )
            elif actual.strip() != str(tree):
                findings.append(
                    (
                        path,
                        "error",
                        "agents.tree does not match agents.commit",
                    )
                )
        if (
            reachable
            and isinstance(optional, dict)
        ):
            optional_tree = optional.get("tree") or None
            if optional_tree is not None and COMMIT.match(str(optional_tree)):
                actual = git_output(root, "rev-parse", f"{commit_text}:optional")
                if actual is None:
                    findings.append(
                        (
                            path,
                            "error",
                            "agents.commit has no optional tree",
                        )
                    )
                elif actual.strip() != str(optional_tree):
                    findings.append(
                        (
                            path,
                            "error",
                            "optional.tree does not match agents.commit",
                        )
                    )

    return findings


def _strip_jsonc_comments(text: str) -> str:
    """Remove ``//`` comments that sit outside strings from JSONC text."""
    out: list[str] = []
    in_string = False
    escaped = False
    index = 0
    while index < len(text):
        char = text[index]
        if in_string:
            out.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue
        if char == '"':
            in_string = True
            out.append(char)
            index += 1
            continue
        if char == "/" and text[index + 1 : index + 2] == "/":
            while index < len(text) and text[index] != "\n":
                index += 1
            continue
        out.append(char)
        index += 1
    return "".join(out)


def _load_json_file(path: Path, *, jsonc: bool = False):
    """Parse a JSON file, optionally stripping JSONC comments.

    None means the file is unreadable or malformed. Callers that need
    to distinguish those cases check existence first.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    if jsonc:
        text = _strip_jsonc_comments(text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _check_linting_installed(root: Path):
    """In installed mode, recorded linting components must be on disk.

    A recorded component whose files are missing has drifted from the
    recorded linting tree. Missing CI or tooling breaks the checks
    outright, so those are errors; a missing config or hook only
    weakens them, so those are warnings.
    """
    findings = []
    linting = recorded_config(root).get("linting") or {}
    if not isinstance(linting, dict):
        return findings

    if linting.get("ci") == "github":
        workflow = Path(".github/workflows/agents-lint.yml")
        if not (root / workflow).is_file():
            findings.append(
                (workflow, "error", "linting.ci is github but the workflow is missing")
            )

    pm = linting.get("pm")
    if pm in ("bun", "npm"):
        package_path = root / "package.json"
        if not package_path.is_file():
            findings.append(
                (
                    Path("package.json"),
                    "error",
                    f"linting.pm is {pm} but package.json is missing",
                )
            )
        else:
            package = _load_json_file(package_path)
            if not isinstance(package, dict):
                findings.append(
                    (Path("package.json"), "error", "package.json is not valid JSON")
                )
            else:
                dev_deps = package.get("devDependencies") or {}
                if not isinstance(dev_deps, dict):
                    dev_deps = {}
                for dep in LINTING_REQUIRED_DEV_DEPS:
                    if dep not in dev_deps:
                        findings.append(
                            (
                                Path("package.json"),
                                "error",
                                f"package.json is missing the {dep} devDependency",
                            )
                        )
        for relative in (
            "prettier.config.ts",
            ".markdownlint-cli2.jsonc",
            "lint-staged.config.ts",
            ".prettierignore",
            ".husky/pre-commit",
        ):
            if not (root / relative).is_file():
                findings.append(
                    (Path(relative), "warning", f"linting file missing: {relative}")
                )
    return findings


def _check_linting_parity(root: Path):
    """In payload mode, linting/ templates must match the root configs.

    The templates ship verbatim to consumers, so this repository's
    root files are the source the templates are copied from. Drift
    here would ship different rules than this repository enforces.
    """
    findings = []
    linting_dir = root / "linting"
    if not linting_dir.is_dir():
        return findings

    for relative in LINTING_TEMPLATE_FILES:
        if not (linting_dir / relative).is_file():
            findings.append(
                (
                    Path("linting") / relative,
                    "error",
                    f"missing linting template: linting/{relative}",
                )
            )

    for relative in ("prettier.config.ts", "lint-staged.config.ts", ".husky/pre-commit"):
        template = linting_dir / relative
        source = root / relative
        if template.is_file() and source.is_file():
            if template.read_bytes() != source.read_bytes():
                findings.append(
                    (
                        Path("linting") / relative,
                        "error",
                        f"linting/{relative} differs from {relative}",
                    )
                )

    template_pkg_path = linting_dir / "package.json"
    root_pkg_path = root / "package.json"
    if template_pkg_path.is_file() and root_pkg_path.is_file():
        template_pkg = _load_json_file(template_pkg_path)
        root_pkg = _load_json_file(root_pkg_path)
        if not isinstance(template_pkg, dict) or not isinstance(root_pkg, dict):
            findings.append(
                (Path("linting/package.json"), "error", "linting package.json is not valid JSON")
            )
        else:
            if template_pkg.get("devDependencies") != root_pkg.get("devDependencies"):
                findings.append(
                    (
                        Path("linting/package.json"),
                        "error",
                        "linting/package.json devDependencies differ from package.json",
                    )
                )
            template_prepare = (template_pkg.get("scripts") or {}).get("prepare")
            root_prepare = (root_pkg.get("scripts") or {}).get("prepare")
            if template_prepare != root_prepare:
                findings.append(
                    (
                        Path("linting/package.json"),
                        "error",
                        "linting/package.json prepare script differs from package.json",
                    )
                )
            lock_path = linting_dir / "bun.lock"
            if lock_path.is_file():
                try:
                    lock_text = lock_path.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError):
                    lock_text = ""
                for dep, version in sorted(
                    (root_pkg.get("devDependencies") or {}).items()
                ):
                    if f'"{dep}": "{version}"' not in lock_text:
                        findings.append(
                            (
                                Path("linting/bun.lock"),
                                "error",
                                f"linting/bun.lock does not pin {dep} {version}",
                            )
                        )

    template_md_path = linting_dir / ".markdownlint-cli2.jsonc"
    root_md_path = root / ".markdownlint-cli2.jsonc"
    if template_md_path.is_file() and root_md_path.is_file():
        if _load_json_file(template_md_path, jsonc=True) != _load_json_file(
            root_md_path, jsonc=True
        ):
            findings.append(
                (
                    Path("linting/.markdownlint-cli2.jsonc"),
                    "error",
                    "linting/.markdownlint-cli2.jsonc differs from .markdownlint-cli2.jsonc",
                )
            )

    template_ignore = linting_dir / ".prettierignore"
    root_ignore = root / ".prettierignore"
    if template_ignore.is_file() and root_ignore.is_file():
        def _ignore_lines(path: Path) -> set[str]:
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeDecodeError):
                return set()
            return {
                line.strip()
                for line in lines
                if line.strip() and not line.strip().startswith("#")
            }

        for line in sorted(_ignore_lines(template_ignore) - _ignore_lines(root_ignore)):
            findings.append(
                (
                    Path("linting/.prettierignore"),
                    "error",
                    f"linting/.prettierignore line is missing from .prettierignore: {line}",
                )
            )
    return findings


def check_linting(root: Path, payload_mode: bool):
    if payload_mode:
        return _check_linting_parity(root)
    return _check_linting_installed(root)


def check_self_sync(root: Path, payload_mode: bool):
    """In payload mode, the installed copy must match the recorded payload tree.

    Every path at the recorded commit's `agents/` tree must have an identical
    installed copy. Missing or stale copies are errors. When git data is
    unavailable, fall back to comparing installed copies against the payload
    on disk, so the check still catches drift in a plain file tree.

    The installed copy therefore matches the payload tree named by
    `agents.tree` in `.agents/config.yaml`, which may lag the payload on
    disk until the next sync.
    """
    findings = []
    if not payload_mode:
        return findings
    payload = root / "agents"
    if not (root / ".agents").is_dir():
        return findings

    data = recorded_config(root)
    agents_tree, _ = recorded_trees(root, data)

    recorded = None
    if agents_tree is not None and COMMIT.match(agents_tree):
        recorded = git_output(
            root, "ls-tree", "-r", "-z", "--name-only", agents_tree
        )

    if recorded is not None:
        for relative in recorded.split("\0"):
            if not relative:
                continue
            target = payload_target(relative)
            candidate = root / target
            if not candidate.is_file():
                findings.append((Path("agents") / relative, "error", f"self-sync missing: {target}"))
                continue
            upstream = git_output(root, "show", f"{agents_tree}:{relative}")
            if upstream is None:
                findings.append((candidate, "error", f"self-sync unreadable upstream: {target}"))
            elif candidate.read_bytes() != upstream.encode("utf-8"):
                findings.append((Path("agents") / relative, "error", f"self-sync stale: {target}"))
        return findings

    for path in walk_dir(payload):
        target = payload_target(path.relative_to(payload).as_posix())
        candidate = root / target
        if not candidate.is_file():
            findings.append((path, "error", f"self-sync missing: {target}"))
        elif candidate.read_bytes() != path.read_bytes():
            findings.append((path, "error", f"self-sync stale: {target}"))
    return findings


def check_genericity(root: Path, payload_mode: bool):
    findings = []
    payload = root / "agents"
    if not payload.is_dir():
        return findings

    for path in walk_dir(payload):
        if path.suffix not in TEXT_SUFFIXES:
            continue
        if path.relative_to(payload).as_posix() in GENERICITY_EXEMPT:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue

        for pattern in DENYLIST:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                line = text.count("\n", 0, match.start()) + 1
                findings.append(
                    (
                        path,
                        "error",
                        f"repository-specific term '{match.group(0)}' on line {line}",
                    )
                )

        for pattern in ABSOLUTE_PATHS:
            for match in re.finditer(pattern, text):
                line = text.count("\n", 0, match.start()) + 1
                findings.append((path, "error", f"absolute path on line {line}"))

    # The linting/ templates ship to consumers too, so the same
    # genericity scan applies to them.
    linting = root / "linting"
    if linting.is_dir():
        for path in walk_dir(linting):
            if path.suffix not in TEXT_SUFFIXES:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            for pattern in DENYLIST:
                for match in re.finditer(pattern, text, re.IGNORECASE):
                    line = text.count("\n", 0, match.start()) + 1
                    findings.append(
                        (
                            path,
                            "error",
                            f"repository-specific term '{match.group(0)}' on line {line}",
                        )
                    )
            for pattern in ABSOLUTE_PATHS:
                for match in re.finditer(pattern, text):
                    line = text.count("\n", 0, match.start()) + 1
                    findings.append(
                        (path, "error", f"absolute path on line {line}")
                    )

    return findings


def check_payload(root: Path, payload_mode: bool):
    findings = []
    payload = root / "agents"
    if not payload.is_dir():
        return findings

    seen: dict[str, str] = {}
    for base, is_optional in asset_bases(root, payload_mode):
        for path in walk_dir(base):
            if is_optional and path.parent == base and path.name == "README.md":
                continue
            target = payload_target(path.relative_to(base).as_posix())
            key = target.lower()
            if key in seen:
                findings.append(
                    (path, "error", f"target '{target}' collides with '{seen[key]}'")
                )
            seen[key] = target
            if path.stat().st_size == 0:
                findings.append((path, "warning", "empty file"))

    return findings


# --- duplicate prose -------------------------------------------------------
#
# The same paragraph maintained in two files is a second source of truth:
# the copies drift when only one changes. This check reports normalized
# Markdown paragraphs of at least DUPLICATE_PROSE_MIN_WORDS words that occur
# more than once anywhere in the repository, as warnings. Warning-first:
# trees that predate the check stay usable, and each hit is triaged by
# keeping one canonical copy and linking to it, or by recording an
# intentional variant in the exemption set below.
#
# The check is exact after normalization, so it catches verbatim copies
# only. The same information in different words is a semantic judgment;
# the align-assets skill owns that pass.

DUPLICATE_PROSE_MIN_WORDS = 10

# Files the scan never reads. The changelog is a historical record, not
# maintained prose. The asset catalog is generated from the payload, so
# its repeated triggers are derived copies, not a second source.
DUPLICATE_PROSE_SKIP_FILES = {"CHANGELOG.md", "docs/asset-catalog.md"}

# Intentional verbatim boilerplate, with the reason each text may repeat.
# Keep this set small: a new entry needs a reason the copies cannot drift
# into conflicting information.
_DUPLICATE_PROSE_EXEMPT_TEXTS = (
    # Required prompt-linkage boilerplate in every skill that has a prompt.
    "Use that prompt when you want a short reusable invocation for this "
    "workflow. Treat this skill as the procedural source of truth and keep "
    "the prompt concise.",
    # Shared routing line in the two written-audit skills.
    "For a conversational gap review, use "
    "`.agents/skills/conduct-interview/SKILL.md` instead. "
    "This skill is a written audit.",
    # Shared output-format sentences in the sibling spec skills.
    "A consolidated findings list is allowed only when the user asks for a "
    "full audit or a written review.",
    "Report the document path or draft, the open questions, and the "
    "standards that were applied.",
    # Shared template guidance in the sibling spec templates.
    "Adapt the sections to the topic. Omit a section only when it is "
    "clearly not applicable.",
    "Number the decisions that are still open. Remove this section when no "
    "question remains.",
)


def _normalize_prose(text: str) -> str:
    """Normalize Markdown prose so verbatim copies compare equal.

    Links collapse to their text, list and heading markers are dropped,
    and case, emphasis, and line wrapping are ignored.
    """
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", " ", text)
    lines = []
    for line in text.splitlines():
        line = re.sub(r"^\s{0,3}(?:#{1,6}\s+|[-*+]\s+|\d+\.\s+)", "", line)
        lines.append(line)
    text = " ".join(lines).replace("`", " ").replace("*", " ").replace("_", " ")
    return re.sub(r"\s+", " ", text).strip().lower().strip(" .")


def _prose_blocks(text: str) -> list[tuple[int, str]]:
    """Yield (first line, normalized text) for each prose paragraph.

    Frontmatter and fenced code blocks are skipped. Table blocks are
    skipped: generated and parallel tables repeat row text by design.
    """
    lines = text.splitlines()
    start = 0
    if lines and lines[0].strip() == "---":
        for index in range(1, len(lines)):
            if lines[index].strip() == "---":
                start = index + 1
                break

    blocks: list[tuple[int, str]] = []
    buffer: list[str] = []
    buffer_start = 0
    in_fence = False

    def flush() -> None:
        if buffer and not buffer[0].lstrip().startswith("|"):
            blocks.append((buffer_start, _normalize_prose("\n".join(buffer))))
        buffer.clear()

    for offset in range(start, len(lines)):
        line = lines[offset]
        if line.lstrip().startswith("```"):
            flush()
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not line.strip():
            flush()
            continue
        if not buffer:
            buffer_start = offset + 1
        buffer.append(line)
    flush()
    return blocks


def _scan_display(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def check_duplicate_prose(root: Path, payload_mode: bool):
    """Report verbatim paragraphs maintained in more than one place.

    The scan covers every canonical Markdown file in the repository. In
    payload mode the installed `.agents/` mirror and the root `AGENTS.md`
    mirror are skipped, because `check_self_sync` already requires those
    copies to be identical. Session notes are scratch state, not
    maintained prose, and are skipped in both modes.
    """
    findings = []
    occurrences: dict[str, list[tuple[Path, int]]] = {}
    exempt = {_normalize_prose(text) for text in _DUPLICATE_PROSE_EXEMPT_TEXTS}

    for path in walk_dir(root):
        if path.suffix != ".md":
            continue
        relative = path.relative_to(root).as_posix()
        if relative in DUPLICATE_PROSE_SKIP_FILES:
            continue
        if relative.startswith(".agents/sessions/"):
            continue
        if payload_mode and (
            relative.startswith(".agents/") or relative == "AGENTS.md"
        ):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for lineno, normalized in _prose_blocks(text):
            if len(normalized.split()) < DUPLICATE_PROSE_MIN_WORDS:
                continue
            occurrences.setdefault(normalized, []).append((path, lineno))

    for normalized, found in occurrences.items():
        if len(found) < 2 or normalized in exempt:
            continue
        # Optional bundles install on their own, so a paragraph repeated
        # only inside optional/ is bundle self-containment, not a second
        # repository source of truth. Mixed core/bundle copies still warn.
        if all(
            _scan_display(root, path).startswith("optional/")
            for path, _ in found
        ):
            continue
        first_path, first_line = found[0]
        for path, lineno in found[1:]:
            findings.append(
                (
                    path,
                    "warning",
                    f"duplicate prose ({len(normalized.split())} words) "
                    f"also at {_scan_display(root, first_path)}:{first_line}; "
                    "keep one canonical copy and link to it",
                )
            )
    return findings


# --- reference cycles ------------------------------------------------------
#
# A runtime reference occurs when an asset names a second asset by its
# installed `.agents/` path. Discovery edges (a prompt and its skill
# linking to each other) may cycle. Mandatory load/run edges and
# authority edges must not cycle: a cycle there can loop delegation or
# hide the owner of a decision. This check reports each remaining
# strongly connected group as a warning. Warning-first, like duplicate
# prose: record an accepted group below with its reason, or break the
# cycle by removing the back-link. See runtime-references.reference.md.

REFERENCE_CYCLE_ACCEPTED = {
    # Composition and contradiction skills name each other's scope.
    frozenset(
        {
            ".agents/skills/analyze-composition-conflicts/SKILL.md",
            ".agents/skills/detect-contradictions/SKILL.md",
        }
    ),
    # Sync skill, its summary template, and the onboarding flow cite
    # each other.
    frozenset(
        {
            ".agents/references/onboarding-flow.reference.md",
            ".agents/skills/sync-agents/SKILL.md",
            ".agents/skills/sync-agents/summary.template.md",
        }
    ),
    # Database bundle: agent, prompt, conventions, and plan skill cite
    # each other for discovery.
    frozenset(
        {
            ".agents/agents/schema-architect.agent.md",
            ".agents/prompts/plan-schema-change.prompt.md",
            ".agents/references/database-conventions.reference.md",
            ".agents/skills/plan-schema-change/SKILL.md",
        }
    ),
    # Issues bundle skills cross-reference each other for scope.
    frozenset(
        {
            ".agents/skills/create-issue/SKILL.md",
            ".agents/skills/enrich-issue/SKILL.md",
            ".agents/skills/review-issue/SKILL.md",
            ".agents/skills/triage-issue/SKILL.md",
        }
    ),
    # Review assets suite: umbrella skill loads subskills; subskills
    # and their prompts link back for discovery.
    frozenset(
        {
            ".agents/prompts/align-related-ai-assets.prompt.md",
            ".agents/prompts/review-ai-assets.prompt.md",
            ".agents/prompts/review-prompts.prompt.md",
            ".agents/prompts/review-skill.prompt.md",
            ".agents/prompts/validate-ai-assets.prompt.md",
            ".agents/skills/align-assets/SKILL.md",
            ".agents/skills/review-ai-assets/SKILL.md",
            ".agents/skills/review-prompts/SKILL.md",
            ".agents/skills/review-skill/SKILL.md",
            ".agents/skills/validate-ai-assets/SKILL.md",
        }
    ),
    # EARS and STE100 suite: both references, both review skills, the
    # interview skill, and the spec templates cite each other.
    frozenset(
        {
            ".agents/prompts/relentless-interview.prompt.md",
            ".agents/prompts/review-ears.prompt.md",
            ".agents/prompts/review-ste100.prompt.md",
            ".agents/references/asd-ste100.reference.md",
            ".agents/references/ears.reference.md",
            ".agents/skills/conduct-interview/SKILL.md",
            ".agents/skills/create-edd/edd-template.md",
            ".agents/skills/create-prd/prd-template.md",
            ".agents/skills/review-ears/SKILL.md",
            ".agents/skills/review-ste100/SKILL.md",
        }
    ),
}


def _installed_id(root: Path, path: Path, payload_mode: bool) -> str:
    relative = path.relative_to(root).as_posix()
    if not payload_mode:
        return relative
    if relative.startswith("agents/"):
        return ".agents/" + relative[len("agents/") :]
    if relative.startswith("optional/"):
        parts = relative.split("/", 2)
        if len(parts) == 3:
            return ".agents/" + parts[2]
    return relative


def _strongly_connected(groups_edges: dict[str, list[str]]) -> list[list[str]]:
    """Return groups with more than one node, plus self-loop groups."""
    visited: set[str] = set()
    order: list[str] = []
    for start in groups_edges:
        if start in visited:
            continue
        visited.add(start)
        stack = [(start, iter(groups_edges[start]))]
        while stack:
            node, edges = stack[-1]
            advanced = False
            for nxt in edges:
                if nxt not in visited:
                    visited.add(nxt)
                    stack.append((nxt, iter(groups_edges.get(nxt, []))))
                    advanced = True
                    break
            if not advanced:
                order.append(node)
                stack.pop()
    reverse: dict[str, set[str]] = {node: set() for node in groups_edges}
    for node, targets in groups_edges.items():
        for target in targets:
            reverse.setdefault(target, set()).add(node)
    seen: set[str] = set()
    groups: list[list[str]] = []
    for start in reversed(order):
        if start in seen:
            continue
        component: list[str] = []
        pending = [start]
        seen.add(start)
        while pending:
            node = pending.pop()
            component.append(node)
            for nxt in reverse.get(node, ()):
                if nxt not in seen:
                    seen.add(nxt)
                    pending.append(nxt)
        if len(component) > 1 or component[0] in groups_edges.get(
            component[0], []
        ):
            groups.append(component)
    return groups


def check_reference_cycles(root: Path, payload_mode: bool):
    """Report runtime reference cycles by installed `.agents/` path.

    The scan covers the same Markdown files as duplicate prose. In
    payload mode the installed `.agents/` mirror is skipped.
    """
    findings = []
    nodes: dict[str, Path] = {}
    texts: dict[str, str] = {}
    for path in walk_dir(root):
        if path.suffix != ".md":
            continue
        relative = path.relative_to(root).as_posix()
        if relative in DUPLICATE_PROSE_SKIP_FILES:
            continue
        if relative.startswith(".agents/sessions/"):
            continue
        # Consumer data is a leaf. It never routes work, so it cannot
        # take part in a runtime reference cycle.
        if relative.startswith(
            (".agents/context/", ".agents/docs/", ".agents/sessions/")
        ):
            continue
        if payload_mode and (
            relative.startswith(".agents/") or relative == "AGENTS.md"
        ):
            continue
        node = _installed_id(root, path, payload_mode)
        nodes.setdefault(node, path)
        try:
            texts[node] = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue

    edges: dict[str, list[str]] = {}
    for node, text in texts.items():
        edges[node] = sorted(
            {
                target.rstrip(".")
                for target in REFERENCE.findall(text)
                if target.rstrip(".") in nodes
            }
        )

    for component in _strongly_connected(edges):
        group = frozenset(component)
        if group in REFERENCE_CYCLE_ACCEPTED:
            continue
        # A prompt and its skill link to each other for discovery.
        if len(component) == 2:
            types = sorted(
                node.split("/")[1] if node.startswith(".agents/") else ""
                for node in component
            )
            if types == ["prompts", "skills"]:
                continue
        ordered = sorted(component)
        findings.append(
            (
                nodes[ordered[0]],
                "warning",
                "reference cycle: "
                + " -> ".join(ordered)
                + "; mandatory and authority references must be acyclic; "
                "see .agents/references/runtime-references.reference.md",
            )
        )
    return findings


# --- entry point -----------------------------------------------------------


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate an agents tree.")
    parser.add_argument("--root", default=".", help="repository root")
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    parser.add_argument("--quiet", action="store_true", help="report only failures")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    payload_mode = (root / "agents").is_dir()

    checks = [
        check_structure,
        check_naming,
        check_frontmatter,
        check_markdown_lists,
        check_references,
        check_secrets,
        check_config,
        check_linting,
        check_duplicate_prose,
        check_reference_cycles,
    ]
    if payload_mode:
        checks += [check_self_sync, check_genericity, check_payload]

    findings = []
    for check in checks:
        findings.extend(check(root, payload_mode))

    findings.sort(key=lambda item: (SEVERITY_ORDER.get(item[1], 9), str(item[0]), item[2]))

    errors = sum(1 for item in findings if item[1] == "error")
    warnings = sum(1 for item in findings if item[1] == "warning")

    for path, severity, message in findings:
        if args.quiet and severity != "error":
            continue
        print(f"{path}: {severity}: {message}")

    mode = "payload" if payload_mode else "installed"
    print(f"\n{mode} mode: {errors} error(s), {warnings} warning(s)")

    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
