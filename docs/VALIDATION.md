# 本地验证记录

## 测试条件

2026 年 12 月 28 日在 Apple M2（arm64）、macOS 27.0.1 上测试。核心程序使用 CPython 3.12.10 标准库。可选的独立编译检查使用 Amazon Corretto JDK 17.0.21.1。没有模型、GPU 依赖或随机过程。参数固定于 `config/`，同一输入不需要指定种子。主流程没有网络请求。

在仓库之外新建不安装 pip 的虚拟环境，设置空的主目录、临时目录和缓存目录，移除用户环境变量。用 `importlib.metadata.distributions()` 确认第三方包列表为空。以其他目录为工作目录，传入脚本路径和新的输出路径，运行核心流程及 JDK 检查。程序以 `-I -S -B` 重启，禁用用户环境、site 初始化和字节码缓存。

## 结果

| 检查 | 实测结果 | 如何查看 |
|---|---|---|
| 单元及集成测试 | 36 项通过 | 主命令的终端输出及 `tests/` |
| 离线生成和核对 | 22 个结果文件符合参考输出，含 6 张表和 4 幅图 | [离线报告](../reference/report.html) |
| 报价程序 | 7 个有效版本各 200 个输入，1,400 条完整轨迹与 Java 全部一致 | [逐变体统计](../reference/variants.csv) |
| 缺少声明的负例 | Java 报错找不到变量 p，模型也将其排除 | 加入 `--java java` 后生成的 `out/jdk-*/summary.json` |
| 静态闭包与 QSES | 窗口 4 下，62 个程序、2,741 个配对，归档路径和离线路径的逐行记录及共同统计量一致 | [逐例表](../reference/pairs.csv) |
| 从归档重提数据 | 5 个输入与随附文件的字节内容一致 | [输入及校验方法](../DATA.md) |
| 文献及原稿比对 | 共 17 项，分别说明输入来自刊载统计、逐例实算或自拟示例 | [对照表](../reference/comparison.csv) |

这里的“符合参考输出”指本仓库对相同输入的计算可重复。对原稿的更正仍保留在对照表中。按作者 CSV 和归档文件分别计算，排除空 main 后，ORBS 较长的配对分别为 8 和 12。两个口径都没有得到“放宽约束一定缩短结果”的保证。详见[差异解释](QSES.md)。

## 独立复核

在新解压的仓库根目录执行以下命令。以下是 macOS 或 Linux 上的示例。只核验核心流程时，执行第一组即可。

```sh
python3 -m venv --without-pip .venv
.venv/bin/python3 reproduce.py --verify
```

安装 JDK 11 或更高版本后，可进一步核对 Java。最后两行需把归档路径换为本地实际路径，或者依照 [QSES 说明](QSES.md) 获取原始文件。请为完整归档审计和输入重建选用未占用的输出目录。

```sh
.venv/bin/python3 reproduce.py --verify --java java
.venv/bin/python3 -B scripts/qses_archive.py --archive out/download/jss-qses.tar.gz --output-dir out/full
.venv/bin/python3 -B scripts/prepare_data.py --archive out/download/jss-qses.tar.gz --dest out/rebuilt
```

若测试失败或任一结果与参考值不同，主命令会以非零状态退出。保留当次输出，用 `comparison.csv` 定位统计口径，再从 `differences.csv` 和 `pairs.csv` 查具体配对。原作者工具的历史环境与开发者实验没有在本机重新运行。
