"""Generate CSV tables and a navigable offline companion to the paper."""
from html import escape
import csv
import json
from . import quote, cases, evidence, audit, figures


def literature_tables(cfg):
    papers = cfg["papers"]
    keys = [k for _, _, ks in cfg["groups"] for k in ks]
    if set(keys) != set(papers) or len(set(keys)) != len(keys):
        raise ValueError("Each source must belong to exactly one group")
    def cite(keys):
        return "[" + ", ".join(map(str, sorted(papers[k]["number"] for k in keys))) + "]"
    return {
        "table1": [["研究主题", "篇数", "比较依据", "文献"]] +
                  [[name, str(len(ks)), reason, cite(ks)] for name, reason, ks in cfg["groups"]],
        "table6": [["方法", "给定的信息", "返回结果与依据", "仍需另行验证"]] +
                  [[name+" "+cite([key]), *cells] for name, key, *cells in cfg["methods"]],
    }


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)


def comparison(q, c, published, archive, baseline):
    d = published["derived"]
    a = archive["declarations"]
    v = q["variants"]
    g = c["greedy"]
    def split(k):
        return "/".join(str(k[t]) for t in ("shorter", "equal", "longer"))
    def ab(name):
        return "/".join("通过" if v[name][k] else "失败" for k in ("A","B"))
    # Column 2 is a transcription of the pre-audit manuscript. It never enters the computations.
    return [
        ["项目", "原稿或文献基准", "当前计算", "证据与限制"],
        ["表 2 固定增量 A/B", baseline["表 2 固定增量 A/B"], ab("plus_one"), "候选逐输入执行"],
        ["表 2 初值 12 A/B", baseline["表 2 初值 12 A/B"], ab("rate_12"), "候选逐输入执行"],
        ["表 3 两份候选的并集", baseline["表 3 两份候选的并集"], "/".join(map(str, c["union"]["rows"][-1]["values"])), "穷举删除子集，真/假"],
        ["图 4 贪心保留数", baseline["图 4 贪心保留数"], "/".join(str(len(g[k]["kept"])) for k in ("free","protected")), "均可删/保护 A"],
        ["图 4 全局最小", baseline["图 4 全局最小"], "/".join(str(g[k]["minimum"]) for k in ("free","protected")), "穷举所有子集"],
        ["表 4 额外删除的行数", baseline["表 4 额外删除的行数"], d["orbs"]["extra_deleted"], "两项已发表计数相减"],
        ["§7.2 平均闭包占比", baseline["§7.2 平均闭包占比"], f"{archive['mean_pct']['static']:.4f}%", "逐例等权，四舍五入为 48.3%"],
        ["§7.2 平均 QSES 占比", baseline["§7.2 平均 QSES 占比"], f"{archive['mean_pct']['qses']:.4f}%", "逐例等权"],
        ["图 3 声明占比，按出现次数", baseline["图 3 声明占比，按出现次数"], f"{a['occurrences']['declaration_pct']:.1f}%", "归档修正后的过滤规则"],
        ["图 3 声明占比，按文本去重", baseline["图 3 声明占比，按文本去重"], f"{a['unique_texts']['declaration_pct']:.1f}%", "去重单位是行文本"],
        ["§7.3 去空 main，CSV", baseline["§7.3 去空 main，CSV"], split(archive["orbs_vs_qses"]["nonempty_main"]), "较短/等长/较长"],
        ["§7.3 去空 main，文件", baseline["§7.3 去空 main，文件"], split(archive["source_files"]["orbs_vs_qses"]["nonempty_main"]), "同一准则按文件行数重计"],
        ["§8.1 方法可编译率", baseline["§8.1 方法可编译率"], f"{d['specimin']['compile_pct']:.1f}%", "文献计数换算"],
        ["§8.2 漏一项的 F1", baseline["§8.2 漏一项的 F1"], f"{c['prediction']['f1']:.1%}", "LCS 示例，非模型评测"],
        ["§8.3 薄切片阅读量比", baseline["§8.3 薄切片阅读量比"], f"{d['thin']['ratio']:.1f}", "13 例总数之比"],
        ["§8.3 两工具平均召回率", baseline["§8.3 两工具平均召回率"], "/".join(f"{d['corex']['recall_pct'][k]:.0f}%" for k in ("corex","inpress")), "按 6 个评阅样例平均"],
        ["表 5 程序/版本差值", baseline["表 5 程序/版本差值"], "/".join(f"{d['fault'][u]['delta_pp']:.2f}" for u in ("Programs","Bugs")), "由已刊得分换算，单位为百分点"],
    ]


def tab(rows):
    def tr(row, tag):
        return "<tr>" + "".join(f"<{tag}>{escape(str(x))}</{tag}>" for x in row) + "</tr>"
    return ("<div class='scroll'><table><thead>" + tr(rows[0], "th") + "</thead><tbody>" +
            "".join(tr(r, "td") for r in rows[1:]) + "</tbody></table></div>")


