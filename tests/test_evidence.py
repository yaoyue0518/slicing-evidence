"""Verify both the transcription and the dependency of each output on the inputs."""

import json
from pathlib import Path
import unittest

from slicelab import evidence


INDEX = Path(__file__).resolve().parents[1] / "config" / "published.json"


class PublishedEvidence(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads(INDEX.read_text(encoding="utf-8"))
        self.result = evidence.run(self.cfg)
        self.d = self.result["derived"]
        self.tables = evidence.tables(self.result)

    def test_contract(self):
        self.assertEqual(json.loads(json.dumps(self.result, allow_nan=False)), self.result)
        self.assertEqual(self.result["reported"], json.loads(INDEX.read_text(encoding="utf-8")))
        self.assertNotIn("nd", self.d)  # No predictions here from which to calculate F1.
        for key, rows in self.tables.items():
            with self.subTest(table=key):
                self.assertGreater(len(rows), 1)
                self.assertTrue(all(len(row) == len(rows[0]) for row in rows))
                self.assertTrue(all(isinstance(c, str) for row in rows for c in row))

    def test_orbs_distinct_denominators(self):
        row = self.d["orbs"]
        ref = self.cfg["orbs"]["reference"]
        self.assertEqual(row["physical"], ref["physical"])
        self.assertEqual(row["sloc"], 8040)
        self.assertEqual(row["extra_deleted"], ref["extra_deleted"])
        self.assertEqual([row[k]["kept_physical"] for k in ("full", "prefix")], [1387, 877])
        self.assertEqual([row[k]["kept_sloc"] for k in ("full", "prefix")], [1373, 871])
        for mode in ("full", "prefix"):
            for field in ("physical_pct", "sloc_pct"):
                self.assertEqual(round(row[mode][field]), ref[mode][field])
        self.assertAlmostEqual(row["coverage_pct"], 1360 / 3983 * 100)
        self.assertEqual(self.tables["table4"][1:],
                         [["全部 80425 次", "9417", "13%", "17%", "42793", "5370"],
                          ["前 100 次", "9927", "8%", "11%", "34947", "4362"]])

    def test_qses_published_classification(self):
        q = self.d["qses"]
        ref = self.cfg["qses"]["reference"]
        self.assertEqual(q["changed"], ref["changed"])
        self.assertEqual(q["nonbrace_sloc"], ref["nonbrace_sloc"])
        self.assertEqual(q["mean_delta_pp"], 1.7)
        self.assertEqual(round(q["mean_added_if_changed"]), ref["mean_added_if_changed"])
        self.assertEqual(q["occurrences"]["executable"], ref["executable_occurrences"])
        self.assertEqual(round(q["occurrences"]["declarations_pct"]), ref["occurrence_decl_pct"])
        self.assertNotEqual(round(q["distinct_text"]["declarations_pct"]), ref["distinct_decl_pct"])
        self.assertEqual(round(q["declaration_delta_pp"], 1), 19.6)
        self.assertEqual(round(q["mean_per_text"]["declarations"]), 50)
        self.assertEqual(round(q["mean_per_text"]["executable"]), 22)
        self.assertEqual(self.tables["figure3"][1:],
                         [["按出现次数", "35047", "24220", "10827", "69.1%", "30.9%"],
                          ["按行文本去重", "977", "484", "493", "49.5%", "50.5%"]])

    def test_qses_covered_pairs(self):
        q = self.d["qses"]
        ref = self.cfg["qses"]["reference"]
        self.assertEqual(round(q["coverage_pct"]), ref["coverage_pct"])
        for key, value in ref["covered"].items():
            self.assertEqual(q["covered"][key], value)
        for key in ("covered", "all"):
            self.assertAlmostEqual(sum(q[key]["pct"].values()), 100)
        self.assertEqual(self.tables["qses_pairs"][1:],
                         [["全部", "2741", "2437", "296", "8"],
                          ["按原文排除空 main", "2028", "1724", "296", "8"]])

    def test_fault_means_and_inspection(self):
        f, src = self.d["fault"], self.cfg["fault"]
        self.assertEqual(f["versions"], src["reference"]["versions"])
        self.assertEqual(f["programs"], 12)
        for benchmark, counts in f["benchmarks"].items():
            self.assertEqual(counts["versions"], src["reference"][benchmark])
        for tool, score in f["program_mean_from_benchmarks"].items():
            self.assertAlmostEqual(score, float(src["Programs"][tool]))
        self.assertEqual(self.tables["table5"][1][1:], ["0.6922", "0.8269", "13.47"])
        self.assertEqual(self.tables["table5"][2][1:], ["0.7840", "0.7878", "0.38"])
        for unit, pair in (("Programs", (30.78, 17.31)), ("Bugs", (21.60, 21.22))):
            self.assertEqual((f[unit]["inspect_slicing_pct"], f[unit]["inspect_tarantula_pct"]), pair)
        # Different failure frequencies change the denominator, never the published Bugs mean.
        src["benchmarks"]["SIR-MULT"]["versions"]["tcas"] += 1
        revised = evidence.run(self.cfg)["derived"]["fault"]
        self.assertEqual(revised["versions"], f["versions"] + 1)
        self.assertEqual(revised["Bugs"], f["Bugs"])

    def test_specimin_keeps_unpaired_issue(self):
        s, ref = self.d["specimin"], self.cfg["specimin"]["reference"]
        for key in ("issues", "approximate", "exact", "projects"):
            self.assertEqual(s[key], ref[key])
        self.assertEqual(s["by_kind"], {"FP": 14, "Cr": 14})
        self.assertEqual(s["compile_failures"], 13402)
        self.assertEqual(round(s["compile_pct"], 1), ref["compile_pct"])
        self.assertEqual(s["paired"], 4)
        self.assertEqual(s["counts"], {"longer": 2, "shorter": 1, "equal": 1, "unpaired": 1})
        self.assertEqual(s["single_file"]["unpaired"], ["CF-577"])
        self.assertEqual(s["single_file"]["shorter"], ["CF-691"])
        self.assertIn(["CF-577", "未复现", "32", "不可比"], self.tables["specimin"])

    def test_corex_benchmarks_and_survey(self):
        c, src = self.d["corex"], self.cfg["corex"]
        self.assertEqual(c["subjects"], 6)
        self.assertEqual(c["participants"], src["reference"]["participants"])
        self.assertEqual(c["by_benchmark"], {"Defects4J": 278, "LibRench": 8})
        self.assertEqual(c["failures"], src["reference"]["failures"])
        self.assertEqual(c["mean_steps_from_benchmarks"], src["steps"]["All"])
        self.assertAlmostEqual(c["recall_pct"]["corex"], 586 / 6)
        self.assertAlmostEqual(c["recall_pct"]["inpress"], 389 / 6)
        for name, value in c["recall_pct"].items():
            self.assertEqual(round(value), src["reference"]["recall_pct"][name])

    def test_thin_ratio_of_sums(self):
        t = self.d["thin"]
        self.assertEqual((t["cases"], t["thin"], t["traditional"]), (13, 173, 579))
        self.assertEqual(round(t["ratio"], 1), self.cfg["thin"]["reference"]["ratio"])

    def test_independent_of_reference_fields_and_sensitive_to_inputs(self):
        for study in self.cfg.values():
            study.pop("reference", None)
        self.assertEqual(evidence.run(self.cfg)["derived"], self.d)
        self.cfg["qses"]["occurrences"]["declarations"] = 0
        self.cfg["orbs"]["full"]["deleted"] = 0
        self.cfg["fault"]["Bugs"]["tarantula"] = "0.7000"
        self.cfg["specimin"]["single_file"]["CF-577"]["specimin"] = 10
        self.cfg["corex"]["survey"]["S5"]["corex"] = 100
        self.cfg["thin"]["cases"]["ant-1"]["thin"] += 1
        changed = evidence.run(self.cfg)
        rows = evidence.tables(changed)
        self.assertEqual(rows["figure3"][1][-2:], ["0.0%", "100.0%"])
        self.assertEqual(rows["table4"][1][2], "100%")
        self.assertEqual(rows["table5"][2][-1], "-8.40")
        self.assertEqual(changed["derived"]["specimin"]["paired"], 5)
        self.assertEqual(rows["corex_recall"][-1][2], "100%")
        self.assertAlmostEqual(changed["derived"]["thin"]["ratio"], 579 / 174)

    def test_inconsistent_counts(self):
        q = self.cfg["qses"]
        q["orbs_pairs"]["equal"] += 1
        with self.assertRaises(ValueError):
            evidence.run(self.cfg)
        q["orbs_pairs"]["equal"] -= 1
        q["not_reached"] = q["orbs_pairs"]["shorter"] + 1
        with self.assertRaises(ValueError):
            evidence.run(self.cfg)
