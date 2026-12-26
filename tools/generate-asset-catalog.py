#!/usr/bin/env python3
"""Generate docs/asset-catalog.md from the core payload under agents/.

Standard library only. This tool is repository-local. It is not part of
the payload that sync installs into a consumer repository.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SKILL_REF = re.compile(r"\.agents/skills/([a-z0-9][a-z0-9-]*)/")
PROMPT_REF = re.compile(r"\.agents/prompts/([a-z0-9][a-z0-9-]*)\.prompt\.md")


def read_frontmatter(path: Path) -> dict[str, str]:
    """Return the flat name and description values from frontmatter."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    values: dict[str, str] = {}
    for line in text[3:end].splitlines():
        if ":" not in line or line.startswith((" ", "-", "#")):
            continue
        key, _, value = line.partition(":")
        values[key.strip()] = value.strip().strip("\"'")
    return values


def line_count(path: Path) -> int:
    return len(path.read_text(encoding="utf-8").splitlines())


def text_counts(text: str) -> dict[str, int]:
    """Return line, word, and character counts for *text*.

    Words are whitespace-separated tokens. Characters exclude whitespace.
    """
    return {
        "lines": len(text.splitlines()),
        "words": len(text.split()),
        "characters": sum(1 for char in text if not char.isspace()),
    }


def file_counts(path: Path) -> dict[str, int]:
    """Return the line, word, and character counts for the file at *path*."""
    return text_counts(path.read_text(encoding="utf-8"))


def word_count(path: Path) -> int:
    return file_counts(path)["words"]


def character_count(path: Path) -> int:
    """Return the number of non-whitespace characters in the file at *path*."""
    return file_counts(path)["characters"]


def skill_refs(text: str) -> list[str]:
    return sorted(set(SKILL_REF.findall(text)))


def prompt_refs(text: str) -> list[str]:
    return sorted(set(PROMPT_REF.findall(text)))


def prompt_title(path: Path) -> str:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return path.name.removesuffix(".prompt.md")


def cell(text: str) -> str:
    return text.replace("\n", " ").replace("|", r"\|").strip()


def names(values: list[str]) -> str:
    if not values:
        return "-"
    return ", ".join(f"`{value}`" for value in values)


def semantic_skills(review_path: Path) -> list[str]:
    """Return the skills listed under Semantic in review-ai-assets."""
    text = review_path.read_text(encoding="utf-8")
    start = text.find("### Semantic")
    end = text.find("### Behavioral", start + 1)
    if start == -1 or end == -1:
        return []
    return skill_refs(text[start:end])


