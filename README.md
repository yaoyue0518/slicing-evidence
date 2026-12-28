# 程序切片究竟保留什么？

《程序切片究竟保留什么？——从依赖追踪到诊断复现的比较综述》的可执行材料。本项目比较程序切片对输出值、执行轨迹和类型诊断的保留能力。示例采用可穷举的输入域，实证部分复查 62 个 C 程序的 2,741 对切片，并单独标明从已发表汇总数换算的结果。

## 快速复现

在 GitHub 页面选择 **Code → Download ZIP**，解压后进入包含 `reproduce.py` 的目录。也可以在终端执行以下命令获取代码。

```sh
git clone https://github.com/yaoyue0518/slicing-evidence.git
cd slicing-evidence
```

课程提交包中的 `slicing-evidence.zip` 也包含同一套文件。任选一种方式取得项目后，执行以下命令。

```sh
python3 reproduce.py --verify
```

在 Windows 上可用 `py -3 reproduce.py --verify`。需要 Python 3.10 或更高版本，建议 3.12。主流程只用标准库，`requirements.txt` 记录了这一点。程序启动时自动进入隔离解释器，关闭用户包、site 包和字节码缓存。无需安装依赖、配置网络、下载模型或设置 API Key。流程完全确定，不使用随机抽样或随机种子。运行一次通常只需几秒。失败时以非零状态退出。

**阅读结果**　在解压后的本地目录双击 [参考报告](reference/report.html) 可先浏览示例。运行后打开 `out/report.html` 查看本次生成的离线报告。每张表有独立 CSV，每幅图有独立 SVG。用 [原稿与复算对照](reference/comparison.csv) 查看各项指标，用 [配对差异](reference/differences.csv) 逐例检查公开表格与文件计数的不同。重复运行默认刷新 `out/` 中同名报告。要保留不同批次，请加 `--out 新目录`。

## 可以验证的结论

1. **RQ 1**　对两种会员状态和 1 至 100 件商品穷举。保持所有输入的首项和保持某次运行的完整序列互不蕴含。删除注解会改变示例检查器的判断，报价保持不变。
2. **RQ 2**　对齐定义、使用和执行实例，区分节点集与可执行程序。两次调用共享的图会引入跨调用路径。两个可执行候选的并集也可能破坏两边的观测。
3. **RQ 3**　删除尝试的顺序会改变贪心结果。作者逐例表与归档文件重计都出现放宽约束反而返回较长切片的情况，但例数不同。另比较指标是否反映代码规模、阅读工作量或定位代价。

本文为叙述性综述。仓库执行自拟示例，重新分析作者公开的逐例数据及源文件，并用原论文统计复核其余换算。未声称重新编译 Bash、部署 CodeSurfer、运行 Specimin 和 Perses 的历史诊断、训练 ND-Slicer 或重做开发者调查。原论文数字只作输入和比较基准。模拟单元测试中的小型输入不进入报告。

## 怎样运行

| 用途 | 命令 |
|---|---|
| 离线运行完整核心流程，包含测试与参考结果核对 | `python3 reproduce.py --verify` |
| 只运行单元测试 | `python3 -B -m unittest discover -s tests -v` |
| 加做真实 Java 验证 | `python3 reproduce.py --verify --java java` |
| 使用已有 JDK 的独立验证 | `python3 -B scripts/check_java.py --java java --work-dir out/java` |
| 从 Zenodo 原始归档核验 C 文件 | `python3 -B scripts/qses_archive.py --download-dir out/download --output-dir out/full` |
| 从下载过的归档重新提取离线输入 | `python3 -B scripts/prepare_data.py --archive out/download/jss-qses.tar.gz --dest out/rebuilt` |
| 从已有归档直接重新计行 | `python3 -B scripts/qses_archive.py --archive out/download/jss-qses.tar.gz --output-dir out/from-archive` |