def document(tables, images, counts):
    parts = ["""<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>程序切片究竟保留什么？ · 复核记录</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#183046;background:#f3f6f7;font:16px/1.65 system-ui,sans-serif}
main{max-width:1080px;margin:auto;padding:36px;background:white}header{border-top:6px solid #00666b}
h1{font:700 clamp(26px,4.6vw,44px) serif;margin:18px 0 8px}h2{border-top:1px solid #b5c7cc;padding-top:20px;margin:36px 0 10px}
p,nav{max-width:56em}a{color:#00666b}nav a{margin-right:1.2em;display:inline-block}
small{color:#00666b;font-weight:700}table{border-collapse:collapse;width:100%;margin:.5em 0 1em;font-size:14px}
th,td{text-align:left;padding:9px 12px;border-bottom:1px solid #d0dee0}th{background:#17344b;color:white}
tbody tr:nth-child(even){background:#edf6f5}.scroll{overflow:auto}svg{width:100%;height:auto}figure{margin:22px 0}
@media(max-width:600px){main{padding:14px}td,th{min-width:7em}}@media print{main{padding:0}tr,figure{break-inside:avoid}nav{display:none}}
</style><main><header><p><small>PROGRAM SLICING　/　计算记录</small></p><h1>程序切片究竟保留什么？</h1>""",
        f"<p>用 {counts[0]} 个输入检查报价程序，按程序和准则配对 {counts[1]:,} 个切片。原论文工具的训练和执行不计入本次运行。</p>",
        """<nav><a href="#checks">数值对照</a><a href="#rq1">输入与观测</a>
<a href="#rq2">依赖与可执行性</a><a href="#rq3">规模与指标</a><a href="#sources">文献与方法</a></nav></header>
<h2 id="checks">原稿与本次结果</h2>""", tab(tables["comparison"])]
    def section(anchor, title, body, keys):
        parts.append(f"<h2 id='{anchor}'>{title}</h2><p>{body}</p>")
        for key in keys:
            if key in images:
                parts.append("<figure>" + images[key] + "</figure>")
            else:
                parts.append("<h3>"+escape(TITLES[key])+"</h3>"+tab(tables[key]))
    section("rq1","RQ 1　输入范围与观测次数","A 检查所有合法输入的首项。B 检查会员购买三件时的全部输出。",
            ["figure1","table2","variants"])
    section("rq2","RQ 2　从依赖追踪到可执行程序","语句覆盖与具体执行中的值来源不同。观察语句并集时，重新执行保留的代码。",
            ["figure2","table3","specimin"])
    section("rq3","RQ 3　结果规模与评价指标","归档统计按整行文本去重。空 main 根据文件内容核实，不代表已执行原测试。删除顺序只改变尝试的次序，求值仍遵循源码顺序。",
            ["table4","figure3","distribution","figure4","orders","corex_recall","table5"])
    section("sources","选文与方法","这两张表由人工提取的文献索引生成。编号沿用课程论文。",["table1","table6"])
    return "".join(parts) + "</main></html>\n"


TITLES = {"table1":"表 1　文献分类", "table2":"表 2　报价程序", "table3":"表 3　并集反例",
          "table4":"表 4　Bash 观测前缀", "table5":"表 5　多故障定位", "table6":"表 6　方法对照",
          "variants":"变体与观测条件", "specimin":"Specimin 和 Perses 的单文件比较",
          "distribution":"文件与逐例表的两种计数", "orders":"六种尝试顺序", "corex_recall":"开发者评阅样例"}


def generate(root, out):
    def cfg(name):
        return json.loads((root / "config" / (name + ".json")).read_text(encoding="utf-8"))
    q, c = quote.run(cfg("quote")), cases.run(cfg("cases"))
    pub = evidence.run(cfg("published"))
    archive, rows = audit.run(root / "data")
    t = {**literature_tables(cfg("literature")), **evidence.tables(pub)}
    t["table2"] = quote.table(q)
    t["table3"] = cases.union_table(cfg("cases")["union"], c["union"])
    t["variants"] = [["变体", "可执行", "A", "B", "完整序列相同的输入数", "拆箱警告"]] + [
        [v["label"], v["valid"], v["A"], v["B"], v.get("full_matches","—"),
         "目标已删除" if v["warning"] is None else v["warning"]] for v in q["variants"].values()]
    t["orders"] = [["尝试顺序","均可删","保护 A"], *c["greedy"]["orders"]]
    t["distribution"] = audit.distributions(archive)
    t["figure3"][0].insert(0, "来源")
    for row, record in zip(t["figure3"][1:], ("occurrences","unique_texts")):
        row.insert(0,"论文")
        r = archive["declarations"][record]
        t["figure3"].append(["归档",row[1],r["total"],r["declaration"],r["other"],
                             f"{r['declaration_pct']:.1f}%", f"{100-r['declaration_pct']:.1f}%"])
    t["comparison"] = comparison(q, c, pub, archive, cfg("baseline"))
    images = figures.render(q, c, pub, archive)
    out.mkdir(exist_ok=True, parents=True)
    for key, data in t.items():
        write_csv(out / (key+".csv"), data)
    for key, svg in images.items():
        (out / (key+".svg")).write_text(svg, encoding="utf8", newline="\n")
    for name, subset in [("pairs", rows), ("differences", [r for r in rows
                           if r["qses"] != r["file_qses"] or r["orbs"] != r["file_orbs"]])]:
        write_csv(out / (name+".csv"), [list(rows[0]), *(list(r.values()) for r in subset)])
    results = {"quote":q, "cases":c, "literature":pub, "archive":archive}
    (out/"results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False)+"\n",
                                     encoding="utf8", newline="\n")
    (out/"report.html").write_text(document(t, images, (q["input_count"], archive["pairs"])),
                                    encoding="utf8", newline="\n")
    print("Quote:", q["input_count"], "inputs. QSES:", archive["pairs"], "paired criteria.")
    print("ORBS longer (CSV / file recount):", archive["orbs_vs_qses"]["all"]["longer"],
          "/", archive["source_files"]["orbs_vs_qses"]["all"]["longer"])
    print("Report:", out / "report.html")
