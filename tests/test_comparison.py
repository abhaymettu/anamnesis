"""Recount the public JSON independently, including the known false negative."""
from pathlib import Path
import json
import subprocess
import sys
import unittest


class ComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "comparison" / "run.py"
        cls.data = json.loads(subprocess.check_output([sys.executable, str(path), "--json"]))

    def test_source_receipts(self):
        wanted = [
            "", "1+2 3 4 5", "1+2 3 8 5", "1+2 3 8 10", "1+2 3 8 10",
            "6 7+14", "1+2 3 15 10", "1+2 3+18 15 10", "19 7+14",
            "20 3+18 15 10", "20 3+18 15 10", "",
        ]
        for row, check in zip(self.data["edits"]["replay"], wanted, strict=True):
            links = [v[2] for v in row["actual"].values()]
            self.assertCountEqual(links, [["e" + x for x in part.split("+")]
                                          for part in check.split()])

    def test_scoring(self):
        for name, counts in {
            "frozen": (4, 18, 18, 6), "last6": (5, 17, 3, 0), "rank6": (5, 17, 0, 0),
            "last_per_field": (7, 6, 2, 0), "replay": (12, 0, 0, 0),
        }.items():
            def facts(terms):
                return {(k, kind, value, tuple(links)) for k, (kind, value, links) in terms.items()}

            rows = self.data["edits"][name]
            pairs = [(facts(r["expected"]), facts(r["actual"])) for r in rows]
            self.assertEqual(sum(len(a) for a, b in pairs), 36)
            self.assertEqual((sum(a == b for a, b in pairs), sum(len(a - b) for a, b in pairs),
                              sum(len(b - a) for a, b in pairs),
                              sum(any(t[1] == "permission" for t in b - a) for a, b in pairs)), counts)

    def test_disagreements(self):
        for name, failures in {
            "status": [3, 4, 5, 7, 8, 9, 12, 13, 14, 15, 21, 24],
            "conditions": [5, 7, 8, 9, 12, 24],
            "scope": [24],
        }.items():
            rows = self.data["studies"][name]
            self.assertEqual(len(rows), 24)
            self.assertEqual([n for n, r in enumerate(rows, 1)
                              if r["expected"] != r["actual"]], failures)
            self.assertEqual(rows[-1]["actual"], "repair")
