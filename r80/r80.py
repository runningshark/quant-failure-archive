# -*- coding: utf-8 -*-
"""第八十轮（第 291–293 条）：用美股的恐慌指数 VIX 给 BTC 择时。用法：py r80.py count | py r80.py"""
import json, os, sys
import numpy as np, pandas as pd
from tharness import evaluate, lag_to
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
HURDLE = 3.8; START, END = "2013-01-01", "2026-05-23"; SPLIT = pd.Timestamp("2020-01-01")


def btc():
    x = pd.read_csv(os.path.join(D, "coinmetrics_btc.csv")); x.index = pd.to_datetime(x.time); return x.PriceUSD.astype(float).dropna()


def fred(s):
    x = pd.read_csv(os.path.join(D, s + ".csv"), parse_dates=["observation_date"]).set_index("observation_date")[s]; return pd.to_numeric(x, errors="coerce").dropna()


def pos(kind, px, win=252, n=20):
    v, v3 = fred("VIXCLS"), fred("VXVCLS")
    if kind == "VX1": s = (v < v.rolling(win).median()).astype(float).where(v.rolling(win).median().notna())            # VIX 低于它之前一年（252 个交易日，含当天）的中位数
    elif kind == "VX2": s = (v - v.shift(n) <= 0).astype(float).where(v.shift(n).notna())                              # VIX 比 20 个交易日前低或一样
    else: r = v / v3.reindex(v.index); s = (r < 1.0).astype(float).where(r.notna())                                     # VIX 低于 3 个月 VIX（期限结构正常）
    return lag_to(s, px.index)                                                                                             # BTC 的第 d 天只用 d 以前的美股收盘


NAMES = {"VX1": (291, "VIX 低于它之前一年的中位数就持有 BTC"), "VX2": (292, "VIX 比 20 个交易日前低就持有 BTC（恐慌在退）"), "VX3": (293, "VIX 低于 3 个月 VIX（恐慌的期限结构正常）就持有 BTC")}
VAR = {"VX1": [("半年的中位数", dict(win=126)), ("两年的中位数", dict(win=504))], "VX2": [("和 10 个交易日前比", dict(n=10)), ("和 60 个交易日前比", dict(n=60))], "VX3": []}


def main():
    px = btc()
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for k in NAMES:
            p = pos(k, px); p = p[(p.index >= START) & (p.index <= END)].dropna(); print(k, "%s 起 %d 天，换仓 %d 次，持有 %.0f%%" % (p.index[0].date(), len(p), (p.diff().fillna(0) != 0).sum(), 100 * p.mean()))
        return
    R = {}
    for k in NAMES:
        var = {lab: pos(k, px, **kw) for lab, kw in VAR[k]}; var["晚一天"] = pos(k, px).shift(1)
        if k == "VX3":
            v, v3 = fred("VIXCLS"), fred("VXVCLS"); r = v / v3.reindex(v.index); var["低于 3 个月 VIX 的 95%"] = lag_to((r < 0.95).astype(float).where(r.notna()), px.index); var["低于 3 个月 VIX 的 105%"] = lag_to((r < 1.05).astype(float).where(r.notna()), px.index)
        o, df = evaluate(pos(k, px), px, START, END, SPLIT, HURDLE, variants=var); o["no"], o["name"], o["id"] = NAMES[k][0], NAMES[k][1], k; R[k] = o; df.to_csv(os.path.join(HERE, "results", "detail80_%s.csv" % k))
        print(o["no"], k, o["verdict"], "|", {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a in ("alpha", "t", "t_train", "t_test", "shift_p", "t_cost2", "switches", "share_in", "ann_in", "ann_out")}, "| 变体", {a: (round(b["alpha"], 3), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results", "results80.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
