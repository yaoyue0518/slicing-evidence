"""Exercise standalone SVGs without writing image or report files."""

import json
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

from scripts import qses_archive
from slicelab import cases, evidence, figures, quote


ROOT = Path(__file__).resolve().parents[1]
SVG = "{http://www.w3.org/2000/svg}"


def config(name):
    return json.loads((ROOT / "config" / f"{name}.json").read_text(encoding="utf-8"))


def labels(raw):
    return [e.text for e in ET.fromstring(raw).iter(SVG + "text")]


class FigureTest(unittest.TestCase):
    def setUp(self):
        self.q = quote.run(config("quote"))
        self.c = cases.run(config("cases"))
        self.p = evidence.run(config("published"))
        self.a = {"dataset": {"doi": "test-archive"}, "declarations": {
            "occurrences": {"declaration": 9, "total": 15},
            "unique_texts": {"declaration": 3, "total": 8},
        }}
        self.images = figures.render(self.q, self.c, self.p, self.a)

    def test_standalone_and_bounds(self):
        self.assertEqual(set(self.images), {"figure1", "figure2", "figure3", "figure4"})
        for name, raw in self.images.items():
            with self.subTest(figure=name):
                self.assertTrue(raw.startswith("<svg "))
                root = ET.fromstring(raw)
                self.assertEqual(root.tag, SVG + "svg")
                self.assertTrue(root.findtext(SVG + "title"))
                self.assertTrue(root.findtext(SVG + "desc"))
                width, height = float(root.get("width")), float(root.get("height"))
                for r in root.iter(SVG + "rect"):
                    for start, extent, bound in (("x", "width", width), ("y", "height", height)):
                        self.assertGreaterEqual(float(r.get(start)), 0)
                        self.assertLessEqual(float(r.get(start)) + float(r.get(extent)), bound + 1e-6)
                for tag in ("image", "script", "foreignObject"):
                    self.assertFalse(root.findall(".//" + SVG + tag))

    def test_quote_code_warning_and_emissions(self):
        values = labels(self.images["figure1"])
        self.assertIn("可能对空引用拆箱", values)
        self.assertIn("for (int i=1; i<=n; ++i) {", values)
        for vip in (False, True):
            i = values.index("vip = " + str(vip).lower())
            self.assertEqual(values[i+1:i+4], list(map(str, quote.execute(vip, 3))))
        row = self.q["variants"]["original"]
        row["warning"] = False
        row["vip_three"] = [111, 112, 113]
        changed = figures.render(self.q, self.c, self.p, self.a)
        self.assertIn("未触发拆箱警告", labels(changed["figure1"]))
        self.assertIn("111", labels(changed["figure1"]))

    def test_matched_and_crossed_sites(self):
        for target, matched, extra in (("a", "rate", "tax"), ("b", "tax", "rate")):
            cfg = config("cases")
            cfg["calls"]["target"] = target
            image = figures.render(self.q, cases.run(cfg), self.p, self.a)["figure2"]
            self.assertIn(f"回溯结果　{matched}", labels(image))
            self.assertIn(f"虚线从 {extra} 进入函数", image)
            dashed = ET.fromstring(image).findall(".//" + SVG + "line[@stroke-dasharray]")
            self.assertEqual(len(dashed), 2)

    def test_classification_rows(self):
        svg = self.images["figure3"]
        percentages = [s for s in labels(svg) if s.endswith("%")]
        self.assertEqual(percentages, ["69.1%", "30.9%", "60.0%", "40.0%",
                                       "49.5%", "50.5%", "37.5%", "62.5%"])
        self.assertIn("按行文本去重", labels(svg))
        self.assertIn("test-archive", svg)
        bars = [r for r in ET.fromstring(svg).iter(SVG + "rect") if r.get("height") == "42"]
        self.assertEqual(len(bars), 8)
        for a, b in zip(bars[::2], bars[1::2]):
            self.assertAlmostEqual(float(a.get("width")) + float(b.get("width")), 452)
        self.assertAlmostEqual(float(bars[2].get("width")) / 452, 9 / 15)

    @unittest.skipUnless(all((ROOT / "data" / name).is_file() for name in qses_archive.TABLES),
                         "Optional QSES data files unavailable")
    def test_full_archive_tables(self):
        summary, _ = qses_archive.analyze_tables(*(ROOT / "data" / k for k in qses_archive.TABLES))
        image = figures.render(self.q, self.c, self.p, summary)["figure3"]
        for cell in ("23,142 / 35,047", "465 / 977", "66.0%", "47.6%"):
            self.assertIn(cell, labels(image))

    def test_greedy_paths_follow_order(self):
        values = labels(self.images["figure4"])
        self.assertEqual(values.count("ABC"), 2)
        self.assertIn("BC", values)
        self.assertIn("AC", values)
        self.assertIn("保留 2 条", values)
        self.assertIn("保留 1 条", values)
        self.assertTrue(any("再删 B 得 0，再删 C 得 1" in s for s in values))
        cfg = config("cases")
        cfg["greedy"]["order"] = ["B", "A", "C"]
        changed = figures.render(self.q, cases.run(cfg), self.p, self.a)
        self.assertEqual(labels(changed["figure4"]).count("保留 1 条"), 2)
        self.assertNotIn("保留 2 条", labels(changed["figure4"]))
