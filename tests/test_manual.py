"""Offline checks for the published exercises. Run from the repository root."""

import json
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_tool(config):
    return subprocess.run(
        [sys.executable, "tools/exposure.py", str(config)],
        cwd=ROOT, capture_output=True, text=True, timeout=10,
    )


class ExposureTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((ROOT / "examples/staged.json").read_text(encoding="utf-8"))

    def simulate(self, raw=None):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "plan.json"
            config.write_text(raw if raw is not None else json.dumps(self.plan), encoding="utf-8")
            return run_tool(config)

    def test_published_output_and_equal_budgets(self):
        constant = run_tool("examples/constant.json")
        staged = run_tool("examples/staged.json")
        self.assertEqual(constant.returncode, 0, constant.stderr)
        self.assertEqual(staged.returncode, 0, staged.stderr)
        self.assertEqual(constant.stdout.splitlines()[1:], staged.stdout.splitlines()[2:])
        lab = (ROOT / "labs/exposure.md").read_text(encoding="utf-8")
        self.assertIn(f"```text\n{staged.stdout}```", lab)

    def test_half_inventory_and_fractional_solution(self):
        self.plan["sources"]["domain"]["tokens"] //= 2
        result = self.simulate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("exposure=20.0000x, cap=10x, max_share=10.00% [OVER]", result.stdout)
        self.assertNotIn("INFEASIBLE", result.stdout)
        self.plan["stages"][0]["percent"] = {"general": 97.5, "domain": 2.5}
        result = self.simulate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("domain: tokens=10,000,000,000.0, share=10.00%", result.stdout)

    def test_infeasible_total_capacity(self):
        self.plan["sources"]["domain"]["tokens"] //= 2
        self.plan["sources"]["general"]["tokens"] = 80_000_000_000
        result = self.simulate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("INFEASIBLE", result.stdout)

    def test_near_limit_not_rounded_down(self):
        self.plan["sources"]["domain"]["tokens"] -= 1
        self.assertEqual(self.simulate().returncode, 1)

    def test_invalid_percentages(self):
        for weights in ({"general": 100}, {"general": 80, "domain": 15},
                        {"general": 101, "domain": -1}, {"general": 99, "domain": True}):
            with self.subTest(weights=weights):
                self.plan["stages"][0]["percent"] = weights
                self.assertEqual(self.simulate().returncode, 2)

    def test_invalid_source_or_duplicate_key(self):
        self.plan["sources"]["domain"]["tokens"] = 0
        self.assertEqual(self.simulate().returncode, 2)
        result = self.simulate('{"sources": {}, "sources": {}}')
        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate key", result.stderr)


class DocumentationTests(unittest.TestCase):
    def test_relative_links(self):
        for folder in ("docs", "labs", "templates", "."):
            for page in (ROOT / folder).glob("*.md"):
                for target in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
                    if target.startswith("https://"):
                        continue
                    with self.subTest(page=page.name, target=target):
                        path = (page.parent / target).resolve()
                        self.assertTrue(path.is_relative_to(ROOT) and path.is_file())

    def test_datadecide_sql_uses_latest_shared_budget(self):
        # Synthetic rows: no network or third-party data needed.
        lab = (ROOT / "labs/datadecide.md").read_text(encoding="utf-8")
        summary, compare = re.findall(r"```sql\n(.*?)```", lab, re.S)
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE train(params, task, data, seed, tokens, metrics)")
        for source, budgets in [("DCLM-Baseline", [0, 5, 10, 15]), ("FineWeb-Edu", [0, 5, 10])]:
            db.executemany(
                "INSERT INTO train VALUES ('150M', 'arc_challenge', ?, 'seed1', ?, '{}')",
                [(source, tokens) for tokens in budgets],
            )
        self.assertEqual(len(db.execute(summary).fetchall()), 2)
        rows = db.execute(compare).fetchall()
        self.assertEqual([(r[0], r[1]) for r in rows], [(10, "DCLM-Baseline"), (10, "FineWeb-Edu")])
