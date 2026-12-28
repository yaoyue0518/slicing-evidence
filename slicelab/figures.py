"""Standalone, accessible SVG illustrations of the four examples in the review."""

from math import atan2, degrees
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring

from . import quote


INK, MUTED, LINE = "#172d43", "#4c6275", "#cedbe1"
TEAL, RUST, PALE, WASH = "#00666b", "#914119", "#f1f5f7", "#dff3ee"
WARM, WHITE = "#fcece3", "#ffffff"
SANS = "Arial, PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif"
MONO = "Menlo, Consolas, Liberation Mono, monospace"


class _Svg:
    """ElementTree escapes source code and data labels for HTML and standalone XML."""

    def __init__(self, num, title, description, height=456):
        self.root = Element("svg", xmlns="http://www.w3.org/2000/svg",
                            viewBox=f"0 0 1100 {height}", width="1100", height=str(height),
                            role="img", style="max-width:100%;height:auto")
        SubElement(self.root, "title").text = f"图 {num}　{title}"
        SubElement(self.root, "desc").text = description
        self.box(0, 0, 1100, height, WHITE)
        self.text(32, 44, f"图 {num}", 22, TEAL, bold=True)
        self.text(110, 45, title, 27, bold=True)
        self.line(32, 68, 1068, 68)

    def text(self, x, y, value, size=20, color=INK, *, bold=False, mono=False, anchor="start"):
        attrs = {"font-size": str(size), "font-family": MONO if mono else SANS,
                 "font-weight": "700" if bold else "400", "text-anchor": anchor}
        SubElement(self.root, "text", attrs, x=str(x), y=str(y), fill=color).text = str(value)

    def box(self, x, y, w, h, fill, stroke="none"):
        SubElement(self.root, "rect", x=str(x), y=str(y), width=str(w), height=str(h),
                   fill=fill, stroke=stroke)

    def line(self, x, y, u, v, color=LINE, width=1, dashed=False):
        attrs = {"stroke-width": str(width)}
        if dashed:
            attrs["stroke-dasharray"] = "7 5"
        SubElement(self.root, "line", attrs, x1=str(x), y1=str(y), x2=str(u), y2=str(v),
                   stroke=color)

    def arrow(self, x, y, u, v, color, dashed=False):
        # Local paths avoid marker-id collisions between four inline SVGs.
        self.line(x, y, u, v, color, 2.6, dashed)
        angle = degrees(atan2(v - y, u - x))
        SubElement(self.root, "path", d="M 0 0 L -12 -6 L -12 6 Z", fill=color,
                   transform=f"translate({u} {v}) rotate({angle:.2f})")

    def node(self, x, y, text, color=INK, fill=PALE, width=110):
        self.box(x - width / 2, y - 24, width, 48, fill, color)
        self.text(x, y + 7, text, 22, color, bold=True, mono=True, anchor="middle")

    def svg(self):
        return tostring(self.root, encoding="unicode")


def _quotation(result):
    original = result["variants"]["original"]
    vip = original["vip_three"]
    n = len(vip)
    regular = quote.execute(False, n)
    warning = "可能对空引用拆箱" if original["warning"] else "未触发拆箱警告"
    fig = _Svg(1, "报价方法的拆箱诊断与运行时输出",
               f"第 4 行{warning}。购买 {n} 件时，普通用户输出 {regular}，会员输出 {vip}。", 492)
    source = (Path(__file__).resolve().parents[1] / "examples" / "Quote.java").read_text(encoding="utf-8")
    lines = quote.java_source(source, "original").splitlines()[:10]
    fig.box(32, 88, 534, 346, PALE)
    for number, code in enumerate(lines, 1):
        y = 119 + (number - 1) * 32
        if number in (4, 8):
            color = RUST if number == 4 else TEAL
            fig.box(32, y - 23, 534, 32, WARM if number == 4 else WASH)
            fig.box(32, y - 23, 5, 32, color)
            fig.arrow(566, y - 7, 613, y - 7, color)
        fig.text(72, y, number, 17, MUTED, anchor="end")
        indent = len(code) - len(code.lstrip())
        fig.text(92 + 8 * indent, y, code.lstrip(), 20, RUST if number == 2 else INK, mono=True)
    fig.text(629, 118, "静态观测 E　·　第 4 行", 22, RUST, bold=True)
    fig.text(629, 158, "将 Integer 赋给 int 时发生隐式拆箱。")
    fig.text(629, 216, warning, 24, RUST, bold=True)
    fig.line(629, 247, 1068, 247)
    fig.text(629, 289, f"运行时观测 C　·　第 8 行　·　n = {n}", 22, TEAL, bold=True)
    for y, label, values in ((336, "vip = false", regular), (397, "vip = true", vip)):
        fig.text(629, y + 7, label, 20, mono=True)
        for i, value in enumerate(values):
            fig.node(853 + i * 88, y, value, TEAL, WASH, 72)
    fig.text(32, 468, "图中省略辅助定义。示例检查器只读取字段注解，emit 按调用顺序记录参数。", 18, MUTED)
    return fig.svg()


