# -*- coding: utf-8 -*-
"""
复现脚本：python verify.py
只用 Python 自带模块。读取 data/ 里的币安现货日线快照，用原项目同一套回测引擎（core/engine.py）重跑均线择时（基准策略）：
  1. 逐币：2024 年前 / 2024 年后的收益、夏普、最大回撤，和同期一直持有对比（扣成本单边 0.10%）
  2. 均线长度 20 / 50 / 100 / 150 / 200 的 6 币平均
  3. 改进方向探测：打开做空、加 200 日均线方向过滤、加 2 倍 ATR 止损并按每笔 1% 风险定仓
结果打印到屏幕，并写入 results/output.txt。
"""
import gzip
import importlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from core.engine import simulate, daily_curve, curve_stats  # noqa: E402
from core.data import day  # noqa: E402
from core.indicators import atr, sma  # noqa: E402

CFG = json.load(open(os.path.join(HERE, "entry.json"), encoding="utf-8"))
MOD = importlib.import_module("strategies." + CFG["module"])
SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT", "DOGEUSDT"]
COST, RISK = 0.001, 0.01
OOS = "2024-01-01"
SEGS = (("2024 年前", None, OOS), ("2024 年后（样本外）", OOS, None))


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


def base(B, P):
    return MOD.build(B, P)


def with_risk_stop(B, P):
    """改进探测：同样的进出场，但加 2 倍 ATR 止损，仓位 = 1% ÷ 止损距离（和趋势突破策略一样）。"""
    s = MOD.build(B, P)
    a = atr(B["h"], B["l"], B["c"], 20)
    s.update(sizing="risk", stop_dist=[2 * x if x else None for x in a])
    return s


def with_200_filter(B, P):
    """改进探测：只在收盘价高于 200 日均线时才允许做多。"""
    s = MOD.build(B, P)
    m = sma(B["c"], 200)
    s["enter"] = [e and m[i] is not None and B["c"][i] > m[i] for i, e in enumerate(s["enter"])]
    s["warmup"] = max(s["warmup"], 200)
    return s


def cut(x, e):
    return {k: (v[:e] if isinstance(v, list) else v) for k, v in x.items()}


def run(build, B, P, a=None, b=None):
    sig = build(B, P)
    n = len(B["c"])
    s = sig["warmup"]
    if a:
        s = max(s, next(i for i in range(n) if day(B["t"][i]) >= a))
    if b:
        e = next((i for i in range(n) if day(B["t"][i]) >= b), n)
        B, sig = cut(B, e), cut(sig, e)
    r = simulate(B, sig, COST, RISK, s, 1.0, "1d")
    st = curve_stats(daily_curve(r["curve"]))
    return st, len(r["trades"])


def hold(B, a=None, b=None):
    c, t = B["c"], B["t"]
    idx = [i for i in range(len(c)) if i >= 100 and (not a or day(t[i]) >= a) and (not b or day(t[i]) < b)]
    pk, md = 0, 0
    for i in idx:
        e = c[i] / c[idx[0]]
        pk = max(pk, e)
        md = min(md, e / pk - 1)
    return (c[idx[-1]] / c[idx[0]] - 1) * 100, md * 100


def avg(build, D, P):
    out = []
    for _, a, b in SEGS:
        rs = [run(build, D[s], P, a, b)[0] for s in SYMBOLS]
        out += [sum(r["sharpe"] for r in rs) / 6, sum(r["mdd"] for r in rs) / 6 * 100, sorted(r["ret"] for r in rs)[3] * 100]
    return out


def main():
    D = {s: load(s) for s in SYMBOLS}
    P0 = params()
    out = ["# %s 复现结果\n" % MOD.META["name"],
           "参数：%s；满仓、不加杠杆；成本单边 %.2f%%。这是基准策略：用来衡量别的策略值不值得那份复杂。\n" % (json.dumps(P0, ensure_ascii=False), COST * 100)]
    out.append("\n## 1. 逐币结果和一直持有对比\n")
    out.append("| 币 | 段 | 笔数 | 收益 | 夏普 | 最大回撤 | 同期持有收益 | 持有最大回撤 |\n|---|---|---|---|---|---|---|---|")
    for s in SYMBOLS:
        for name, a, b in SEGS:
            st, n = run(base, D[s], P0, a, b)
            h = hold(D[s], a, b)
            out.append("| %s | %s | %d | %+.0f%% | %.2f | %.0f%% | %+.0f%% | %.0f%% |" % (
                s, name, n, st["ret"] * 100, st["sharpe"], st["mdd"] * 100, h[0], h[1]))
    hb = [sum(hold(D[s], a, b)[1] for s in SYMBOLS) / 6 for _, a, b in SEGS]
    out.append("\n6 币平均最大回撤：一直持有 2024 年前 %.0f%%，2024 年后 %.0f%%。\n" % tuple(hb))
    head = "| 版本 | 2024 年前 夏普均 | 回撤均 | 收益中位 | 2024 年后 夏普均 | 回撤均 | 收益中位 |\n|---|---|---|---|---|---|---|"
    row = lambda name, v: "| %s | %.2f | %.0f%% | %+.0f%% | %.2f | %.0f%% | %+.0f%% |" % ((name,) + tuple(v))
    out.append("\n## 2. 均线长度（6 币平均）\n")
    out.append(head)
    for ma in CFG["ma_grid"]:
        out.append(row("%d 日%s" % (ma, "（默认）" if ma == P0["ma"] else ""), avg(base, D, params({"ma": ma}))))
    out.append("\n## 3. 改进方向探测（100 日均线，6 币平均）\n")
    out.append(head)
    out.append(row("原版（满仓、无止损）", avg(base, D, P0)))
    out.append(row("打开做空", avg(base, D, params({"short": 1}))))
    out.append(row("加 200 日均线方向过滤", avg(with_200_filter, D, P0)))
    out.append(row("加 2 倍 ATR 止损、每笔 1% 风险定仓", avg(with_risk_stop, D, P0)))
    text = "\n".join(out) + "\n"
    print(text)
    with open(os.path.join(HERE, "results", "output.txt"), "w", encoding="utf-8") as f:
        f.write(text)


if __name__ == "__main__":
    main()