可选 Java 校验要求 JDK 11+，需含 `jdk.compiler`。下载 [OpenJDK](https://adoptium.net/temurin/releases/) 或使用本机已有 JDK，将命令最后的 java 换成可执行文件路径也可。脚本在新目录保存每个候选的 Java 源码和完整 stdout、stderr。Java 检验的是编译和报价，拆箱告警由论文定义的简化规则 T 给出。该规则不会把“诊断位置不存在”误记为“消息消失”。

原始归档下载约 18.4 MB。脚本校验 SHA-256 后仅在内存读取，既不在本地安装作者工具，也不运行归档内的脚本与 C 文件。手工下载及复核步骤见 [QSES 数据说明](docs/QSES.md)。独立检查脚本使用新目录，避免改写旧记录。主命令依靠五个随附输入离线复算，不需要联网。以本地完整归档重提的五份输入与发布版逐字节一致。

## 论文与代码

| 节次及图表 | 实现、配置和复核方法 | 主要输出（位于 out） |
|---|---|---|
| §1–2 表 1、§9 表 6 | `config/literature.json` 人工编码 25 篇文献及 8 个方法，`report.literature_tables` 分组计数 | table1.csv、table6.csv |
| §2.2、§3 图 1、表 2、式 (1)–(3) | `slicelab/quote.py`、`config/quote.json`、`examples/Quote.java`。先检查有效性，再比对首项、完整序列和诊断 | variants.csv、table2.csv、figure1.svg |
| §4 图 2 | `cases.calls` 在共享图与摘要图上执行反向可达性查询。示例只建模纯函数 id | figure2.svg、results.json → cases.calls |
| §5.1、§6.1–6.3 | `quote.slicing` 记录循环中每次实际读写。比较静态节点、已覆盖节点和动态依赖。可用上面的 Java 命令验证缺声明反例 | results.json → quote.slicing、jdk-*/summary.json |
| §5.2 表 3 | `cases.union` 枚举三个可删语句的所有子集，搜索并集失败的见证 | table3.csv |
| §6.3、§8.1 | `evidence._specimin` 按症状签名分组，另算 49,577 个方法中的可编译比例 | specimin.csv、results.json → literature.derived |
| §7.1 表 4 | `evidence._orbs` 分开计算物理行比例和 SLOC 比例，编译、执行次数直接取自原表 | table4.csv |
| §7.2 图 3 | `scripts/qses_archive.py` 对齐 CSV，应用归档声明识别规则，比较逐次统计与按全文本去重 | figure3.csv、figure3.svg、pairs.csv |
| §7.3 图 4、式 (4) | `cases.greedy` 遍历 8 个子集及 6 种试删顺序。保护与不保护 A 的运行次序都保持 ABC | orders.csv、figure4.svg |
| §7.3 逐例核查 | `slicelab/audit.py` 连接归档表格与文件计数，排除非配对文件并识别空 main | distribution.csv、differences.csv、results.json → archive |
| §8.2 | `cases.similarity` 计算精确匹配和 LCS F1。10 项漏 1 项是论文示例，原模型的 81.3% 和 95.4% 仅作引用 | results.json → cases.prediction |
| §8.3、§8.4 表 5 | `evidence._thin` 累加检查语句，`_corex` 计算样例平均召回，`_fault` 对已刊定位分数换算 | corex_recall.csv、table5.csv |

图表用主命令一次生成。`slicelab/figures.py` 读取运算结果绘制 SVG，布局与论文 TikZ 有所不同。对照表的第二列来自 `config/baseline.json` 记录的原稿，第三列来自当前运算。测试的期望值、参考文件和原稿基准都不作为算法返回值。生成后执行 `--verify` 会检查所有参考输出，包括图、表和逐例记录。非默认配置可直接导入各模块进行探索，论文基准测试针对随附的原始配置。

## 数据与条件

| 比较项 | 论文原稿 | 复核 |
|---|---:|---:|
| 闭包逐例平均占比 | 48.2% | 48.2674%，一位小数为 48.3% |
| 声明按出现次数 / 行文本去重 | 69.1% / 49.5% | 66.0% / 47.6% |
| 去掉空 main 后 ORBS 较短 / 等长 / 较长 | 1,724 / 296 / 8 | CSV 一致，文件计数为 1,719 / 297 / 12 |
| 保护前 / 后贪心结果的语句数 | 2 / 1 | 2 / 1，全局最少均为 1 |
| 定位得分差，程序 / 版本等权 | 13.47 / 0.38 个百分点 | 复核已刊均值的相减结果一致 |

以语句所在位置作为去重键需要额外的位置标识，归档只提供行文本。声明分类采用归档修订的前缀规则。ORBS 的 284 个文件计数差异中只有 6 个改变了大小关系，均来自 indent。没有足够证据判断计行工具或文件版本哪一项导致了差异。空 main 在文件中可直接核对，不能由此断言其余准则在原测试中全部可达。详见[逐例核验](docs/QSES.md)和[各研究的计数出处](docs/SOURCES.md)。

### 文件一览

```text
slicing-evidence/
├── README.md · DATA.md · requirements.txt · .gitattributes · .gitignore
├── reproduce.py
├── config/       baseline.json · cases.json · literature.json · published.json · quote.json
├── data/         d1.csv · do.csv · w4-added-lines · orbs_sizes.csv · qses_sizes.csv
├── docs/         SOURCES.md · QSES.md · VALIDATION.md
├── examples/     Quote.java
├── scripts/      __init__.py · check_java.py · prepare_data.py · qses_archive.py
├── slicelab/     __init__.py · audit.py · cases.py · evidence.py · figures.py · quote.py · report.py
├── tests/        test_archive.py · test_cases.py · test_companion.py · test_evidence.py
│                 test_figures.py · test_quote.py
└── reference/    report.html · results.json · table1.csv … table6.csv · figure1.svg … figure4.svg
                  comparison.csv · corex_recall.csv · differences.csv · distribution.csv · figure3.csv
                  orders.csv · pairs.csv · qses_pairs.csv · specimin.csv · variants.csv
```

其中 `reference/qses_pairs.csv` 由文献汇总数换算，`reference/pairs.csv` 由 2,741 对归档记录逐一配对。

详见[环境及验证记录](docs/VALIDATION.md)和[数据来源与许可](DATA.md)。论文单独提交，仓库按章节和文献编号对应。