def _calls(data):
    pairs, target = data["pairs"], data["target"]
    if len(pairs) != 2:
        raise ValueError("Figure 2 requires two calls to id")
    shared, matched = data["shared"], data["matched"]
    extra = "、".join(arg for arg in shared if arg not in matched)
    fig = _Svg(2, f"从返回值 {target} 回溯到 id 的实参",
               f"共享函数体时可达 {'、'.join(shared)}，按调用点匹配后可达 {'、'.join(matched)}。")
    fig.line(550, 91, 550, 381)
    fig.text(32, 109, "（a）共享函数体", 22, bold=True)
    fig.text(581, 109, "（b）按调用点匹配", 22, bold=True)
    fig.box(204, 179, 151, 94, PALE, LINE)
    for y, label in ((215, "id(x)"), (248, "return x")):
        fig.text(280, y, label, 20, mono=True, anchor="middle")
    for i, (arg, dst) in enumerate(pairs):
        y = 162 + 128 * i
        end = 201 + 50 * i
        active = dst == target
        fig.node(90, y, arg, TEAL if active else RUST, WASH if active else WARM)
        fig.node(464, y, dst, TEAL if active else MUTED, WASH if active else PALE)
        # The two dashed edges together switch callers in the shared procedure.
        fig.arrow(146, y, 203, end, TEAL if active else RUST, not active)
        fig.arrow(356, end, 408, y, RUST if active else MUTED, active)

        color, fill = (TEAL, WASH) if active else (MUTED, PALE)
        fig.node(642, y, arg, color, fill)
        fig.node(1008, y, dst, color, fill)
        fig.arrow(698, y, 952, y, color)
        fig.text(825, y - 12, f"{dst} = id({arg})", 18, color, mono=True, anchor="middle")
    fig.text(32, 365, f"回溯结果　{'、'.join(shared)}", 22, RUST, bold=True)
    fig.text(581, 365, f"回溯结果　{'、'.join(matched)}", 22, TEAL, bold=True)
    fig.line(32, 388, 1068, 388)
    fig.text(32, 428, f"箭头表示值的流向。虚线从 {extra} 进入函数，却返回到 {target} 所在的调用点，形成错配。", 19, MUTED)
    return fig.svg()


def _classification(published, archive):
    paper = published["derived"]["qses"]
    revised = archive["declarations"]
    fig = _Svg(3, "QSES 相对静态闭包新增行中的声明占比",
               "分别按出现次数和行文本去重比较原论文计数与归档分类更正后的计数。", 486)
    for x, title in ((32, "统计口径"), (242, "分类版本"), (386, "声明数 / 总数")):
        fig.text(x, 110, title, 19, MUTED, bold=True)
    for x, fill, title in ((616, TEAL, "声明"), (791, "#dce6ed", "其他行")):
        fig.box(x, 93, 24, 18, fill)
        fig.text(x + 33, 110, title, 19, MUTED, bold=True)
    for i, (label, key, revised_key) in enumerate((
        ("按出现次数", "occurrences", "occurrences"),
        ("按行文本去重", "distinct_text", "unique_texts"),
    )):
        y = 164 + i * 144
        a, b = paper[key], revised[revised_key]
        fig.line(32, y - 37, 1068, y - 37)
        fig.text(32, y + 38, label, 22, bold=True)
        for offset, version, count, total in (
            (0, "论文发表", a["declarations"], a["total"]),
            (61, "归档更正", b["declaration"], b["total"]),
        ):
            if not 0 <= count <= total or total <= 0:
                raise ValueError("Invalid declaration counts")
            center = y + offset
            pct = 100 * count / total
            fig.text(242, center + 7, version)
            fig.text(572, center + 7, f"{count:,} / {total:,}", 19, mono=True, anchor="end")
            width = 452 * count / total
            fig.box(616, center - 21, width, 42, TEAL)
            fig.box(616 + width, center - 21, 452 - width, 42, "#dce6ed")
            # Leave narrow segments unlabelled to keep tiny test datasets legible.
            for start, span, value, color in ((616, width, pct, WHITE),
                                              (616 + width, 452 - width, 100 - pct, INK)):
                if span >= 86:
                    fig.text(start + span / 2, center + 7, f"{value:.1f}%", 20, color,
                             bold=True, anchor="middle")
    fig.line(32, 410, 1068, 410)
    fig.text(32, 441, "归档更正采用作者的声明筛选规则。按行文本去重时，相同文本即使位于不同文件也只计一次。", 18, MUTED)
    doi = archive["dataset"]["doi"]
    fig.text(32, 471, f"来源　Stiévenart 等，JSS 2023，§4.2 RQ1　·　数据归档 DOI {doi}", 17, MUTED)
    return fig.svg()


