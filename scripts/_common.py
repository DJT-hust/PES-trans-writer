#!/usr/bin/env python3
"""Shared utilities for PES-trans-writer scripts."""

from __future__ import annotations

import re
from pathlib import Path
from typing import List

PLACEHOLDER_RE = re.compile(r"\b(?:TODO|TBD|PLACEHOLDER|INSERT|UNKNOWN|XXX)\b|\?{3,}", re.I)


def has_placeholder(text: str) -> bool:
    return bool(PLACEHOLDER_RE.search(text or ""))


def latex_escape(text: str) -> str:
    """Escape text intended for normal LaTeX text mode."""
    repl = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(repl.get(ch, ch) for ch in text)


def parse_contributions(path: Path) -> List[str]:
    """Extract 2--3 contribution statements from a markdown/text file.

    Accepted forms include:
    - C1: statement
    - 1. statement
    - - statement
    - * statement

    Lines containing obvious placeholders are ignored.
    """
    if not path.exists():
        raise FileNotFoundError(path)
    lines = [
        raw.strip() for raw in path.read_text(encoding="utf-8-sig").splitlines()
        if raw.strip() and not raw.lstrip().startswith(("#", "<!--"))
    ]
    labeled = re.compile(
        r"^(?:[-*]\s+)?(?:Contribution\s+)?C?\s*(\d+)\s*[:.)-]\s*(.*)$", re.I
    )
    matches = [m for line in lines if (m := labeled.match(line))]
    if matches:
        candidates = [m[2].strip() for m in matches]
    else:
        bullets = [re.sub(r"^[-*]\s+", "", line) for line in lines if re.match(r"^[-*]\s+", line)]
        candidates = bullets or lines

    unique: dict[str, str] = {}
    for item in candidates:
        if not item or has_placeholder(item) or re.match(r"^optional(?:[\s.:]|$)", item, re.I):
            continue
        # Labeled statements are explicit and may be concise or multilingual.
        if not matches and sum(ch.isalnum() for ch in item) < 25:
            continue
        unique.setdefault(" ".join(item.casefold().split()), item)
    return list(unique.values())


def require_contributions(path: Path | None, draft: bool = False) -> List[str]:
    """Return confirmed contributions, or fail unless draft mode is enabled."""
    if draft:
        if path and path.exists():
            parsed = parse_contributions(path)
            if 2 <= len(parsed) <= 3:
                return parsed
        return [
            "Draft contribution placeholder: replace this item with a verified methodological contribution before manuscript drafting.",
            "Draft contribution placeholder: replace this item with a verified experimental or analytical contribution before manuscript drafting.",
        ]
    if path is None:
        raise SystemExit(
            "ERROR: confirmed contributions are required. Provide --contributions path/to/contributions.md "
            "with exactly 2 or 3 non-placeholder items, or use --draft only for a non-submission skeleton."
        )
    if not path.is_file():
        raise SystemExit(f"ERROR: contribution file not found: {path}")
    parsed = parse_contributions(path)
    if not (2 <= len(parsed) <= 3):
        raise SystemExit(
            f"ERROR: expected 2 or 3 confirmed non-placeholder contributions in {path}; found {len(parsed)}.\n"
            "Use templates/contribution_intake_form.md and write each item as C1:, C2:, and optional C3:."
        )
    return parsed


def tex_comment(text: str) -> str:
    return "\n".join("% " + line if line else "%" for line in text.splitlines())
