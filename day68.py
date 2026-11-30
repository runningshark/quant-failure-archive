# -*- coding: utf-8 -*-
"""读一天的数据，跑信号；以及读出场需要的“这一天 + 下一天”的成交。"""
import datetime as dt, os
import numpy as np
import engine68 as G
HERE = os.path.dirname(os.path.abspath(__file__)); NPZ = os.path.join(HERE, "data", "npz")
SYMS = ("BTCUSDT", "ETHUSDT")
DAYS = ["%s-10" % m for m in ("2025-11", "2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10")]
nxt = lambda d: (dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat()
def load(sym, d):
    a = np.load(os.path.join(NPZ, "tr_%s_%s.npz" % (sym, d))); b = np.load(os.path.join(NPZ, "ob_%s_%s.npz" % (sym, d)))
    return (a["t"], a["p"], a["q"], a["s"].astype(np.int64)), (b["t"], b["bid"], b["ask"], b["bv"], b["av"])
def signals(sym, d, nobook=False):
    (t, p, q, s), (ot, bid, ask, bv, av) = load(sym, d)
    if nobook:                                                   # 不用盘口（失衡和点差都当成 0）
        ot = ot[:0]; bid = bid[:0]; ask = ask[:0]; bv = bv[:0]; av = av[:0]
    return G.run(t, p, q, s, ot, bid, ask, bv, av)
def two_days(sym, d):
    a = np.load(os.path.join(NPZ, "tr_%s_%s.npz" % (sym, d))); b = np.load(os.path.join(NPZ, "tr_%s_%s.npz" % (sym, nxt(d))))
    return np.concatenate([a["t"], b["t"]]), np.concatenate([a["p"], b["p"]]), len(a["t"])
