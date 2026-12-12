#!/usr/bin/env python3
"""Lightweight checks for IEEE-style LaTeX manuscript drafts."""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import List

from _common import has_placeholder

AI_PATTERNS = [
    r"\bdelves into\b",
    r"\bin today's rapidly evolving\b",
    r"\bcutting-edge\b",
    r"\binnovative framework\b",
    r"\bcomprehensive analysis\b",
    r"\bsuperiority of the proposed\b",
    r"\bsignificantly improves\b(?![^.]*\d)",
    r"\bit is worth noting that\b",
]


def split_tex_comment(line: str) -> tuple[str, str]:
    """Return active TeX and any text after the first unescaped percent sign."""
    for match in re.finditer(r"(\\*)%", line):
        if len(match[1]) % 2 == 0:
            pos = match.end() - 1
            return line[:pos], line[pos + 1 :]
    return line, ""


def read_with_inputs(path: Path, missing: list[str]) -> tuple[str, bool]:
    root = path.resolve().parent
    seen: set[Path] = set()
    pending = False

    def visit(source: Path) -> str:
        nonlocal pending
        source = source.resolve()
        if source in seen:
            return ""
        seen.add(source)
        if not source.is_file():
            missing.append(f"Missing TeX source: {source}")
            return ""
        active = []
        for line in source.read_text(encoding="utf-8-sig").splitlines():
            content, comment = split_tex_comment(line)
            if re.match(r"\s*(?:TODO|TBD)\b", comment, re.I):
                pending = True
            active.append(content)
        text = "\n".join(active)
        for match in re.finditer(r"\\(?:input|include)\s*\{([^}]+)\}", text):
            name = match[1].strip()
            if "\\" in name or "#" in name:  # A dynamic TeX macro is not a literal path.
                continue
            candidates = [root / name, source.parent / name]
            if not Path(name).suffix:
                candidates = [p.with_suffix(".tex") for p in candidates]
            child = next((p for p in candidates if p.is_file()), candidates[0])
            text += "\n" + visit(child)
        return text

    return visit(path), pending


def figure_paths(text: str) -> List[str]:
    return re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", text)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("tex", type=Path, help="main.tex or section tex file")
    ap.add_argument("--strict", action="store_true", help="Treat warnings as errors")
    args = ap.parse_args()

    warnings: List[str] = []
    errors: List[str] = []
    text, pending = read_with_inputs(args.tex, errors)
    if not text.strip() and not errors:
        errors.append(f"Empty TeX source: {args.tex}")
    if "`" in text:
        errors.append("Backtick characters found in TeX source. Use \\texttt{...} or LaTeX quotes instead.")
    if "```" in text:
        errors.append("Markdown code fences found in TeX source.")

    if "\\begin{abstract}" in text:
        abstract = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", text, flags=re.S)
        if abstract:
            a = abstract.group(1)
            if "\\cite" in a:
                errors.append("Abstract contains citations.")
            if re.search(r"\\begin\{equation\}|\\\[", a):
                errors.append("Abstract contains displayed equations.")
            word_count = len(re.findall(r"[A-Za-z0-9]+", a))
            if word_count and not (150 <= word_count <= 200):
                warnings.append(f"Abstract word count is {word_count}; target 150--200 words.")

    for pat in AI_PATTERNS:
        if re.search(pat, text, flags=re.I):
            warnings.append(f"Possible AI-style phrase: `{pat}`")

    labels = set(re.findall(r"\\label\{([^}]+)\}", text))
    refs = set(re.findall(r"\\(?:ref|eqref)\{([^}]+)\}", text))
    for label in sorted(refs - labels)[:20]:
        warnings.append(f"Reference without local label: {label}")

    base = args.tex.parent
    graphic_dirs = [base]
    for spec in re.findall(r"\\graphicspath\s*\{((?:\{[^{}]*\}\s*)+)\}", text):
        graphic_dirs.extend(base / folder for folder in re.findall(r"\{([^{}]+)\}", spec))
    for fig in figure_paths(text):
        if "\\" in fig or "#" in fig:
            continue
        names = [fig] if Path(fig).suffix else [fig + ext for ext in (".pdf", ".png", ".jpg", ".jpeg", ".eps")]
        if not any((folder / name).is_file() for folder in graphic_dirs for name in names):
            warnings.append(f"Included graphic file appears missing: {fig}")

    without_helpers = re.sub(r"\\(?:newcommand|renewcommand|providecommand)\*?\s*\{\s*\\draftnote\s*\}[^\n]*", "", text)
    if pending or has_placeholder(without_helpers) or re.search(r"\\draftnote\b", without_helpers):
        warnings.append("Draft still contains TODO or draft-note placeholders.")

    if errors:
        print("Sanity-check errors:")
        for e in errors:
            print(f"- {e}")
    if warnings:
        print("Sanity-check warnings:")
        for w in warnings:
            print(f"- {w}")
    if not errors and not warnings:
        print("No common issues found by lightweight sanity check.")
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
