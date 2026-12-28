"""Data joins, counting conventions and independent checks of the optional archive."""

import io
from pathlib import Path
import tarfile
import unittest

from scripts import qses_archive as qa

DATA = Path(__file__).resolve().parents[1] / "data"

# Synthetic rows exercise reversed order, identical names in two programs, and
# deliberately invalid static/added fields in do.csv. No Zenodo access required.
Q = (b"program,slice,delta,original_sloc,original_sloc_wo,static_slice_size_wo,"
     b"QSES_slice_sloc,QSES_slice_sloc_wo,added_lines\n"
     b"p,s,1,18,12,9,15,11,2\n"
     b"p,s,4,18,12,6,10,8,2\n"
     b"t,s,4,12,10,4,6,4,0\n")
O = (b"program,slice,delta,original_sloc,original_sloc_wo,static_slice_size_wo,"
     b"ORBS_slice_sloc,ORBS_slice_sloc_wo,added_lines\n"
     b"t,s,4,12,10,99,9,7,99\n"
     b"p,s,4,18,12,99,3,1,99\n")
LINES = b"int item;\nint item;\n"


class AuditTest(unittest.TestCase):
    def test_key_join_and_averaging(self):
        s, rows = qa._analyze(Q, O, LINES)
        self.assertEqual([r["orbs"] for r in rows], [1, 7])
        self.assertEqual(s["orbs_vs_qses"]["nonempty_main"]["longer"], 1)
        self.assertEqual(s["declarations"]["occurrences"]["declaration"], 2)
        self.assertEqual(s["declarations"]["unique_texts"]["declaration"], 1)
        self.assertEqual(s["mean_pct"]["static"], 45.0)
        self.assertAlmostEqual(s["sensitivity_pct"]["ratio_of_totals"]["static"], 1000 / 22)

    def test_fail_on_invalid_tables(self):
        for bad_q, bad_o, lines in [
            (Q + Q.splitlines(keepends=True)[-1], O, LINES),
            (Q, O.replace(b"t,s", b"x,s"), LINES),
            (Q, O.replace(b"12,10", b"12,11"), LINES),
            (Q.replace(b"10,8,2", b"10,8,1"), O, LINES),
            (Q, O, b"int item;\n"),
        ]:
            with self.assertRaises(ValueError):
                qa._analyze(bad_q, bad_o, lines)

    def test_source_count_and_empty_main(self):
        contents = {"a": b"\nint main(void)\n{\n\n}\n",
                    "b": b"\nint main()\n{\nreturn 1;\n}\n"}
        blob = io.BytesIO()
        with tarfile.open(fileobj=blob, mode="w:gz") as archive:
            for name, data in contents.items():
                member = tarfile.TarInfo(f"test//p_slices/w4/{name}.c")
                member.size = len(data)
                archive.addfile(member, io.BytesIO(data))
        counts = qa.source_sizes(blob.getvalue())
        self.assertTrue(counts["p", "a"]["empty"])
        self.assertEqual(counts["p", "a"]["count"], 1)
        self.assertEqual(counts["p", "a"]["nonblank"], 3)
        self.assertFalse(counts["p", "b"]["empty"])
        self.assertEqual(counts["p", "b"]["count"], 2)

    @unittest.skipUnless(all((DATA / name).is_file() for name in qa.TABLES),
                         "Optional QSES table subset unavailable")
    def test_zenodo_subset(self):
        summary, rows = qa.analyze_tables(*(DATA / name for name in qa.TABLES))
        self.assertEqual((summary["programs"], len(rows)), (62, 2741))
        self.assertAlmostEqual(summary["mean_pct"]["static"], 48.26739117680452)
        self.assertEqual(summary["additions"]["total"], 35047)
        self.assertEqual(summary["declarations"]["occurrences"]["declaration"], 23142)
        self.assertEqual(summary["declarations"]["unique_texts"]["declaration"], 465)
        for group, expected in (("all", (2437, 296, 8)), ("nonempty_main", (1724, 296, 8))):
            result = summary["orbs_vs_qses"][group]
            self.assertEqual(tuple(result[k] for k in ("shorter", "equal", "longer")), expected)