def build_catalog(root: Path) -> str:
    payload = root / "agents"

    skills = []
    for path in sorted((payload / "skills").glob("*/SKILL.md")):
        meta = read_frontmatter(path)
        skills.append(
            {
                "name": meta.get("name") or path.parent.name,
                "description": meta.get("description", ""),
                **file_counts(path),
                "path": path,
            }
        )

    prompts = []
    prompts_by_skill: dict[str, list[str]] = {}
    for path in sorted((payload / "prompts").glob("*.prompt.md")):
        name = path.name.removesuffix(".prompt.md")
        linked = skill_refs(path.read_text(encoding="utf-8"))
        prompts.append(
            {
                "name": name,
                "title": prompt_title(path),
                "skills": linked,
                **file_counts(path),
                "path": path,
            }
        )
        for skill in linked:
            prompts_by_skill.setdefault(skill, []).append(name)

    agents = []
    agents_by_skill: dict[str, list[str]] = {}
    for path in sorted((payload / "agents").glob("*.agent.md")):
        text = path.read_text(encoding="utf-8")
        meta = read_frontmatter(path)
        name = meta.get("name") or path.name.removesuffix(".agent.md")
        linked_skills = skill_refs(text)
        agents.append(
            {
                "name": name,
                "description": meta.get("description", ""),
                "skills": linked_skills,
                "prompts": prompt_refs(text),
                **text_counts(text),
                "path": path,
            }
        )
        for skill in linked_skills:
            agents_by_skill.setdefault(skill, []).append(name)

    counted_paths: list[Path] = [skill["path"] for skill in skills]
    for pattern in (
        "rules/*.md",
        "agents/*.md",
        "prompts/*.md",
        "references/*.md",
    ):
        counted_paths.extend(sorted(payload.glob(pattern)))

    totals = {"lines": 0, "words": 0, "characters": 0}
    for path in dict.fromkeys(counted_paths):
        for key, value in file_counts(path).items():
            totals[key] += value
    total_lines = totals["lines"]
    total_words = totals["words"]
    total_characters = totals["characters"]

    semantic = semantic_skills(payload / "skills" / "review-ai-assets" / "SKILL.md")

    lines: list[str] = []
    add = lines.append

    add("<!-- Generated by tools/generate-asset-catalog.py. Do not edit by hand. -->")
    add("")
    add("# Core asset catalog")
    add("")
    add("This catalog lists the core payload assets under `agents/`.")
    add("It maps each skill to its trigger, prompts, and agents.")
    add("Use it to find the owning asset before you add a new one.")
    add("")
    add(
        f"The catalog lists {len(skills)} skills, {len(agents)} agents, and "
        f"{len(prompts)} prompts. Those assets total {total_lines} lines, "
        f"{total_words} words, and {total_characters} characters "
        "across `agents/skills/*/SKILL.md`, `agents/rules/`, `agents/agents/`, "
        "`agents/prompts/`, and `agents/references/`."
    )
    add("")
    add("Character counts exclude whitespace.")
    add("Word counts split the text on whitespace.")
    add("Skill triggers are the frontmatter `description` values.")
    add("Prompt and agent links come from their `.agents/...` references.")
    add("Installed `.agents/` paths map back to payload paths under `agents/`.")
    add("")
    add("## Skills")
    add("")
    add("| Skill | Trigger | Lines | Words | Characters | Prompts | Agents |")
    add("| --- | --- | --- | --- | --- | --- | --- |")
    for skill in sorted(skills, key=lambda item: item["name"]):
        name = skill["name"]
        add(
            f"| [`{name}`](../agents/skills/{name}/SKILL.md) "
            f"| {cell(skill['description'])} "
            f"| {skill['lines']} "
            f"| {skill['words']} "
            f"| {skill['characters']} "
            f"| {names(sorted(prompts_by_skill.get(name, [])))} "
            f"| {names(sorted(agents_by_skill.get(name, [])))} |"
        )
    add("")
    add("## Agents")
    add("")
    add("| Agent | Description | Lines | Words | Characters | Skills | Prompts |")
    add("| --- | --- | --- | --- | --- | --- | --- |")
    for agent in sorted(agents, key=lambda item: item["name"]):
        name = agent["name"]
        add(
            f"| [`{name}`](../agents/agents/{name}.agent.md) "
            f"| {cell(agent['description'])} "
            f"| {agent['lines']} "
            f"| {agent['words']} "
            f"| {agent['characters']} "
            f"| {names(agent['skills'])} "
            f"| {names(agent['prompts'])} |"
        )
    add("")
    add("## Prompts")
    add("")
    add("| Prompt | Title | Lines | Words | Characters | Skills |")
    add("| --- | --- | --- | --- | --- | --- |")
    for prompt in sorted(prompts, key=lambda item: item["name"]):
        name = prompt["name"]
        add(
            f"| [`{name}`](../agents/prompts/{name}.prompt.md) "
            f"| {cell(prompt['title'])} "
            f"| {prompt['lines']} "
            f"| {prompt['words']} "
            f"| {prompt['characters']} "
            f"| {names(prompt['skills'])} |"
        )
    add("")
    add("## Skills routed by `review-ai-assets`")
    add("")
    add("The `review-ai-assets` skill routes its semantic domain to these skills:")
    add("")
    for name in semantic:
        add(f"- [`{name}`](../agents/skills/{name}/SKILL.md)")
    add("")
    add("## Regeneration")
    add("")
    add("Run these commands from the repository root:")
    add("")
    add("```bash")
    add("python3 tools/generate-asset-catalog.py --root . --output docs/asset-catalog.md")
    add("python3 tools/generate-asset-catalog.py --root . --output docs/asset-catalog.md --check")
    add("```")
    add("")
    add("The first command writes the catalog.")
    add("The second command checks the catalog and makes no change.")
    add("The second command exits with status 1 when the catalog is stale.")
    add("")
    add("## Validator check (proposed, not added)")
    add("")
    add("This change does not add catalog enforcement to the validator.")
    add("The catalog and this generator are repository-local.")
    add("They are not part of the payload that sync installs.")
    add("")
    add("Recommendation: check the catalog later in this repository.")
    add("Run the generator with `--check` in this repository's CI.")
    add("Do not make the shipped payload validator require the catalog.")
    add("A consumer repository does not install `docs/` or `tools/`.")
    add("If the validator later checks the catalog, it should do so only")
    add("when both the catalog and the generator are present.")
    add("")
    add("## Proposed budget (not enforced)")
    add("")
    add("Line, word, and character counts are rough proxies for token load.")
    add("These triggers propose a review. They are not validator rules:")
    add("")
    add(f"- Review consolidation when the total above exceeds 4000 lines.")
    add("- Review a new or materially expanded skill when it exceeds 150 lines.")
    add("- Ask whether a reference document can hold detail that a skill repeats.")
    add("- Ask whether a prompt can link to a skill instead of restating it.")
    add("")
    add("Do not merge or delete a skill from a budget trigger alone.")
    add("Record that decision separately, with its trade-off.")
    add("")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate docs/asset-catalog.md from the core payload."
    )
    parser.add_argument("--root", default=".", help="repository root")
    parser.add_argument(
        "--output",
        default="docs/asset-catalog.md",
        help="catalog path, relative to the repository root",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="check the catalog and make no change",
    )
    args = parser.parse_args()

    root = Path(args.root).resolve()
    output = root / args.output
    generated = build_catalog(root)

    if args.check:
        current = output.read_text(encoding="utf-8") if output.is_file() else ""
        if current != generated:
            print(f"stale: {args.output} does not match the payload under agents/")
            print("regenerate with: python3 tools/generate-asset-catalog.py "
                  "--root . --output docs/asset-catalog.md")
            return 1
        print(f"ok: {args.output} matches the payload under agents/")
        return 0

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(generated, encoding="utf-8")
    print(f"wrote: {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
