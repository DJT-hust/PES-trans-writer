#!/usr/bin/env python3
"""Check that narrative-planning files and contribution mappings are present."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from _common import has_placeholder

REQUIRED_FILES = (
    "narrative_logic_map.md",
    "section_logic_checklist.md",
    "contribution_map.md",
    "figure_plan.md",
    "figures/figure_structures.md",
    "claim_evidence_table.md",
)
MANDATORY_HEADINGS = (
    "One-sentence thesis",
    "System need",
    "Technical bottleneck",
    "Prior-work logic and gap",
    "Proposed mechanism",
    "Contribution-to-evidence chain",
    "Section-level storyline",
    "Result narrative plan",
)
HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(?:\d+\.\s+)?([^\n]+?)\s*#*\s*$", re.M)
ROW = re.compile(r"^\s*\|\s*(C[1-9]\d*)\s*\|([^\n]*)$", re.M)
CLAIM = re.compile(r"^\s*(?:[-*]\s+)?(C[1-9]\d*)\s*:", re.M)


def read_sections(text: str) -> dict[str, str]:
    headings = list(HEADING.finditer(text))
    return {
        match[2]: text[match.end():headings[i + 1].start() if i + 1 < len(headings) else len(text)]
        for i, match in enumerate(headings)
    }


def check_narrative(root: Path, strict: bool = False) -> list[str]:
    issues = []
    available = {}
    for rel in REQUIRED_FILES:
        path = root / rel
        if not path.is_file():
            issues.append(f"Missing: {rel}")
            continue
        text = available[rel] = path.read_text(encoding="utf-8-sig")
        if not text.strip():
            issues.append(f"Empty: {rel}")
        elif strict and has_placeholder(text):
            issues.append(f"Unresolved placeholders: {rel}")
    if "narrative_logic_map.md" not in available:
        return issues

    sections = read_sections(available["narrative_logic_map.md"])
    for heading in MANDATORY_HEADINGS:
        if heading not in sections:
            issues.append(f"Missing heading: {heading}")
        elif strict and not sections[heading].strip():
            issues.append(f"Empty section: {heading}")

    claims = set(CLAIM.findall(sections.get("Confirmed contributions", "")))
    expected = {"C1", "C2"} | ({"C3"} if "C3" in claims else set())
    if claims and claims != expected:
        issues.append("Confirmed contribution IDs must be C1 and C2, with optional C3.")
    rows = ROW.findall(sections.get("Contribution-to-evidence chain", ""))
    mapped = [key for key, _ in rows]
    if set(mapped) != expected or len(mapped) != len(expected):
        issues.append("The contribution-to-evidence chain must map each contribution exactly once.")
    if strict:
        for key, fields in rows:
            cells = re.split(r"(?<!\\)\|", fields.strip().removesuffix("|"))
            if len(cells) != 6 or any(not cell.strip() for cell in cells):
                issues.append(f"Incomplete evidence mapping for {key}: fill all six columns.")
    return issues


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paper", type=Path, help="Paper directory")
    ap.add_argument("--strict", action="store_true", help="Reject placeholders and incomplete evidence rows")
    args = ap.parse_args()
    issues = check_narrative(args.paper, args.strict)
    for issue in issues:
        print(issue)
    if issues:
        print(f"Narrative logic validation found {len(issues)} issue(s).")
        return 1
    print("Narrative logic gate passed (structure only; review the underlying evidence separately).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
