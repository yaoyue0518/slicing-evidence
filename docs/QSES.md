# 第 7.2、7.3 节的 QSES 数据复核

逐例表可以复现 2,741 对切片的大小关系。若改为对公开的 C 文件逐行计数，6 对的大小关系会改变。两个结果应分开引用。

数据来自 Quentin Stiévenart、Dave Binkley 和 Coen De Roover 的 [An Empirical Evaluation of Quasi-Static Executable Slices](https://qstievenart.gitlab.io/pdfs/jss2023.pdf#page=10)。作者稿第 10 页脚注 2 指向 [Zenodo 7702888](https://doi.org/10.5281/zenodo.7702888)，第 12、16、18 页给出 RQ1 和 RQ2 的统计。[归档元数据](https://zenodo.org/api/records/7702888)标注 MIT，包内 README 更具体地标明数据使用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，代码使用 MIT。此处按 README 区分。离线子集仅筛出 `d1.csv` 的窗口 4 行，保留 `do.csv` 和 `w4-added-lines`。复算程序独立实现，不运行包内的脚本和 C 文件。

## 运行

在仓库根目录使用 Python 3.10 或更高版本。以下命令使用 POSIX shell，路径均可另行指定，请选用未占用的输出目录。随仓库还附有按源文件测得的两份行数索引，可用主命令离线配对。若需重新从源文件提取索引，请用完整归档复核。

```sh
out=out/audit
download=out/download
python3 scripts/qses_archive.py --tables-dir data --output-dir "$out/tables"
```

完整复核还会读取归档中的两组切片。以下两个命令选其一。第二个命令可以把归档路径换成已有文件的路径。

```sh
python3 scripts/qses_archive.py --download-dir "$download" --output-dir "$out/full"
python3 scripts/qses_archive.py --archive "$download/jss-qses.tar.gz" --output-dir "$out/recheck"
```

脚本会在 Python 网络请求失败时尝试系统 curl 并校验文件。仍需手动下载时，可用系统的 `curl` 单独下载，再运行 `--archive`。此备选步骤需要安装 `curl`。保持证书检查开启。下列命令拒绝覆盖已有文件。

```sh
mkdir -p "$download"
( set -C
  curl -fsS --retry 2 'https://zenodo.org/api/records/7702888/files/jss-qses.tar.gz/content' > "$download/jss-qses.tar.gz"
)
```

官方文件大小为 18,379,953 字节，Zenodo 公布的 MD5 为 `bc5df88eff3f42971301da5491f24353`。本次核对 MD5 后计算了 SHA-256，脚本按文件长度和以下 SHA-256 校验完整包，再在内存中读取指定成员。

```text
8cce038616bfe7cba7c0991dd9dd4699b0d9309b2af433f34a8607be5390c91f
```

每个输出目录包含汇总 `qses_summary.json` 和逐例明细 `qses_pairs.csv`。若同名文件已存在，换用新的输出目录。调用 `scripts.qses_archive.analyze_tables(d1, do, additions)` 并传入三个文件路径，也可直接取得汇总字典和逐例字典列表。完整模式额外生成 JSON 的 `source_files` 区段和 CSV 的 `file_` 各列。

## 7.2　补全静态闭包需要多少行

以 `(program, slice)` 为键连接窗口大小 `delta=4` 的两表。程序检查重复、漏配、原始行数不一致和补行数不符。原包 README 警告 `do.csv` 的静态规模计算有误，故静态闭包和 QSES 都只读 `d1.csv`。ORBS 读 `do.csv`。下表的分子和分母都使用排除独立花括号行的 `_wo` 列。

| 计算口径 | 静态闭包 | QSES | ORBS |
|---|---:|---:|---:|
| 论文报告 | 48.2% | 49.9% | 12.4% |
| 逐例求比例，2,741 例等权 | 48.2674% | 49.8709% | 12.3752% |
| 先在各程序内求均值，62 个程序等权 | 41.0262% | 44.4103% | 27.3444% |
| 各列总行数之比 | 47.5102% | 48.8080% | 3.4752% |

逐例均值保留一位小数得到 48.3% 和 49.9%，相差约 1.6 个百分点。如果统一截断，则为 48.2% 和 49.8%。这两种处理都无法同时得到论文报告的两个数。汇总中的 `sensitivity_pct` 保留了各算法结果。

62 个程序的闭包合计 1,282,946 行。QSES 含花括号时为 1,900,340 行，扣去 582,347 个独立花括号行后为 1,317,993 行。按准则相减得到 35,047 个新增行，其中 1,479 例无需补行，1,262 例平均补 27.771 行，最多补 872 行。

| 新增行统计 | 总数 | 论文声明数 | 归档规则筛出的声明数 | 按归档规则算出的比例 |
|---|---:|---:|---:|---:|
| 按出现次数 | 35,047 | 24,220 | 23,142 | 66.0% |
| 按整行文本去重 | 977 | 484 | 465 | 47.6% |

`w4-added-lines` 只有新增行文本，没有文件名和行号。相同文本可能来自多个位置。程序对原始行内容去重，复现 README 的统计口径，不能由此推算每个源码位置的出现次数。声明分类使用作者公开的行首前缀和类型结束行规则，属于启发式筛选。作者在 README 中说明筛选表达式曾修正。程序复现了该版本 README 的两个数，原始人工标签和早期筛选过程无法从此文件恢复。未命中的行统一记作 `other`。

## 7.3　表格配对与源文件核查

下表的“较短、等长、较长”均指 ORBS 相对于同一准则的 QSES。文件核查按归档内的程序目录和准则文件名匹配，去掉空白行及单独的 `{`、`}` 行。该方法没有调用论文使用的 SLOC 工具。

| 数据与筛选 | 配对数 | 较短 | 等长 | 较长 | ORBS 总行数 | QSES 总行数 |
|---|---:|---:|---:|---:|---:|---:|
| 作者逐例表 | 2,741 | 2,437 | 296 | 8 | 93,842 | 1,317,993 |
| 逐例表去掉空 main | 2,028 | 1,724 | 296 | 8 | 93,129 | 743,174 |
| 归档切片文件 | 2,741 | 2,432 | 297 | 12 | 94,217 | 1,317,993 |
| 文件去掉空 main | 2,028 | 1,719 | 297 | 12 | 93,504 | 743,174 |

逐例表中 ORBS 含花括号为 3 行、去掉后为 1 行的 713 例，在归档文件中都只剩 `int main(...)` 及一对空花括号。其余 2,028 个 ORBS 文件中仍有 310 个没有 `ORBS:` 标记。其中 309 个属于多文件程序，另一个 `adpcm_ih_237_expr` 只留有结束标记。这个检查针对文件内容，没有运行原测试，不能据此验证每次运行的到达情况。

### 哪些文件有差异

QSES 的 2,741 个文件逐例吻合。ORBS 有 2,753 个文件，多出的 12 个键在 `source_files.orbs.unpaired` 中列出，不参加配对。已匹配文件有 284 个的去括号行数与表中不同，均来自论文第 11 页列举的多文件系统。

| 程序与目标文件 | 有差异的例数 |
|---|---:|
| bc__bc | 17 |
| bc__execute | 22 |
| ed__main_loop | 21 |
| indent__indent | 221 |
| indent__parse | 3 |

`indent__indent` 有 220 例多一行，另 1 例多 161 行。其他组还出现少至 77 行的负偏差。计入独立花括号时仍有 285 例不一致。文件键没有重复，且 `execute_ch_1855_expr`、`indent_c_3178_expr` 两对文件连空白占位行在内的物理行数分别相差 2 和 1。现有记录无法确定各个差异是由切片版本、计行工具还是其他因素造成。下列 6 例改变了配对关系，均来自 indent。

| 准则 | QSES | ORBS 表格 | ORBS 文件 |
|---|---:|---:|---:|
| indent_current_input_3526_expr | 905 | 905 | 1,066 |
| indent_input_files_3362_expr | 40 | 39 | 40 |
| indent_output_3361_expr | 41 | 40 | 41 |
| parse_l_code_546_expr | 376 | 375 | 387 |
| parse_l_com_544_expr | 376 | 375 | 387 |
| parse_l_lab_545_expr | 376 | 375 | 387 |

如需定位论文讨论的反例，可在 CSV 按 `orbs_vs_qses=longer` 筛选。原表的 8 例都保留了这个方向，其中 `fasta7_cur_tid_168_expr` 的 QSES 为 16 行，ORBS 为 35 行。仅凭这些行数无法重建当时的栈布局。
