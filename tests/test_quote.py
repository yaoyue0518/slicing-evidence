import json
from pathlib import Path
import unittest

from slicelab import quote


ROOT = Path(__file__).resolve().parents[1]


class QuoteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        config = json.loads((ROOT / "config/quote.json").read_text(encoding="utf-8"))
        cls.result = quote.run(config)
        cls.rows = cls.result["variants"]

    def test_equation_2_and_figure_1(self):
        self.assertEqual(self.result["input_count"], 200)
        for vip, base in ((False, 10), (True, 8)):
            for n in range(1, 101):
                self.assertEqual(quote.execute(vip, n), list(range(base + 1, base + n + 1)))
        self.assertEqual(json.loads(json.dumps(self.result)), self.result)

    def test_table_2(self):
        self.assertEqual(quote.table(self.result)[1:], [
            ["原程序", "11", "9", "⟨9,10,11⟩", "有"],
            ["第 7 行用 p + 1", "11", "9", "⟨9,9,9⟩", "有"],
            ["第 2 行初值改为 12", "13", "9", "⟨9,10,11⟩", "有"],
            ["第 2 行去掉 @Nullable", "11", "9", "⟨9,10,11⟩", "无"],
        ])

    def test_observation_counterexamples(self):
        fixed, rate, unmarked = (self.rows[k] for k in ("plus_one", "rate_12", "no_annotation"))
        self.assertTrue(fixed["A"] and not fixed["B"])
        self.assertTrue(rate["B"] and not rate["A"])
        self.assertEqual(fixed["full_matches"], 2)
        self.assertEqual(rate["first_matches"], 100)
        self.assertTrue(rate["preserves_warning"] and not rate["full"])
        self.assertTrue(unmarked["full"] and not unmarked["preserves_warning"])
        projection = self.result["projection"]
        self.assertTrue(projection["full_implies_A"])
        self.assertEqual(projection["full_candidates"], ["original", "no_annotation"])
        self.assertEqual(projection["A_candidates"], ["original", "plus_one", "no_annotation"])

    def test_vip_second_output(self):
        query = self.result["slicing"]
        trace, events = query["trace"], query["dynamic_events"]
        self.assertEqual(query["static_lines"], [2, 3, 4, 5, 6, 7, 8])
        self.assertEqual(query["intersection_lines"], query["static_lines"])
        self.assertEqual(query["dynamic_lines"], [3, 5, 6, 7, 8])
        self.assertEqual(trace["8.emit#2"]["value"], 10)
        self.assertEqual(trace["7.y#2"]["data"], {"p": "5.p#1", "i": "6.step#1"})
        self.assertEqual(trace["5.p#1"]["value"], 8)
        self.assertEqual(trace["6.step#1"]["value"], 2)
        self.assertEqual(trace["5.p#1"]["control"], "5.test#1")
        self.assertEqual(trace["7.y#2"]["control"], "6.test#2")
        self.assertEqual(trace["6.step#1"]["data"]["i"], "6.init#1")
        self.assertEqual(sum(k.startswith("7.y#") for k in trace), 3)
        self.assertIn("7.y#2", events)
        for event in ("7.y#1", "7.y#3", "4.p#1", "2.rate#1"):
            self.assertIn(event, trace)
            self.assertNotIn(event, events)

    def test_regular_and_loop_carried_dependencies(self):
        query = quote.slicing(False, 100, 100)
        self.assertIn("5.test", query["covered_nodes"])
        self.assertNotIn("5.p", query["intersection_nodes"])
        self.assertEqual(query["dynamic_lines"], [2, 3, 4, 6, 7, 8])
        self.assertIn("3.n#1", query["dynamic_events"])
        self.assertNotIn("3.vip#1", query["dynamic_events"])
        self.assertEqual(query["trace"]["7.y#100"]["data"], {"p": "4.p#1", "i": "6.step#99"})
        self.assertIn("6.step#1", query["dynamic_events"])
        self.assertNotIn("6.step#100", query["dynamic_events"])
        self.assertNotIn("6.step#1", quote.slicing(True, 1, 1)["dynamic_events"])

    def test_conditional_slices_and_validity(self):
        self.assertEqual(self.rows["no_override"]["matches_by_user"], {"regular": 100, "vip": 0})
        merged = self.rows["merged_declaration"]
        self.assertEqual(merged["matches_by_user"], {"regular": 0, "vip": 100})
        self.assertIsNone(merged["warning"])
        self.assertFalse(merged["preserves_warning"])
        invalid = self.rows["missing_declaration"]
        self.assertFalse(invalid["valid"])
        self.assertNotIn("vip_three", invalid)
        with self.assertRaisesRegex(ValueError, "p 未声明"):
            quote.execute(True, 3, "missing_declaration")
        self.assertEqual(self.rows["multiply"]["vip_three"], [8, 16, 24])

    def test_java_line_numbers(self):
        source = (ROOT / "examples/Quote.java").read_text(encoding="utf-8")
        self.assertEqual(quote.java_source(source, "original"), source)
        lines = quote.java_source(source, "merged_declaration").splitlines()
        self.assertEqual(lines[3], "")
        self.assertEqual(lines[4].strip(), "int p = 8;")
        self.assertEqual(lines[7].strip(), "emit(y);")
        self.assertIn("p * i", quote.java_source(source, "multiply").splitlines()[6])
        self.assertNotIn("@Nullable", quote.java_source(source, "no_annotation").splitlines()[1])

    def test_invalid_input(self):
        for vip, n in ((1, 3), (True, 0), (False, 101), (True, True)):
            with self.assertRaises(ValueError):
                quote.execute(vip, n)
        for occurrence in (0, 4, True):
            with self.assertRaises(ValueError):
                quote.slicing(True, 3, occurrence)
