"""Join file measurements and author tables by the pair (program, criterion)."""
import csv
from hashlib import sha256
from scripts import qses_archive as q


def size_index(path):
    index = {}
    with path.open(encoding="utf8", newline="") as f:
        for line in csv.DictReader(f):
            key = line["program"], line["slice"]
            if key in index:
                raise ValueError(f"Repeated entry {key}")
            row = {k: int(line[k]) for k in ("count", "nonblank", "physical")}
            if not 0 <= row["count"] <= row["nonblank"] <= row["physical"]:
                raise ValueError(f"Invalid counts for {key}")
            for flag in ("empty", "marker"):
                if line[flag] not in ("0", "1"):
                    raise ValueError(f"Bad {flag} flag for {key}")
                row[flag] = line[flag] == "1"
            index[key] = row
    return index


def run(folder):
    report, rows = q.analyze_tables(*(folder / file for file in q.TABLES))
    indexes = {}
    for kind in q.SOURCES:
        path = folder / (kind + "_sizes.csv")
        indexes[kind] = size_index(path)
        report["dataset"]["input_sha256"][path.name] = sha256(path.read_bytes()).hexdigest()
    report["source_files"] = q.audit_sizes(rows, indexes)
    return report, rows


def distributions(summary):
    out = [["统计口径", "切片对数", "ORBS 较短", "等长", "ORBS 较长"]]
    for title, group in [("作者 CSV", summary), ("文件重计", summary["source_files"])]:
        for key, label in (("all", "全部"), ("nonempty_main", "去空 main")):
            r = group["orbs_vs_qses"][key]
            out.append([title + " · " + label] +
                       [str(r[k]) for k in ("pairs", "shorter", "equal", "longer")])
    return out
