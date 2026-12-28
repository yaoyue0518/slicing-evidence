"""图 1 与表 2。行号对齐 examples/Quote.java，依赖图仅建模此例。"""

from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class Variant:
    label: str
    rate: int = 10
    nullable: bool = True
    read_rate: bool = True
    line5: str = "if (vip) p = 8;"
    expr: str = "p + i"

    @property
    def valid(self):
        # 此候选空间中，p 的声明只能来自第 4 行或改写后的第 5 行。
        return self.read_rate or self.line5 == "int p = 8;"

    @property
    def warning(self):
        # T 只读 Integer 的注解。删除拆箱点时 E 不存在，不能记成“无警告”。
        return self.nullable if self.read_rate else None


VARIANTS = {
    "original": Variant("原程序"),
    "plus_one": Variant("第 7 行用 p + 1", expr="p + 1"),
    "rate_12": Variant("第 2 行初值改为 12", rate=12),
    "no_annotation": Variant("第 2 行去掉 @Nullable", nullable=False),
    "no_override": Variant("删除第 5 行", line5=""),
    "missing_declaration": Variant("删除第 4 行", read_rate=False),
    "merged_declaration": Variant("删除第 4 行，第 5 行改为 int p = 8;",
                                  read_rate=False, line5="int p = 8;"),
    "multiply": Variant("第 7 行用 p * i", expr="p * i"),
}


def java_source(source: str, name: str) -> str:
    """在原版 Java 上构造独立候选。留空被删除的行，以便对照原文。"""
    variant = VARIANTS[name]
    lines = source.splitlines()
    for line, old, new in (
        (2, "@Nullable Integer rate = 10;",
         ("@Nullable " if variant.nullable else "") + f"Integer rate = {variant.rate};"),
        (4, "int p = rate;", "int p = rate;" if variant.read_rate else ""),
        (5, "if (vip) p = 8;", variant.line5),
        (7, "int y = p + i;", f"int y = {variant.expr};"),
    ):
        if lines[line - 1].strip() != old:
            raise ValueError(f"Quote.java 第 {line} 行与图 1 不符")
        lines[line - 1] = lines[line - 1].replace(old, new).rstrip()
    return "\n".join(lines) + "\n"


# 图 1 的静态入边。单独表示同行的谓词、赋值以及 for 的三个操作。
# 数据边取所有可能到达的定义，包括循环携带的 i。
DATA = {
    "4.p": ["2.rate"],
    "5.test": ["3.vip"],
    "6.test": ["6.init", "6.step", "3.n"],
    "6.step": ["6.init", "6.step"],
    "7.y": ["4.p", "5.p", "6.init", "6.step"],
    "8.emit": ["7.y"],
}
CONTROL = {"5.p": "5.test", "6.step": "6.test", "7.y": "6.test", "8.emit": "6.test"}


def _execute(vip, n, variant, trace=None):
    if type(vip) is not bool or type(n) is not int or not 1 <= n <= 100:
        raise ValueError("vip 必须是布尔值，n 必须是 1..100 的整数")
    if not variant.valid:
        raise ValueError("变量 p 未声明")

    counts, latest = Counter(), {}

    def record(node, value, defines=None, reads=()):
        if trace is None:
            return
        counts[node] += 1
        event = f"{node}#{counts[node]}"
        # 先读再写，保证 ++i 依赖前一个定义。
        trace[event] = {
            "value": value,
            "data": {var: latest[var] for var in reads},
            "control": latest.get(CONTROL.get(node)),
        }
        latest[node] = event
        if defines:
            latest[defines] = event

    record("2.rate", variant.rate, "rate")
    record("3.vip", vip, "vip")
    record("3.n", n, "n")
    if variant.read_rate:
        p = variant.rate
        record("4.p", p, "p", ["rate"])
    if variant.line5 == "int p = 8;":
        p = 8
        record("5.declare", p, "p")
    elif variant.line5:
        record("5.test", vip, reads=["vip"])
        if vip:
            p = 8
            record("5.p", p, "p")

    output = []
    i = 1
    record("6.init", i, "i")
    while True:
        record("6.test", i <= n, reads=["i", "n"])
        if i > n:
            return output
        if variant.expr == "p + 1":
            y = p + 1
        elif variant.expr == "p * i":
            y = p * i
        else:
            y = p + i
        record("7.y", y, "y", ["p"] if variant.expr == "p + 1" else ["p", "i"])
        output.append(y)
        record("8.emit", y, reads=["y"])
        i += 1
        record("6.step", i, "i", ["i"])


def execute(vip: bool, n: int, name: str = "original") -> list[int]:
    return _execute(vip, n, VARIANTS[name])


