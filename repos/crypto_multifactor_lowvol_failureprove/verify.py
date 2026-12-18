"""第 1461 条复现检查：从头准备数据、重跑，和仓库里的 results/results.json 逐项比对。

用法（在本文件夹里）：
    py verify.py            # 下载数据（约 50 MB + 1,400 个小文件）并重跑，约 1–2 分钟计算
依赖：pandas、numpy（原作者锁定的是 pandas 2.3.3 / numpy 2.0.2，其他版本应同样通过）
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
py = sys.executable

subprocess.run([py, str(HERE / "code/get_data.py")], check=True)
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([py, str(HERE / "code/run_1461.py"), str(HERE / "work/author"),
                    str(HERE / "work/fwd"), tmp], check=True)
    new = json.loads((Path(tmp) / "results.json").read_text())
old = json.loads((HERE / "results/results.json").read_text())


def flat(d, pre=""):
    for k, v in d.items():
        key = f"{pre}{k}"
        if isinstance(v, dict):
            yield from flat(v, key + ".")
        else:
            yield key, v


o, n = dict(flat(old)), dict(flat(new))
bad = []
for k, v in o.items():
    w = n.get(k)
    if isinstance(v, float) and isinstance(w, (int, float)):
        if not (math.isnan(v) and math.isnan(w)) and abs(v - w) > 1e-9 * max(1.0, abs(v)):
            bad.append((k, v, w))
    elif v != w:
        bad.append((k, v, w))
print(f"比对 {len(o)} 项，不一致 {len(bad)} 项")
for b in bad[:20]:
    print("  ", b)
print("判定：", "确认失败" if new["verdict"]["failed"] else "没有被推翻")
sys.exit(1 if bad else 0)
