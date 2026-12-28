#!/usr/bin/env python3
"""One command, offline, no dependency installation or shell required."""
import argparse
import filecmp
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent


def check_reference(out):
    """Reference files are read only AFTER all outputs have been generated."""
    ref = ROOT / "reference"
    # Require a complete reference set even if a file was lost in transit.
    required = {"report.html", "results.json", "comparison.csv", "pairs.csv", "differences.csv",
                "specimin.csv", "variants.csv", "qses_pairs.csv", "orders.csv", "corex_recall.csv",
                "distribution.csv", "figure3.csv"}
    required.update(f"table{i}.csv" for i in range(1, 7))
    required.update(f"figure{i}.svg" for i in range(1, 5))
    missing = sorted(name for name in required if not (ref / name).is_file())
    if missing:
        raise SystemExit("Missing reference outputs: " + ", ".join(missing))
    mismatches = []
    for name in sorted(required):
        path = ref / name
        actual = out / path.name
        if not actual.is_file():
            mismatches.append(path.name)
        elif path.suffix == ".json":
            if json.loads(path.read_bytes()) != json.loads(actual.read_bytes()):
                mismatches.append(path.name)
        elif not filecmp.cmp(path, actual, shallow=False):
            mismatches.append(path.name)
    if mismatches:
        raise SystemExit("Different from reference: " + ", ".join(mismatches))
    print("Reference comparison passed.")


def main():
    if sys.version_info < (3, 10):
        raise SystemExit("Python 3.10+ is required")
    if not sys.flags.isolated or not sys.flags.no_site or not sys.flags.dont_write_bytecode:
        os.execv(sys.executable, [sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
                                  *sys.argv[1:]])
    sys.path.insert(0, str(ROOT))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "out")
    parser.add_argument("--verify", action="store_true", help="compare with the included reference run")
    parser.add_argument("--java", metavar="JAVA", help="also cross-check with a JDK executable")
    args = parser.parse_args()
    out = args.out.resolve()
    if out == ROOT or any(base.resolve() == out or base.resolve() in out.parents
                         for base in (ROOT / x for x in ("config", "data", "reference", "slicelab",
                                                          "scripts","examples","tests","docs",".git"))):
        parser.error("Select an output directory separate from sources, inputs and references")
    if out.exists() and (not out.is_dir() or any(p.is_symlink() for p in out.iterdir())):
        parser.error("Output must be a directory without symlink entries")
    tests = unittest.defaultTestLoader.discover(str(ROOT/"tests"))
    if not tests.countTestCases() or not unittest.TextTestRunner().run(tests).wasSuccessful():
        raise SystemExit(1)
    from slicelab.report import generate
    generate(ROOT, out)
    if args.verify:
        check_reference(out)
    if args.java:
        import shutil
        import tempfile
        from scripts.check_java import check
        java = shutil.which(args.java)
        if not java:
            parser.error("Cannot find the specified Java executable")
        work = Path(tempfile.mkdtemp(prefix="jdk-", dir=out))
        summary = check(str(Path(java).resolve()), work)
        print("Java matched", summary["total"], "traces. Details:", work)


if __name__ == "__main__":
    main()
