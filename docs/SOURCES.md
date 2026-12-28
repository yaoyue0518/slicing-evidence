# 综述中统计数字的出处与复核

[参数索引](../config/published.json)按研究分组，`url` 和 `location` 标出来源及页码。下文页码均从所链接 PDF 的首页起算。原研究的实验单位有源码行、切片、诊断、故障版本和执行步数，跨研究不能直接汇总。

[计算模块](../slicelab/evidence.py)在本地对这些公开数字做算术复核，不运行原研究系统。`run(cfg)` 将原始输入保留在 `reported`，把可由输入推得的量放在 `derived`。索引中的 `reference` 仅供[单元测试](../tests/test_evidence.py)核对。删除所有 `reference` 字段也不改变复算结果。`tables(result)` 按综述的显示精度舍入。后缀 `_pct` 表示百分数，`_pp` 表示百分点。

## 表 4　Bash 上的 ORBS

[Binkley 等，FSE 2014，第 7 页表 2、表 3 和第 6.2 节](https://www.cs.loyola.edu/~binkley/papers/fse14.pdf#page=7)给出文件规模、观测和开销。[第 8 页第 6.3 节](https://www.cs.loyola.edu/~binkley/papers/fse14.pdf#page=8)说明表 3 逐文件给出的保留量采用 SLOC。取前两组，固定 Bash 4.2、`arith.tests` 和 `expr.c` 第 1393 行的 `val`，可编辑文件只有 `variables.c` 和 `parse.y`。

| 口径 | 原始分母 | 完整序列，80,425 次 | 前缀，100 次 |
| --- | ---: | ---: | ---: |
| 物理行 | 4,793 + 6,011 = 10,804 | 10,804 − 9,417 = 1,387，约 13% | 10,804 − 9,927 = 877，约 8% |
| SLOC | 3,509 + 4,531 = 8,040 | 578 + 795 = 1,373，约 17% | 449 + 422 = 871，约 11% |

前缀组多删 510 个物理行。编译次数和执行次数直接取表 3 的 Compilations 和 Executions，不累加缓存命中行。两文件合计执行覆盖率为 (607 + 753) / (1,590 + 2,393) ≈ 34.15%，分母是可执行行。以上比例均不能外推到整个 Bash。

## 图 3 与第 7 节　QSES

[Stiévenart 等，JSS 2023，第 10–12 页第 4.1、4.2 节](https://qstievenart.gitlab.io/pdfs/jss2023.pdf#page=10)给出 62 个 C 程序的样本范围。[第 12 页 RQ1](https://qstievenart.gitlab.io/pdfs/jss2023.pdf#page=12)给出总行数与分类。去掉新增的单花括号行后，补行次数为 1,900,340 − 582,347 − 1,282,946 = 35,047。需要补行的切片有 2,741 − 1,479 = 1,262 份，平均每份补 35,047 / 1,262 ≈ 27.77 行。最大补行数 872、逐切片平均占比 48.2% 和 49.9% 均取自原文，后两者相差 1.7 个百分点。总行数不足以重建逐切片均值。

**原文分类。** `tables(result)["figure3"]` 保留论文发表时的计数，供与归档复核结果对照。

| 统计口径 | 声明 | 执行语句 | 声明占比 |
| --- | ---: | ---: | ---: |
| 按出现次数 | 24,220 | 35,047 − 24,220 = 10,827 | 69.1% |
| 按行文本去重 | 484 | 977 − 484 = 493 | 49.5% |

原文给第二个比例标了 49%，由 484 / 977 得 49.5394…%。两种占比相差约 19.6 个百分点。每种声明文本平均出现 24,220 / 484 ≈ 50.04 次，执行语句则为 10,827 / 493 ≈ 21.96 次。不同文件或行号可以出现同样的文本，不能将 977 解释为独立源码位置数。

**归档更正。** [作者归档，Zenodo 7702888](https://doi.org/10.5281/zenodo.7702888)的 README 说明了 `bin/filter` 中字符范围 `A-z` 与 `A-Z` 的差别。按更正后的分类，声明占比为 23,142 / 35,047 ≈ 66.0% 和 465 / 977 ≈ 47.6%。分母保持不变。这组分子与上述发表值分开处理，`published.json` 不用归档更正值覆盖已发表计数。

**测试到达准则的比例。** [第 16 页 RQ2](https://qstievenart.gitlab.io/pdfs/jss2023.pdf#page=16)按 ORBS 相对 QSES 的长度给出较短、等长、较长三组，分别有 2,437、296、8 对。[第 18 页](https://qstievenart.gitlab.io/pdfs/jss2023.pdf#page=18)同时报告未到达准则的 713 对及剔除后的分组。前后两组计数表明这 713 对均属于较短组。减去后得到 1,724、296、8 对，合计 2,028 对。到达率为 2,028 / 2,741 ≈ 74.0%，其中较短组占 1,724 / 2,028 ≈ 85.0%。这里按准则计数，与前述 Bash 的行覆盖率口径不同。

## 表 5　定位第一个故障

Soremekun 等，EMSE 2021 的[第 17 页表 2](https://mpi-softsec.github.io/papers/EMSE21-slicing.pdf#page=17)列出每个程序的多故障版本数。取 # Buggy Programs 列。SIR 和 IntroClass 各有 6 个程序，分别贡献 74 和 14 个版本，合计 88 个，含 37 个 tcas 版本。版本数与注入的故障总数是不同的统计量。

[第 18–20 页第 4.4 节](https://mpi-softsec.github.io/papers/EMSE21-slicing.pdf#page=18)定义得分与检查量。[第 35 页表 10](https://mpi-softsec.github.io/papers/EMSE21-slicing.pdf#page=35)只取 MULT 列括号外的得分。按十进制保留原表四位小数，计算 (Tarantula − 切片) × 100 及 (1 − 得分) × 100。

| 原表汇总单位 | 差值（百分点） | 切片检查量 | Tarantula 检查量 |
| --- | ---: | ---: | ---: |
| Programs | 13.47 | 30.78% | 17.31% |
| Bugs | 0.38 | 21.60% | 21.22% |

两列均值均为原文报告值。按两个基准的程序数加权可核对 Programs 列。各程序贡献的版本数不同，两个基准的程序均值即使按 74 比 14 再加权，也无法还原 Bugs 列。重新计算该列需要逐版本得分或等价的分组总量。

## 第 6.3、8.1 节　Specimin

- [Nguyen 等，ISSTA 2025，第 12–13 页表 1](https://kelloggm.github.io/martinjkellogg.com/papers/issta25-camera-ready.pdf#page=13)按问题 ID、Kind 和 Pr.? 整理历史问题。FP 和 Cr 各 14 例。两种模式都成功的有 25 例，另有 NA-705 仅在精确模式下成功，合计 26 例。
- [第 15 页表 2](https://kelloggm.github.io/martinjkellogg.com/papers/issta25-camera-ready.pdf#page=15)只取 S 与 P 的 Output LoC 及 Preserved?。五例均保留，CF-577 的 Specimin 结果用 `null` 表示未复现，不能当作零行。另四例中，Specimin 较长 2 例，等长、较短各 1 例。[第 16 页第 6.5.1 节](https://kelloggm.github.io/martinjkellogg.com/papers/issta25-camera-ready.pdf#page=16)说明 CF-691 的可约简范围发生了变化，单文件比较应取表 2 的 151 与 167 行。
- [第 17 页第 6.6 节](https://kelloggm.github.io/martinjkellogg.com/papers/issta25-camera-ready.pdf#page=17)以 32 个项目的 49,577 个方法签名为分母。36,175 份结果可编译，约占 73.0%。7,214 次工具崩溃与 6,188 份不可编译输出合计 13,402 次失败。这项实验没有要求复现诊断。

## 第 8.2、8.3 节　预测、阅读量和召回率

**ND-Slicer。** [Yadavally 等，FSE 2024，第 8 页第 5.1.3 节](https://aashishyadavally.github.io/assets/pdf/pub-fse2024.pdf#page=8)说明参考切片的构造方法。[第 9 页第 5.2.2、5.3 节和表 1](https://aashishyadavally.github.io/assets/pdf/pub-fse2024.pdf#page=9)定义指标并报告结果。可执行 Python 程序 B6 行的 EM 为 81.3%，R-LF 为 95.4%。索引只转录两项报告值。没有逐条预测与参考序列就不能恢复原评测，综述的漏项演示只说明指标的含义。

**Thin Slicing。** [Sridharan 等，PLDI 2007，第 8 页](https://manu.sridharan.net/files/pldi07.pdf#page=8)说明比较累计检查量。[第 9 页表 2](https://manu.sridharan.net/files/pldi07.pdf#page=9)的 13 行分别累加 Thin 与 Trad.，得到 173 和 579 条语句。579 / 173 ≈ 3.35，直接将未经舍入的商保留一位小数得 3.3 倍。逐例倍数的平均值回答另一个问题。

**CoReX。** Badihi 与 Rubin，ICSE 2026 的[第 8 页表 2](https://people.ece.ubc.ca/~mjulia/publications/2026_CoReX_ICSE.pdf#page=8)给出 278 个 Defects4J 案例和 8 个 LibRench 案例。[第 9 页表 3](https://people.ece.ubc.ca/~mjulia/publications/2026_CoReX_ICSE.pdf#page=9)合并新旧两版的执行步数。All 的 Avg. 行给出轨迹 33,884、同步切片 15,469、CoReX 首层 665、InPreSS 首层 207。这四个数分别与两个基准 Avg. 行的算术平均吻合，不能解读成所有 286 个案例等权的平均值。

[第 5 页表 1](https://people.ece.ubc.ca/~mjulia/publications/2026_CoReX_ICSE.pdf#page=5)的六个调研样例共 55 名评阅者。按第 8 页定义，至少半数评阅该例的人选中的语句视为相关。[第 10 页表 5](https://people.ece.ubc.ca/~mjulia/publications/2026_CoReX_ICSE.pdf#page=10)取 CoReX 和 InPreSS 的 R (%) 列，六个样例等权。由表内已取整的百分数分别得到 586 / 6 ≈ 97.67% 和 389 / 6 ≈ 64.83%，按原表精度为 98% 与 65%。不能据此还原每名开发者的选择，也不能将六例召回率推广到全部失败案例。
