"""Arithmetic on published summaries. No author tools, network access or local data files."""

from decimal import Decimal


def _pct(n, d):
    """A part-to-whole percentage, kept unrounded until presentation."""
    if not 0 <= n <= d or d <= 0:
        raise ValueError(f"invalid part / total: {n} / {d}")
    return 100 * n / d


def _orbs(p):
    files = p["files"]
    totals = {k: sum(f[k] for f in files.values())
              for k in ("physical", "sloc", "executed", "executable")}
    totals["coverage_pct"] = _pct(totals["executed"], totals["executable"])
    for mode in ("full", "prefix"):
        case = p[mode]
        if files.keys() != case["kept_sloc"].keys():
            raise ValueError("SLOC must cover the same editable files in both runs")
        physical = totals["physical"] - case["deleted"]
        sloc = sum(case["kept_sloc"].values())
        totals[mode] = {
            "kept_physical": physical, "kept_sloc": sloc,
            "physical_pct": _pct(physical, totals["physical"]),
            "sloc_pct": _pct(sloc, totals["sloc"]),
        }
    totals["extra_deleted"] = p["prefix"]["deleted"] - p["full"]["deleted"]
    return totals


def _split(row):
    executable = row["total"] - row["declarations"]
    return {**row, "executable": executable,
            "declarations_pct": _pct(row["declarations"], row["total"]),
            "executable_pct": _pct(executable, row["total"])}


def _pairs(counts):
    total = sum(counts.values())
    return {**counts, "total": total,
            "pct": {k: _pct(n, total) for k, n in counts.items()}}


def _qses(p):
    added = p["qses_sloc"] - p["closure_sloc"]
    nonbrace = p["qses_sloc"] - p["added_brace_lines"]
    changed = p["slices"] - p["unchanged"]
    occurrences = _split(p["occurrences"])
    distinct = _split(p["distinct_text"])
    all_pairs = _pairs(p["orbs_pairs"])
    if all_pairs["total"] != p["slices"] or not 0 < changed <= p["slices"]:
        raise ValueError("inconsistent QSES slice counts")
    if nonbrace - p["closure_sloc"] != occurrences["total"]:
        raise ValueError("non-brace additions disagree with the occurrence count")
    # Both paired distributions in RQ2 place every unreached case in 'shorter'.
    covered = dict(p["orbs_pairs"])
    covered["shorter"] -= p["not_reached"]
    covered = _pairs(covered)
    return {
        "added": added, "nonbrace_sloc": nonbrace, "changed": changed,
        "mean_added_if_changed": occurrences["total"] / changed,
        "mean_delta_pp": float(Decimal(str(p["qses_mean_pct"])) - Decimal(str(p["closure_mean_pct"]))),
        "occurrences": occurrences, "distinct_text": distinct,
        "declaration_delta_pp": occurrences["declarations_pct"] - distinct["declarations_pct"],
        "mean_per_text": {k: occurrences[k] / distinct[k] for k in ("declarations", "executable")},
        "all": all_pairs, "covered": covered,
        "coverage_pct": _pct(covered["total"], all_pairs["total"]),
    }


def _fault(p):
    # Programs and Bugs are separately published means. Neither can replace the other.
    benchmarks = p["benchmarks"]
    sizes = {key: {"programs": len(b["versions"]), "versions": sum(b["versions"].values())}
             for key, b in benchmarks.items()}
    result = {"benchmarks": sizes, "versions": sum(s["versions"] for s in sizes.values()),
              "programs": sum(s["programs"] for s in sizes.values())}
    for unit in ("Programs", "Bugs"):
        slicing = Decimal(p[unit]["slicing"])
        tarantula = Decimal(p[unit]["tarantula"])
        if not (0 <= slicing <= 1 and 0 <= tarantula <= 1):
            raise ValueError("fault localization scores must fall in [0,1]")
        result[unit] = {
            "delta_pp": float(100 * (tarantula - slicing)),
            "inspect_slicing_pct": float(100 * (1 - slicing)),
            "inspect_tarantula_pct": float(100 * (1 - tarantula)),
        }
    result["program_mean_from_benchmarks"] = {
        k: float(sum(Decimal(b[k]) * sizes[name]["programs"] for name, b in benchmarks.items())
                 / result["programs"])
        for k in ("slicing", "tarantula")
    }
    return result


def _specimin(p):
    history = p["history"]
    by_kind = {k: sum(map(len, modes.values())) for k, modes in history.items()}
    issues = sum(by_kind.values())
    ids = {i for modes in history.values() for group in modes.values() for i in group}
    if len(ids) != issues:
        raise ValueError("duplicate historical issue")
    approximate = sum(len(h["both"]) for h in history.values())
    exact = approximate + sum(len(h["exact_only"]) for h in history.values())
    groups = {k: [] for k in ("shorter", "equal", "longer", "unpaired")}
    for name, case in p["single_file"].items():
        s, t = case["specimin"], case["perses"]
        if s is None or t is None:
            key = "unpaired"
        else:
            key = "shorter" if s < t else "longer" if s > t else "equal"
        groups[key].append(name)
    compilation = p["compilation"]
    failures = compilation["crashed"] + compilation["uncompilable"]
    if compilation["compiled"] + failures != compilation["signatures"]:
        raise ValueError("compilation counts do not add up")
    return {
        "issues": issues, "by_kind": by_kind, "approximate": approximate, "exact": exact,
        "approximate_pct": _pct(approximate, issues), "exact_pct": _pct(exact, issues),
        "single_file": groups, "counts": {k: len(v) for k, v in groups.items()},
        "paired": len(p["single_file"]) - len(groups["unpaired"]),
        "projects": sum(compilation["projects"].values()), "compile_failures": failures,
        "compile_pct": _pct(compilation["compiled"], compilation["signatures"]),
    }


