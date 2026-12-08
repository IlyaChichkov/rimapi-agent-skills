#!/usr/bin/env python3
"""Validate skill entry points, UI metadata, and relative Markdown links."""

from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

import yaml


ROOT = Path(__file__).resolve().parents[1]


def validate():
    problems = []
    skills = sorted((ROOT / "skills").glob("*/SKILL.md"))
    if not skills:
        problems.append("No skills found")
    for path in skills:
        text = path.read_text(encoding="utf-8")
        frontmatter = re.match(r"\A---\n(.*?)\n---(?:\n|$)", text, re.S)
        if not frontmatter:
            problems.append(f"{path.relative_to(ROOT)}: missing frontmatter")
            continue
        try:
            metadata = yaml.safe_load(frontmatter.group(1))
        except yaml.YAMLError as exc:
            problems.append(f"{path.relative_to(ROOT)}: {exc}")
            continue
        if not isinstance(metadata, dict):
            problems.append(f"{path.relative_to(ROOT)}: frontmatter must be a mapping")
            continue
        name = metadata.get("name", "")
        if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 64 or name != path.parent.name:
            problems.append(f"{path.relative_to(ROOT)}: invalid or mismatched name")
        description = metadata.get("description")
        if not isinstance(description, str) or not 1 <= len(description.strip()) <= 1024:
            problems.append(f"{path.relative_to(ROOT)}: invalid description")
        if "[TODO:" in text:
            problems.append(f"{path.relative_to(ROOT)}: unfinished scaffold")
        ui_path = path.parent / "agents/openai.yaml"
        if ui_path.exists():
            try:
                ui = yaml.safe_load(ui_path.read_text(encoding="utf-8"))
                interface = ui["interface"]
                short = interface["short_description"]
                if not isinstance(interface["display_name"], str) or not isinstance(short, str) or not 25 <= len(short) <= 64:
                    raise ValueError("invalid display metadata")
            except (yaml.YAMLError, KeyError, TypeError, ValueError) as exc:
                problems.append(f"{ui_path.relative_to(ROOT)}: {exc}")

    for path in sorted(ROOT.rglob("*.md")):
        if ".git" in path.relative_to(ROOT).parts:
            continue
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            parts = urlsplit(target)
            if parts.scheme or parts.netloc or not parts.path:
                continue
            linked = path.parent / unquote(parts.path)
            if not linked.exists():
                problems.append(f"{path.relative_to(ROOT)}: broken local link {target}")
    return problems, len(skills)


if __name__ == "__main__":
    errors, count = validate()
    if errors:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(1)
    print(f"Validated {count} skill(s), UI metadata, and local Markdown links.")