def _deletions(data):
    cfg = data["parameters"]
    order = " → ".join(cfg["order"])
    fig = _Svg(4, "贪心删除的顺序与受保护语句",
               f"初值 {cfg['initial']}，目标终值 {data['target']}。自由删除保留 {data['free']['kept']}，"
               f"启用保护后保留 {data['protected']['kept']}。", 516)
    fig.text(32, 107, f"初值 x = {cfg['initial']}　　目标终值 x = {data['target']}　　尝试顺序 {order}",
             20, MUTED)
    fig.box(32, 128, 1036, 57, PALE)
    for x, name in ((54, "A"), (330, "B"), (707, "C")):
        if name == "A":
            code = f"x = {cfg['assign']};"
        else:
            test, new = cfg[name.lower()]
            code = f"if (x == {test}) x = {new};"
        fig.text(x, 164, name, 22, TEAL, bold=True)
        fig.text(x + 38, 164, code, 20, mono=True)
    for i, row in enumerate((data["free"], data["protected"])):
        y = 256 + 133 * i
        kept = row["kept"]
        label = "保护 " + "、".join(row["locked"]) if row["locked"] else "均可删"
        color, fill = (TEAL, WASH) if len(kept) == row["minimum"] else (RUST, WARM)
        fig.text(32, y + 7, label, 22, bold=True)
        accepted = [step for step in row["steps"] if step["accepted"]]
        states = [row["steps"][0]["before"] if row["steps"] else kept]
        states.extend(s["candidate"] for s in accepted)
        gap = 570 / max(2, len(accepted))
        for j, state in enumerate(states):
            x = 230 + j * gap
            if j:
                fig.arrow(x - gap + 58, y, x - 58, y, color)
                fig.text(x - gap / 2, y - 13, f"删 {accepted[j-1]['delete']}",
                         18, color, anchor="middle")
            final = j == len(accepted)
            fig.node(x, y, state or "∅", color if final else MUTED, fill if final else WHITE)
        fig.text(1068, y + 8, f"保留 {len(kept)} 条", 23, color, bold=True, anchor="end")
        failed = {s["delete"]: s["value"] for s in row["steps"]
                  if not s["accepted"] and s["before"] == kept}
        reason = "，".join(f"再删 {k} 得 {v}" for k, v in failed.items()) or "已无可删除的语句"
        optimum = "、".join(s or "∅" for s in row["optima"])
        fig.text(175, y + 60, f"{reason}。穷举最少保留 {row['minimum']} 条（{optimum}）。", 19, MUTED)
    fig.line(32, 340, 1068, 340)
    fig.text(32, 493, "方框按原程序顺序列出保留语句。箭头只显示终值不变、被接受的删除。", 18, MUTED)
    return fig.svg()


def render(quote_result: dict, cases_result: dict, published_result: dict,
           archive_result: dict) -> dict[str, str]:
    """Render from quote.run, cases.run, evidence.run, and the archive summary."""
    return {"figure1": _quotation(quote_result), "figure2": _calls(cases_result["calls"]),
            "figure3": _classification(published_result, archive_result),
            "figure4": _deletions(cases_result["greedy"])}
