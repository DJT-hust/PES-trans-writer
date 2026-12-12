#!/usr/bin/env python3
"""Offline end-to-end CLI tests for the PES manuscript workflow."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRIBUTIONS = """C1: We formulate a network-constrained dispatch model for distributed resources.
C2: We evaluate feasible scheduling coverage against a cold-start optimizer.
"""


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.paper = self.work / "paper"
        self.contributions = self.work / "contributions.md"
        self.contributions.write_text(CONTRIBUTIONS, encoding="utf-8")

    def run_script(self, name, *args, code=0):
        res = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / name), *map(str, args)],
            cwd=self.work, capture_output=True, encoding="utf-8", timeout=15,
        )
        output = res.stdout + res.stderr
        self.assertEqual(res.returncode, code, output)
        return output

    def build(self, *args, code=0):
        return self.run_script(
            "build_ieee_skeleton.py", "--out", self.paper, "--contributions", self.contributions,
            "--title", "Dispatch & Storage_Study", *args, code=code,
        )

    def test_generates_expected_tex_and_plans(self):
        self.build()
        for name in ("main.tex", "refs.bib", "reference_audit.md", "claim_evidence_table.md",
                     "narrative_logic_map.md", "section_logic_checklist.md", "contribution_map.md",
                     "figure_plan.md", "figures/figure_structures.md", "reproducibility_manifest.md"):
            self.assertTrue((self.paper / name).is_file(), name)
        self.assertIn(r"Dispatch \& Storage\_Study", (self.paper / "main.tex").read_text(encoding="utf-8"))
        self.assertIn(r"% \bibliography{refs}", (self.paper / "main.tex").read_text(encoding="utf-8"))
        self.assertNotIn("C3", (self.paper / "figure_plan.md").read_text(encoding="utf-8"))
        tex = "\n".join(p.read_text(encoding="utf-8") for p in self.paper.rglob("*.tex"))
        self.assertNotIn(r"\cite{todo}", tex)
        self.assertNotIn("`", tex)
        self.run_script("latex_sanity_check.py", self.paper / "main.tex")

    def test_rejects_missing_and_four_contributions(self):
        output = self.run_script("build_ieee_skeleton.py", "--out", self.paper, code=1)
        self.assertIn("confirmed contributions are required", output)
        self.assertFalse(self.paper.exists())
        self.contributions.write_text(CONTRIBUTIONS + "C3: Third distinct statement.\nC4: Fourth distinct statement.\n", encoding="utf-8")
        self.assertIn("found 4", self.build(code=1))
        self.assertFalse(self.paper.exists())

    def test_supports_draft_only_and_ignores_unfinished_slots(self):
        output = self.run_script("build_ieee_skeleton.py", "--out", self.paper, "--draft")
        self.assertIn("Draft contribution slots", output)
        intro = (self.paper / "sections/introduction.tex").read_text(encoding="utf-8")
        self.assertIn("provisional", intro)
        self.contributions.write_text("C1: 建立面向配电网约束的运行模型。\nC2: 对比可行调度的计算时间。\nC3: ???\n"
                                      "- Extra explanatory material that is not a contribution.\n", encoding="utf-8")
        output = self.build()
        self.assertIn("Contribution statements supplied: 2", output)

    def test_preserves_all_existing_outputs_and_can_restore_missing_files(self):
        self.build()
        for path in self.paper.rglob("*"):
            if path.is_file():
                path.write_bytes(("hand edited " + path.name).encode("utf-8"))
        (self.paper / "sections/appendix.tex").unlink()
        before = {p: p.read_bytes() for p in self.paper.rglob("*") if p.is_file()}
        self.assertIn("wrote 1 file(s)", self.build())
        self.assertTrue((self.paper / "sections/appendix.tex").is_file())
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content, str(path))
        self.build("--overwrite-planning")
        self.assertIn("hand edited", (self.paper / "refs.bib").read_text())
        self.assertNotIn("hand edited", (self.paper / "reference_audit.md").read_text())
        self.build("--overwrite-manuscript")
        self.assertNotIn("hand edited", (self.paper / "refs.bib").read_text())

    def test_strict_narrative_catches_duplicate_and_empty_rows(self):
        self.build()
        self.run_script("validate_narrative_logic.py", self.paper)
        output = self.run_script("validate_narrative_logic.py", self.paper, "--strict", code=1)
        self.assertEqual(output.count("Unresolved placeholders: narrative_logic_map.md"), 1)
        for path in self.paper.rglob("*.md"):
            path.write_text(path.read_text(encoding="utf-8").replace("TODO", "Verified run E1"), encoding="utf-8")
        self.run_script("validate_narrative_logic.py", self.paper, "--strict")
        mapping = self.paper / "narrative_logic_map.md"
        text = mapping.read_text(encoding="utf-8")
        mapping.write_text(text.replace("| C2 | Verified run", "| C1 | Verified run", 1), encoding="utf-8")
        self.assertIn("exactly once", self.run_script("validate_narrative_logic.py", self.paper, "--strict", code=1))
        mapping.write_text(text.replace("| C2 | Verified run E1 |", "| C2 |  |", 1), encoding="utf-8")
        self.assertIn("Incomplete evidence mapping for C2", self.run_script("validate_narrative_logic.py", self.paper, "--strict", code=1))

    def test_tex_ignores_nonactive_inputs_and_recognizes_graphics_path(self):
        (self.work / "figures").mkdir()
        (self.work / "figures/chart.pdf").touch()
        tex = self.work / "main.tex"
        verified = (r"\graphicspath{{figures/}}" "\n"
                    r"% \input{commented_missing}" "\n"
                    r"\newcommand{\draftnote}[1]{#1}" "\n"
                    r"An improvement of 10\% is reported. \includegraphics{chart}" "\n")
        tex.write_text(verified, encoding="utf-8")
        self.run_script("latex_sanity_check.py", tex, "--strict")
        tex.write_text(verified + r"\input{actual_missing}" "\n", encoding="utf-8")
        self.assertIn("Missing TeX source:", self.run_script("latex_sanity_check.py", tex, code=1))
        tex.write_text(verified + "% TODO verify the reference\n", encoding="utf-8")
        self.assertIn("Draft still contains", self.run_script("latex_sanity_check.py", tex, "--strict", code=1))

    def test_bibtex_reports_missing_cited_key(self):
        self.build()
        tex = self.paper / "sections/results.tex"
        with tex.open("a", encoding="utf-8") as stream:
            stream.write("\n" + r"\cite{not_in_local_bibliography}" + "\n")
        output = self.run_script("validate_bibtex.py", self.paper / "refs.bib", "--tex-root", self.paper, code=1)
        self.assertIn("not_in_local_bibliography", output)


if __name__ == "__main__":
    unittest.main(verbosity=2)