def _backward(graph, criterion):
    seen, stack = set(), [criterion]
    while stack:
        node = stack.pop()
        if node not in seen:
            seen.add(node)
            stack.extend(graph.get(node, ()))
    return seen


def _lines(nodes):
    return sorted({int(node.split(".")[0]) for node in nodes})


def slicing(vip: bool, n: int, occurrence: int) -> dict:
    """对原程序第 8 行第 occurrence 次调用作后向查询，次数从 1 开始。"""
    trace = {}
    output = _execute(vip, n, VARIANTS["original"], trace)
    if type(occurrence) is not int or not 1 <= occurrence <= n:
        raise ValueError("观测次数必须在 1..n 内")
    target = f"8.emit#{occurrence}"
    static_graph = {node: list(edges) for node, edges in DATA.items()}
    for node, predicate in CONTROL.items():
        static_graph.setdefault(node, []).append(predicate)
    dynamic_graph = {}
    for event, entry in trace.items():
        dynamic_graph[event] = list(entry["data"].values())
        if entry["control"]:
            dynamic_graph[event].append(entry["control"])

    static = _backward(static_graph, "8.emit")
    covered = {event.split("#")[0] for event in trace}
    dynamic = _backward(dynamic_graph, target)
    return {
        "vip": vip, "n": n, "criterion": target, "output": output,
        "static_data": DATA, "static_control": CONTROL,
        "static_nodes": sorted(static), "static_lines": _lines(static),
        "covered_nodes": sorted(covered), "covered_lines": _lines(covered),
        "intersection_nodes": sorted(static & covered),
        "intersection_lines": _lines(static & covered),
        "trace": trace,
        "dynamic_events": [event for event in trace if event in dynamic],
        "dynamic_lines": _lines(dynamic),
    }


def _evaluate(name, reference):
    variant = VARIANTS[name]
    summary = {"label": variant.label, "valid": variant.valid,
               "warning": variant.warning,
               "preserves_warning": variant.warning == VARIANTS["original"].warning}
    if not variant.valid:
        # 式 (1) 中 V 不成立，不能执行，也没有可比较的运行时观测。
        return dict(summary, error="变量 p 未声明", A=False, B=False, full=False)

    outputs = {d: execute(*d, name) for d in reference}
    first_matches = sum(ys[0] == reference[d][0] for d, ys in outputs.items())
    full_matches = {d for d, ys in outputs.items() if ys == reference[d]}
    first_diff = None
    for d, ys in outputs.items():
        if d not in full_matches:
            i = next(i for i, y in enumerate(ys) if y != reference[d][i])
            first_diff = {"vip": d[0], "n": d[1], "occurrence": i + 1,
                          "expected": reference[d][i], "actual": ys[i]}
            break
    return dict(summary, A=first_matches == len(reference), B=(True, 3) in full_matches,
                full=len(full_matches) == len(reference),
                first_matches=first_matches, full_matches=len(full_matches),
                matches_by_user={"regular": sum(not v for v, n in full_matches),
                                 "vip": sum(v for v, n in full_matches)},
                regular_first=outputs[False, 3][0], vip_first=outputs[True, 3][0],
                vip_three=outputs[True, 3], first_difference=first_diff)


def run(cfg: dict) -> dict:
    lo, hi = cfg["n_min"], cfg["n_max"]
    if type(lo) is not int or type(hi) is not int or not 1 <= lo <= 3 <= hi <= 100:
        raise ValueError("件数区间须在 1..100 内并包含要求 B 的 n=3")
    reference = {(v, n): execute(v, n) for v in (False, True) for n in range(lo, hi + 1)}
    variants = {name: _evaluate(name, reference) for name in VARIANTS}

    # 式 (3) 的有限实例：在同一候选空间中，将完整序列投影到首项。
    full = [name for name, row in variants.items() if row["full"]]
    first = [name for name, row in variants.items() if row["A"]]
    return {
        "input_count": len(reference),
        "variants": variants,
        "projection": {"full_candidates": full, "A_candidates": first,
                       "full_implies_A": set(full) <= set(first)},
        "slicing": slicing(**cfg["trace"]),
    }


def table(result: dict) -> list[list[str]]:
    rows = [["相对图 1 的改动", "普通首项", "会员首项", "会员三件", "拆箱警告"]]
    for name in ("original", "plus_one", "rate_12", "no_annotation"):
        row = result["variants"][name]
        sequence = "⟨" + ",".join(map(str, row["vip_three"])) + "⟩"
        rows.append([row["label"], str(row["regular_first"]), str(row["vip_first"]),
                     sequence, "有" if row["warning"] else "无"])
    return rows
