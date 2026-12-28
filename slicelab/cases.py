"""Small finite models for §§4.2, 5.2, 7.3, 8.2. No third-party tools."""
from itertools import combinations, permutations


def subsets(items):
    for size in range(len(items) + 1):
        yield from combinations(items, size)


def calls(cfg):
    """Compare context-insensitive backward traversal with same-site summaries.

    There is just one pure, nonrecursive identity function in this graph.
    """
    pairs, target = cfg["pairs"], cfg["target"]
    shared = [(arg, "formal") for arg, _ in pairs] + [("formal", "return")]
    shared.extend(("return", dst) for _, dst in pairs)
    summary = [(arg, dst) for arg, dst in pairs]  # id returns its parameter

    def backward(edges):
        pred = {}
        for src, dst in edges:
            pred.setdefault(dst, []).append(src)
        seen, work = set(), [target]
        while work:
            node = work.pop()
            if node not in seen:
                seen.add(node)
                work.extend(pred.get(node, []))
        return sorted({arg for arg, _ in pairs if arg in seen})

    if not any(end == target for _, end in pairs):
        raise ValueError("Unknown return site")
    return {"shared": backward(shared), "matched": backward(summary),
            "target": target, "pairs": pairs}


def union(cfg):
    """Enumerate deletion candidates. Initialization and emit are fixed."""
    first, second = cfg["increments"]
    def value(kept, b):
        x = cfg["initial"]
        if 1 in kept:
            x += first
        if 2 in kept:
            x += second
        if 3 in kept:
            x -= cfg["subtract_if_true"] if b else cfg["subtract_if_false"]
        return x

    def observe(kept):
        return [value(kept, b) for b in (True, False)]

    full = (1, 2, 3)
    original = observe(full)
    candidates = list(subsets(full))
    # Seek minimal per-input witnesses whose ordered union fails on BOTH inputs.
    feasible = [[s for s in candidates if observe(s)[i] == y]
                for i, y in enumerate(original)]
    for t in feasible[0]:
        for f in feasible[1]:
            both = tuple(sorted(set(t) | set(f)))
            if all(a != b for a, b in zip(observe(both), original)):
                return {"subsets": len(candidates),
                        "rows": [{"label": label, "kept": list(kept),
                                  "values": observe(kept)}
                                 for label, kept in [("原程序", full), ("S_T", t),
                                                     ("S_F", f), ("S_T ∪ S_F", both)]]}
    raise ValueError("No joint failure found for these parameters")


def union_table(cfg, result):
    one, two = cfg["increments"]
    minus = "x-=(b?{}:{})".format(cfg["subtract_if_true"], cfg["subtract_if_false"])
    rows = [["候选", f"x={cfg['initial']}", f"x+={one}", f"x+={two}", minus, "b 真", "b 假"]]
    for row in result["rows"]:
        flags = ["保留" if i in row["kept"] else "删除" for i in (1, 2, 3)]
        rows.append([row["label"], "保留", *flags, *map(str, row["values"])])
    return rows


def greedy(cfg):
    """Deletion order may change. Evaluation order never changes."""
    names = "ABC"
    order, protected = cfg["order"], set(cfg["protect"])
    if sorted(order) != list(names) or not protected <= set(names):
        raise ValueError("Bad order or protected set")

    def evaluate(kept):
        x = cfg["initial"]
        if "A" in kept:
            x = cfg["assign"]
        for node in "BC":
            guard, new = cfg[node.lower()]
            if node in kept and x == guard:
                x = new
        return x

    target = evaluate(names)
    all_values = {"".join(sub): evaluate(sub) for sub in subsets(names)}

    def scan(sequence, locked):
        current, steps = names, []
        while True:
            before = current
            for node in sequence:
                if node not in current or node in locked:
                    continue
                candidate = current.replace(node, "")
                value = evaluate(candidate)
                steps.append({"before": current, "delete": node, "value": value,
                              "accepted": value == target, "candidate": candidate})
                if value == target:
                    current = candidate
            if before == current:
                break
        valid = [s for s, v in all_values.items() if locked <= set(s) and v == target]
        minimum = min(map(len, valid))
        return {"kept": current, "locked": sorted(locked), "steps": steps,
                "minimum": minimum, "optima": [s for s in valid if len(s) == minimum]}

    return {"parameters": cfg, "target": target, "terminals": all_values, "free": scan(order, set()),
            "protected": scan(order, protected),
            "orders": [["".join(p), scan(p, set())["kept"], scan(p, protected)["kept"]]
                       for p in permutations(names)]}


def similarity(reference, prediction):
    """Exact match and ROUGE-L F1 with a rolling LCS row."""
    prev = [0] * (len(prediction) + 1)
    for a in reference:
        row = [0]
        for j, b in enumerate(prediction):
            row.append(prev[j] + 1 if a == b else max(row[-1], prev[j + 1]))
        prev = row
    denom = len(reference) + len(prediction)
    return {"exact": list(reference) == list(prediction), "lcs": prev[-1],
            "f1": 2 * prev[-1] / denom if denom else 1.0}


def run(cfg):
    seq = cfg["prediction"]["reference"]
    i = cfg["prediction"]["omit_position"] - 1
    if not 0 <= i < len(seq):
        raise ValueError("Omission index out of bounds")
    return {"calls": calls(cfg["calls"]), "union": union(cfg["union"]),
            "greedy": greedy(cfg["greedy"]),
            "prediction": similarity(seq, seq[:i] + seq[i + 1:])}
