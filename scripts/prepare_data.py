"""Prepare the minimal, non-executable data bundle from a verified Zenodo archive."""
from pathlib import Path
import argparse
import csv
import hashlib
import io
import sys
import tarfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import qses_archive as q


def prepare(raw, dest):
    if hashlib.sha256(raw).hexdigest() != q.SHA256:
        raise ValueError("Unexpected dataset version")
    dest.mkdir(parents=True, exist_ok=False)
    files = set(q.TABLES) | set(q.SOURCES.values())
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r|gz") as outer:
        for member in outer:
            name = member.name.removeprefix("jss-qses/")
            if not member.isfile() or name not in files:
                continue
            blob = outer.extractfile(member).read()
            if name in q.TABLES:
                if name == "d1.csv":
                    # Retain exact byte sequences, including original line endings.
                    lines = blob.splitlines(keepends=True)
                    blob = lines[0] + b"".join(line for line in lines[1:]
                                                if next(csv.reader([line.decode()]))[2] == "4")
                (dest / name).write_bytes(blob)
            else:
                kind = next(k for k, f in q.SOURCES.items() if f == name)
                sizes = q.source_sizes(blob)
                with (dest / (kind + "_sizes.csv")).open("w", encoding="utf8", newline="") as f:
                    w = csv.writer(f, lineterminator="\n")
                    w.writerow(["program", "slice", "count", "nonblank", "physical", "empty", "marker"])
                    for key, v in sorted(sizes.items()):
                        w.writerow([*key, v["count"], v["nonblank"], v["physical"],
                                    int(v["empty"]), int(v["marker"])])
            files.remove(name)
    if files:
        raise ValueError(f"Missing inputs: {files}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--archive", type=Path)
    source.add_argument("--download-dir", type=Path)
    p.add_argument("--dest", type=Path, required=True, help="new directory")
    a = p.parse_args()
    prepare(q.verified_archive(a.archive, a.download_dir), a.dest)
    print(a.dest)
