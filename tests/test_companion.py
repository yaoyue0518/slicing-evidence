from pathlib import Path
import json
import unittest

from slicelab import audit, report

ROOT = Path(__file__).resolve().parents[1]


class WholeDataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary, cls.rows = audit.run(ROOT/"data")

    def test_keyed_counts(self):
        self.assertEqual(len(self.rows), 2741)
        self.assertEqual(self.summary["programs"], 62)
        self.assertEqual(self.summary["orbs_vs_qses"]["empty_main_count"], 713)
        self.assertEqual(self.summary["additions"]["total"], 35047)

    def test_file_disagreement_is_not_silently_removed(self):
        s = self.summary["source_files"]
        self.assertEqual(s["orbs"]["mismatches"], 284)
        self.assertEqual(s["qses"]["mismatches"], 0)
        self.assertEqual(len(s["changed_comparisons"]), 6)
        self.assertEqual(s["orbs_vs_qses"]["nonempty_main"]["longer"], 12)
        self.assertEqual(self.summary["orbs_vs_qses"]["nonempty_main"]["longer"], 8)

    def test_review_index(self):
        cfg = json.loads((ROOT/"config/literature.json").read_bytes())
        sections = report.literature_tables(cfg)
        self.assertEqual([int(x[1]) for x in sections["table1"][1:]], [5,6,7,5,2])
        self.assertEqual(len(sections["table6"]), 9)
        self.assertEqual(sorted(p["number"] for p in cfg["papers"].values()), list(range(1,26)))
