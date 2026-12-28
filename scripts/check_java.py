"""可选交叉验证。用 JDK 11+ 的源文件模式运行每个报价候选。"""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from slicelab import quote


def invoke(java, folder, *args):
    """保留 Java 的原始输出，固定诊断语言，避免依赖用户的系统语言。"""
    command = [java, "-Duser.language=en", "-Duser.country=US",
               f"-Djava.io.tmpdir={folder}", *args]
    proc = subprocess.run(command, cwd=folder, env=dict(os.environ, TMPDIR=str(folder)),
                          capture_output=True, timeout=60)
    (folder / "stdout.txt").write_bytes(proc.stdout)
    (folder / "stderr.txt").write_bytes(proc.stderr)
    return proc.returncode, proc.stdout.decode(), proc.stderr.decode(errors="replace")


def check_traces(name, output):
    """逐项检查输入标识、顺序、长度和值，同时排除缺失或重复的轨迹。"""
    rows = output.splitlines()
    if len(rows) != 200:
        raise ValueError(f"{name} 应输出 200 条轨迹，实得 {len(rows)} 条")
    for index, row in enumerate(rows):
        vip, n = index >= 100, index % 100 + 1
        flag, count, values = row.split("\t")
        if (flag, count) != (str(vip).lower(), str(n)):
            raise ValueError(f"{name} 第 {index + 1} 行输入错误，实得 {flag}, {count}")
        actual = json.loads(values)
        if actual != quote.execute(vip, n, name) or any(type(x) is not int for x in actual):
            raise ValueError(f"{name} 在 vip={flag}, n={n} 的 Java 与 Python 输出不一致")
    return len(rows)


def check(java, work):
    source = (ROOT / "examples/Quote.java").read_text(encoding="utf-8")
    work.mkdir(parents=True, exist_ok=True)
    if any(work.iterdir()):
        raise ValueError(f"工作目录应为新目录或空目录，避免覆盖已有记录：{work}")
    code, modules, error = invoke(java, work, "--list-modules")
    compiler = re.search(r"^jdk\.compiler@(\d+).*", modules, re.M)
    if code or not compiler or int(compiler[1]) < 11:
        raise ValueError(f"需要含 jdk.compiler 的 JDK 11 或以上版本。{error}")

    counts = {}
    for name, variant in quote.VARIANTS.items():
        folder = work / name
        folder.mkdir()
        (folder / "Quote.java").write_text(quote.java_source(source, name), encoding="utf-8")
        code, output, error = invoke(java, folder, "Quote.java", "--all")
        if variant.valid:
            if code:
                raise ValueError(f"{name} 运行失败，退出码 {code}。{error}")
            counts[name] = check_traces(name, output)
        else:
            # 单有非零退出码不够，还要确认使用原第 5 行的 p 时无法解析该变量。
            diagnostic = r"Quote\.java:5: error: cannot find symbol(?:[^\n]*\n){1,4}\s*symbol:\s+variable p\b"
            if code <= 0 or output or not re.search(diagnostic, error):
                raise ValueError(f"{name} 未复现预期的 p 未声明诊断。{error}")
    report = {"compiler": compiler[0], "traces": counts, "total": sum(counts.values()),
              "missing_declaration": "cannot find symbol: variable p"}
    (work / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--java", default="java", help="JDK 11+ 的 java 可执行文件路径")
    parser.add_argument("--work-dir", type=Path, required=True, help="用于存放源码和输出的新目录或空目录")
    args = parser.parse_args()
    java = shutil.which(args.java)
    if not java:
        parser.error(f"未找到 Java 可执行文件 {args.java}")
    try:
        report = check(os.path.abspath(java), args.work_dir.expanduser().resolve())
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))
    print(f'{report["compiler"]}，{len(report["traces"])} 个有效候选共 {report["total"]} 条轨迹一致。')
    print("删除第 4 行后，Java 编译器报告变量 p 未声明。")


if __name__ == "__main__":
    main()
