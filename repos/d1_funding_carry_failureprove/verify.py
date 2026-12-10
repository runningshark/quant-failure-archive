# -*- coding: utf-8 -*-
"""
复现脚本：python verify.py
只用 Python 自带模块。读取 data/ 里的币安现货日线和永续合约资金费率快照，用原策略文件自带的记账函数（custom_run）重跑：
  1. 资金费率本身逐年年化（全年都持有时能收多少）
  2. 策略逐年收益（占账户 %）和持仓时间占比，扣成本单边 0.10%
  3. 2024 年前 / 2024 年后 / 2025 年后的年化
  4. 参数网格（平均天数 × 建仓门槛 × 平仓门槛），6 个币平均年化
结果打印到屏幕，并写入 results/output.txt。
"""
import gzip
import importlib
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from core.data import day, funding  # noqa: E402

CFG = json.load(open(os.path.join(HERE, "entry.json"), encoding="utf-8"))
MOD = importlib.import_module("strategies." + CFG["module"])
SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT", "DOGEUSDT"]
COST = 0.001
OOS = "2024-01-01"


def load(sym):
    with gzip.open(os.path.join(HERE, "data", sym + "_1d.json.gz"), "rt") as f:
        B = json.load(f)
    B["done"] = [True] * len(B["c"])
    return B


def params(over=None):
    P = {p["key"]: p["value"] for p in MOD.META["params"]}
    P.update(CFG.get("params", {}))
    P.update(over or {})
    return P


def run(B, sym, P):
    return MOD.custom_run(B, P, COST, 0.01, int(P["days"]) + 1, 1.0, sym)


def annual(curve, a=None, b=None):
    e = [x for x in curve if (not a or day(x[0]) >= a) and (not b or day(x[0]) < b)]
    yrs = len(e) / 365.0
    return ((e[-1][1] / e[0][1]) ** (1 / yrs) - 1) * 100, sum(x[2] for x in e) / len(e) * 100


def yearly(curve):
    ys, prev, out = {}, None, {}
    for t, e, p in curve:
        y = day(t)[:4]
        ys.setdefault(y, [e, e, 0, 0])
        ys[y][1] = e; ys[y][2] += p; ys[y][3] += 1
    for y in sorted(ys):
        a, b, ip, n = ys[y]
        out[y] = ((b / (prev or a) - 1) * 100, ip / n * 100)
        prev = b
    return out


def main():
    D = {s: load(s) for s in SYMBOLS}
    P0 = params()
    out = ["# %s 复现结果\n" % MOD.META["name"],
           "参数：%s；成本单边 %.2f%%（建仓和平仓各扣现货、合约两边）。收益按整个账户计（默认一半买现货、一半做空单保证金）。\n" % (json.dumps(P0, ensure_ascii=False), COST * 100)]
    years = [str(y) for y in range(2019, 2027)]
    out.append("\n## 1. 资金费率本身的逐年年化（全年每天都持有空单，%）\n")
    out.append("| 币 | " + " | ".join(years) + " |\n|---|" + "---|" * len(years))
    for s in SYMBOLS:
        f, ys = funding(s), {}
        for t, r in zip(f["t"], f["r"]):
            ys[day(t)[:4]] = ys.get(day(t)[:4], 0) + r
        out.append("| %s | %s |" % (s, " | ".join("%+.1f" % (ys[y] * 100) if y in ys else "–" for y in years)))
    out.append("\n## 2. 策略逐年收益（占账户 %，括号是持仓时间占比）\n")
    out.append("| 币 | 全期 | " + " | ".join(years) + " |\n|---|---|" + "---|" * len(years))
    for s in SYMBOLS:
        r = run(D[s], s, P0)
        yy = yearly(r["curve"])
        out.append("| %s | %+.0f%%（%d 笔） | %s |" % (s, (r["equity"] - 1) * 100, len(r["trades"]),
                   " | ".join("%+.1f（%.0f%%）" % yy[y] if y in yy else "–" for y in years)))
    out.append("\n## 3. 分段年化（默认参数）\n")
    out.append("| 币 | 2024 年前 | 2024 年后 | 2025 年后 | 2024 年后持仓时间 |\n|---|---|---|---|---|")
    for s in SYMBOLS:
        c = run(D[s], s, P0)["curve"]
        a, b, r25 = annual(c, None, OOS)[0], annual(c, OOS), annual(c, "2025-01-01")[0]
        out.append("| %s | %.2f%% | %.2f%% | %.2f%% | %.0f%% |" % (s, a, b[0], r25, b[1]))
    out.append("\n## 4. 参数网格（6 个币平均年化，按 2024 年前排序）\n")
    out.append("| 平均天数 / 建仓门槛 / 平仓门槛 | 2024 年前 | 2024 年后 | 2025 年后 | 2024 年后持仓时间 |\n|---|---|---|---|---|")
    rows = []
    for d, en, ex in itertools.product(CFG["grid_days"], CFG["grid_enter"], CFG["grid_exit"]):
        if en > 0 and ex >= en:
            continue
        v = [0, 0, 0, 0]
        for s in SYMBOLS:
            c = run(D[s], s, params({"days": d, "enter": en, "exit": ex}))["curve"]
            a, b, r25 = annual(c, None, OOS)[0], annual(c, OOS), annual(c, "2025-01-01")[0]
            v = [v[0] + a / 6, v[1] + b[0] / 6, v[2] + r25 / 6, v[3] + b[1] / 6]
        rows.append(((d, en, ex), v))
    rows.sort(key=lambda x: -x[1][0])
    for (d, en, ex), v in rows:
        tag = " ←默认" if (d, en, ex) == (P0["days"], P0["enter"], P0["exit"]) else ""
        out.append("| %d / %g%% / %g%%%s | %.2f%% | %.2f%% | %.2f%% | %.0f%% |" % (d, en, ex, tag, v[0], v[1], v[2], v[3]))
    text = "\n".join(out) + "\n"
    print(text)
    with open(os.path.join(HERE, "results", "output.txt"), "w", encoding="utf-8") as f:
        f.write(text)


if __name__ == "__main__":
    main()