def _corex(p):
    failures = {k: sum(v.values()) for k, v in p["failures"].items()}
    subjects = list(p["survey"].values())
    # Check the published All row against benchmark means, not failure-level data.
    means = {k: sum(p["steps"][b][k] for b in failures) / len(failures)
             for k in p["steps"]["All"]}
    recall = {}
    for tool in ("corex", "inpress"):
        values = [s[tool] for s in subjects]
        if not values or not all(0 <= v <= 100 for v in values):
            raise ValueError("expected per-subject recall percentages")
        recall[tool] = sum(values) / len(values)
    return {
        "failures": sum(failures.values()), "by_benchmark": failures,
        "mean_steps_from_benchmarks": means, "subjects": len(subjects),
        "participants": sum(s["participants"] for s in subjects), "recall_pct": recall,
    }


def _thin(p):
    cases = p["cases"]
    counts = {k: sum(c[k] for c in cases.values()) for k in ("thin", "traditional")}
    return {**counts, "cases": len(cases), "ratio": counts["traditional"] / counts["thin"]}


def run(cfg: dict) -> dict:
    """Return the input index alongside independent calculations on its published values."""
    derived = {
        "orbs": _orbs(cfg["orbs"]), "qses": _qses(cfg["qses"]),
        "fault": _fault(cfg["fault"]), "specimin": _specimin(cfg["specimin"]),
        "corex": _corex(cfg["corex"]), "thin": _thin(cfg["thin"]),
    }
    return {"reported": cfg, "derived": derived}


def tables(result: dict) -> dict[str, list[list[str]]]:
    """Format review tables and additional audit rows. All cells are strings."""
    pub, calc = result["reported"], result["derived"]
    table4 = [["需匹配的观测", "删除行数", "保留物理行", "保留 SLOC", "编译次数", "执行次数"]]
    for mode, label in (("full", "全部"), ("prefix", "前")):
        case, row = pub["orbs"][mode], calc["orbs"][mode]
        table4.append([f"{label} {case['observations']} 次", str(case["deleted"]),
                       f"{row['physical_pct']:.0f}%", f"{row['sloc_pct']:.0f}%",
                       str(case["compilations"]), str(case["executions"])])

    table5 = [["汇总单位", "近似动态切片", "Tarantula", "差值（百分点）"]]
    for unit, label in (("Programs", "按程序平均"), ("Bugs", "按故障版本平均")):
        reported = pub["fault"][unit]
        table5.append([f"{label}（{unit}）", reported["slicing"], reported["tarantula"],
                       f"{calc['fault'][unit]['delta_pp']:.2f}"])

    q = calc["qses"]
    figure3 = [["统计口径", "总行数", "声明行数", "其余行数", "声明占比", "其余占比"]]
    for key, label in (("occurrences", "按出现次数"), ("distinct_text", "按行文本去重")):
        row = q[key]
        figure3.append([label, str(row["total"]), str(row["declarations"]), str(row["executable"]),
                        f"{row['declarations_pct']:.1f}%", f"{row['executable_pct']:.1f}%"])

    pairs = [["配对范围", "总对数", "ORBS 较短", "等长", "ORBS 较长"]]
    for key, label in (("all", "全部"), ("covered", "按原文排除空 main")):
        pairs.append([label] + [str(q[key][k]) for k in ("total", "shorter", "equal", "longer")])

    single_file = [["问题", "Specimin 行数", "Perses 行数", "Specimin 相对长度"]]
    labels = {"shorter": "较短", "equal": "等长", "longer": "较长", "unpaired": "不可比"}
    groups = calc["specimin"]["single_file"]
    for issue, case in pub["specimin"]["single_file"].items():
        label = next(labels[k] for k, group in groups.items() if issue in group)
        sizes = [str(case[k]) if case[k] is not None else "未复现" for k in ("specimin", "perses")]
        single_file.append([issue, *sizes, label])

    recall = [["样例", "评阅人数", "CoReX 召回率", "InPreSS 召回率"]]
    for name, s in pub["corex"]["survey"].items():
        recall.append([name, str(s["participants"]), f"{s['corex']}%", f"{s['inpress']}%"])
    avg = calc["corex"]["recall_pct"]
    recall.append(["样例等权均值", "—", f"{avg['corex']:.0f}%", f"{avg['inpress']:.0f}%"])
    return {"table4": table4, "table5": table5, "figure3": figure3, "qses_pairs": pairs,
            "specimin": single_file, "corex_recall": recall}
