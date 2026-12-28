import unittest
import json
from pathlib import Path

from slicelab import cases


class Cases(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads((Path(__file__).resolve().parents[1] /
                               'config/cases.json').read_text(encoding="utf8"))

    def test_other_call_site(self):
        cfg = self.cfg["calls"]
        self.assertEqual(cases.calls(cfg)["shared"], ["rate", "tax"])
        self.assertEqual(cases.calls(cfg)["matched"], ["rate"])
        self.assertEqual(cases.calls(dict(cfg, target="b"))["matched"], ["tax"])

    def test_union(self):
        rows = cases.union(self.cfg["union"])["rows"]
        self.assertEqual([r["values"] for r in rows], [[2, 1], [2, 2], [1, 1], [3, 3]])
        swapped = cases.union(dict(self.cfg["union"], increments=[2, 1]))["rows"]
        self.assertEqual(swapped[1]["kept"], [1])

    def test_deletion(self):
        r = cases.greedy(self.cfg["greedy"])
        self.assertEqual(len(r["terminals"]), 8)
        self.assertEqual(r["free"]["kept"], "BC")
        self.assertEqual(r["protected"]["kept"], "A")
        self.assertEqual(len(r["orders"]), 6)
        self.assertEqual(sum(len(f) > len(p) for _, f, p in r["orders"]), 2)
        for k in ("free", "protected"):
            self.assertEqual(r[k]["optima"], ["A"])

    def test_dynamic_target(self):
        self.assertEqual(cases.greedy(dict(self.cfg["greedy"], assign=5))["target"], 5)

    def test_lcs(self):
        self.assertAlmostEqual(cases.run(self.cfg)["prediction"]["f1"], 18/19)
        self.assertEqual(cases.similarity("abc", "cab")["lcs"], 2)
        self.assertFalse(cases.similarity("aa", "a")["exact"])
        self.assertEqual(cases.similarity([], [])["f1"], 1)
