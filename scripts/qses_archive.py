"""Independently audit Stiévenart et al.'s QSES dataset (Zenodo 7702888)."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import tarfile
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from statistics import mean
from urllib.request import urlopen

FILENAME = "jss-qses.tar.gz"
URL = f"https://zenodo.org/api/records/7702888/files/{FILENAME}/content"
SIZE = 18_379_953
SHA256 = "8cce038616bfe7cba7c0991dd9dd4699b0d9309b2af433f34a8607be5390c91f"
TABLES = ("d1.csv", "do.csv", "w4-added-lines")
SOURCES = {"qses": "qses_slices_w4.tar.gz", "orbs": "orbs_slices.tar.gz"}
# Dataset-specific prefix heuristic described in the archive's README and bin/filter.
# This is deliberately not a C parser. Keep leading spaces and match prefixes literally.
PREFIXES = (
    b"#include double enum extern char float int long register short static struct "
    b"typedef unsigned void volatile arg_list const treeNode uint32 matrix planet"
).split()
PREFIXES = tuple(PREFIXES)


def count_declarations(lines: list[bytes] | set[bytes]) -> dict:
    n = sum(line.startswith(PREFIXES) or re.match(rb"}[a-zA-Z0-9_]*;", line) is not None
            for line in lines)
    return {"total": len(lines), "declaration": n, "other": len(lines) - n,
            "declaration_pct": 100 * n / len(lines) if lines else None}


def index_table(data: bytes) -> dict:
    """Select the window used in RQ1/RQ2. Row order need not match across tables."""
    result = {}
    for record in csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")):
        if int(record["delta"]) != 4:
            continue
        key = (record["program"], record["slice"])
        if not all(key) or key in result:
            raise ValueError(f"Missing or repeated program/slice key at delta=4: {key}")
        result[key] = record
    if not result:
        raise ValueError("No delta=4 records")
    return result


def compare(orbs: int, qses: int) -> str:
    return "shorter" if orbs < qses else "longer" if orbs > qses else "equal"


def comparison(rows: list[dict], prefix: str = "") -> dict:
    def group(selected):
        counts = Counter(r[prefix + "orbs_vs_qses"] for r in selected)
        return {
            "pairs": len(selected),
            **{key: counts[key] for key in ("shorter", "equal", "longer")},
            **{key + "_total": sum(r[prefix + key] for r in selected) for key in SOURCES},
        }

    keep = [r for r in rows if not r["empty_main"]]
    return {
        "all": group(rows),
        "nonempty_main": group(keep),
        "empty_main_count": len(rows) - len(keep),
        "longer_cases": [r["slice"] for r in rows if r[prefix + "orbs_vs_qses"] == "longer"],
    }


def analyze_tables(d1: Path, do: Path, additions: Path) -> tuple[dict, list[dict]]:
    """Public offline API for the two CSV tables and unprotected line text."""
    return _analyze(*(Path(p).read_bytes() for p in (d1, do, additions)))


def _analyze(d1: bytes, do: bytes, additions: bytes) -> tuple[dict, list[dict]]:
    qses, orbs = index_table(d1), index_table(do)
    if qses.keys() != orbs.keys():
        raise ValueError(f"Unpaired criteria: {sorted(qses.keys() ^ orbs.keys())[:5]}")
    rows = []
    for program, name in sorted(qses):
        a, b = qses[program, name], orbs[program, name]
        if any(int(a[k]) != int(b[k]) for k in ("original_sloc", "original_sloc_wo")):
            raise ValueError(f"Inconsistent denominators: {program}/{name}")
        # The authors explicitly warn against using the static size in do.csv.
        n, c, q, o = (int(a["original_sloc_wo"]), int(a["static_slice_size_wo"]),
                      int(a["QSES_slice_sloc_wo"]), int(b["ORBS_slice_sloc_wo"]))
        if not (0 <= c <= q <= n and 0 < o <= n and q - c == int(a["added_lines"])):
            raise ValueError(f"Invalid slice sizes or additions: {program}/{name}")
        rows.append({
            "program": program, "slice": name, "delta": 4, "original": n, "static": c,
            "qses": q, "orbs": o, "added": q - c, "orbs_vs_qses": compare(o, q),
            "original_with_braces": int(a["original_sloc"]),
            "qses_with_braces": int(a["QSES_slice_sloc"]),
            "orbs_with_braces": int(b["ORBS_slice_sloc"]),
            # CSV proxy, checked against the actual source text in full-archive mode.
            "empty_main": o == 1 and int(b["ORBS_slice_sloc"]) == 3,
        })

    lines = additions.splitlines()
    positive = [r["added"] for r in rows if r["added"] > 0]
    if len(lines) != sum(positive):
        raise ValueError("Line count in w4-added-lines does not match sum(QSES - static)")
    grouped = defaultdict(list)
    for r in rows:
        grouped[r["program"]].append(r)
    totals = {key: sum(r[key] for r in rows)
              for key in ("original", "static", "qses", "orbs", "qses_with_braces")}

    def means(group):
        return {k: 100 * mean(r[k] / r["original"] for r in group)
                for k in ("static", "qses", "orbs")}

    pct = means(rows)
    by_program = [means(group) for group in grouped.values()]
    summary = {
        "dataset": {"doi": "10.5281/zenodo.7702888", "delta": 4,
                    "license_in_readme": "CC BY 4.0 (data), MIT (code)",
                    "input_sha256": {name: hashlib.sha256(data).hexdigest()
                                     for name, data in zip(TABLES, (d1, do, additions))}},
        "programs": len(grouped), "pairs": len(rows), "totals": totals, "mean_pct": pct,
        "mean_difference_pp": pct["qses"] - pct["static"],
        "sensitivity_pct": {
            "rounded_one_decimal": {k: round(v, 1) for k, v in pct.items()},
            "truncated_one_decimal": {k: math.trunc(10 * v) / 10 for k, v in pct.items()},
            "equal_program_weight": {k: mean(p[k] for p in by_program) for k in pct},
            "ratio_of_totals": {k: 100 * totals[k] / totals["original"] for k in pct},
        },
        "additions": {
            "total": sum(positive), "zero": len(rows) - len(positive), "nonzero": len(positive),
            "mean_nonzero": mean(positive) if positive else None, "max": max(positive, default=0),
            "brace_only": totals["qses_with_braces"] - totals["qses"],
            "programs_all_zero": sum(all(r["added"] == 0 for r in g) for g in grouped.values()),
            "programs_all_positive": sum(all(r["added"] > 0 for r in g) for g in grouped.values()),
        },
        "declarations": {"occurrences": count_declarations(lines),
                         "unique_texts": count_declarations(set(lines))},
        "orbs_vs_qses": comparison(rows),
    }
    return summary, rows


def source_sizes(blob: bytes) -> dict:
    """Inspect files as bytes. Never unpack to disk, build, or execute archive code."""
    result = {}
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r|gz") as bundle:
        for member in bundle:
            path = PurePosixPath(member.name)
            if not (member.isfile() and path.suffix == ".c" and path.parent.name == "w4"):
                continue
            key = (path.parent.parent.name.removesuffix("_slices"), path.stem)
            if key in result:
                raise ValueError(f"Duplicate source file key: {key}")
            data = bundle.extractfile(member).read()
            physical = data.splitlines()
            lines = [s for line in physical if (s := line.strip())]
            empty = (len(lines) == 3 and lines[1:] == [b"{", b"}"]
                     and re.fullmatch(rb"int main\(.*\)", lines[0]) is not None)
            result[key] = {
                "count": sum(s not in (b"{", b"}") for s in lines),
                "nonblank": len(lines), "physical": len(physical),
                "empty": empty, "marker": b"ORBS:" in data,
            }
    return result


def check_sources(rows: list[dict], data: dict[str, bytes]) -> dict:
    return audit_sizes(rows, {kind: source_sizes(data[name]) for kind, name in SOURCES.items()})


def audit_sizes(rows: list[dict], indexes: dict) -> dict:
    keys = {(r["program"], r["slice"]) for r in rows}
    report = {}
    for kind in SOURCES:
        files = indexes[kind]
        if missing := keys - files.keys():
            raise ValueError(f"Missing {kind} sources: {sorted(missing)[:5]}")
        differences = defaultdict(Counter)
        for row in rows:
            key = row["program"], row["slice"]
            rec = files[key]
            if kind == "orbs" and rec["empty"] != row["empty_main"]:
                raise ValueError(f"Empty-main proxy mismatch: {key}")
            row["file_" + kind] = rec["count"]
            row["file_" + kind + "_physical"] = rec["physical"]
            row["file_" + kind + "_marker"] = rec["marker"]
            row["file_" + kind + "_with_braces"] = rec["nonblank"]
            if delta := rec["count"] - row[kind]:
                differences[key[0]][delta] += 1
        report[kind] = {
            "files": len(files), "unpaired": [list(k) for k in sorted(files.keys() - keys)],
            "mismatches": sum(c.total() for c in differences.values()),
            "mismatches_by_program": {prog: c.total() for prog, c in differences.items()},
            "file_minus_table_histogram": {prog: dict(c) for prog, c in differences.items()},
            "mismatches_with_braces": sum(r["file_" + kind + "_with_braces"] !=
                                          r[kind + "_with_braces"] for r in rows),
            "nonempty_without_marker": sum(not files[k]["marker"] and not files[k]["empty"]
                                           for k in keys),
            "verified_empty_main": sum(files[k]["empty"] for k in keys),
        }
    for r in rows:
        r["file_orbs_vs_qses"] = compare(r["file_orbs"], r["file_qses"])
    report["orbs_vs_qses"] = comparison(rows, "file_")
    report["changed_comparisons"] = [r["slice"] for r in rows
                                     if r["file_orbs_vs_qses"] != r["orbs_vs_qses"]]
    report["different_physical_lengths"] = [r["slice"] for r in rows
                                            if r["file_qses_physical"] != r["file_orbs_physical"]]
    return report


def verified_archive(path: Path | None, download_dir: Path | None) -> bytes:
    if path is None:
        path = download_dir / FILENAME
        if path.exists() or path.is_symlink():
            raise FileExistsError(f"{path} exists. Use --archive to reuse it.")
        try:
            with urlopen(URL, timeout=90) as response:
                raw = response.read(SIZE + 1)
        except OSError:
            # A system curl may use a different, valid OS certificate store.
            import subprocess
            raw = subprocess.check_output(["curl", "--proto", "=https", "--proto-redir",
                                           "=https", "-fsSL", "--max-time", "300", URL])
    else:
        with path.open("rb") as src:
            raw = src.read(SIZE + 1)
    if len(raw) != SIZE or hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("Archive size or SHA-256 mismatch for Zenodo 7702888")
    if download_dir is not None:
        download_dir.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as dest:
            dest.write(raw)
    return raw


def analyze_archive(raw: bytes) -> tuple[dict, list[dict]]:
    names = set(TABLES) | set(SOURCES.values())
    data = {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r|gz") as bundle:
        for member in bundle:
            name = member.name.removeprefix("jss-qses/")
            if member.isfile() and name in names:
                data[name] = bundle.extractfile(member).read()
                if data.keys() == names:
                    break
    summary, rows = _analyze(*(data[name] for name in TABLES))
    summary["dataset"].update(url=URL, archive_sha256=hashlib.sha256(raw).hexdigest())
    summary["source_files"] = check_sources(rows, data)
    return summary, rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--archive", type=Path, help="existing jss-qses.tar.gz, offline")
    inputs.add_argument("--download-dir", type=Path, help="download the 18.38 MB Zenodo archive here")
    inputs.add_argument("--tables-dir", type=Path, help="offline CSV and w4-added-lines directory")
    parser.add_argument("--output-dir", type=Path, required=True, help="destination for JSON and CSV")
    args = parser.parse_args()
    try:
        folder = args.output_dir
        summary_path, pairs_path = folder / "qses_summary.json", folder / "qses_pairs.csv"
        if any(p.exists() or p.is_symlink() for p in (summary_path, pairs_path)):
            raise FileExistsError("Use a new output directory to avoid overwriting an earlier audit")
        if args.tables_dir:
            summary, rows = analyze_tables(*(args.tables_dir / key for key in TABLES))
        else:
            summary, rows = analyze_archive(verified_archive(args.archive, args.download_dir))
        folder.mkdir(parents=True, exist_ok=True)
        with pairs_path.open("x", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        with summary_path.open("x", encoding="utf-8") as out:
            json.dump(summary, out, ensure_ascii=False, indent=2)
            out.write("\n")
        print(f'{len(rows)} pairs across {summary["programs"]} programs')
        print(summary_path)
        print(pairs_path)
    except (OSError, EOFError, ValueError, KeyError, csv.Error, tarfile.TarError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
