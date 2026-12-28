# 输入索引与归属

**QSES**　Quentin Stiévenart、David Binkley、Coen De Roover，2023，[An Empirical Evaluation of Quasi-Static Executable Slices](https://doi.org/10.1016/j.jss.2023.111666)。[Zenodo 原始归档](https://doi.org/10.5281/zenodo.7702888)内部 README 指定数据按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 许可提供。随附原始数据、筛选子集和基于该数据的计量结果依相同条件标明归属。作者不为本文的解读背书。没有包含作者系统、第三方编译器或模型权重。

- `d1.csv` 仅保留窗口 delta 为 4 的行和表头。静态闭包列仅从该表读取。
- `do.csv` 与 `w4-added-lines` 保持归档字节不变。后者是逐行文本，空格不归一化。它只作为数据读取。
- `qses_sizes.csv` 与 `orbs_sizes.csv` 为本文从 w4 源文件测得的索引。每条记录包括程序、切片、非空非独立花括号行数、非空行数、物理行数、空 main 标记和插桩标记。缺失和重复键均检查。未配对的额外文件保留在索引中，不参与比较。
- `scripts/prepare_data.py` 可从校验后的原始归档重建上述五项。归档 SHA-256 为 `8cce038616bfe7cba7c0991dd9dd4699b0d9309b2af433f34a8607be5390c91f`，各输入的 SHA-256 随每次运行写入 `results.json → archive.dataset.input_sha256`。

**其他输入**　`config/published.json` 是来自各原文的事实性计数及引用位置。逐研究的原文、表号和计算规则见 [SOURCES.md](docs/SOURCES.md)。`config/baseline.json` 仅作对照，`config/literature.json` 是文献筛选与方法的人工编码。报价、调用、并集和顺序示例由本研究构造，不是从第三方模型合成的数据。核心流程不依赖需要授权的外部数据。
