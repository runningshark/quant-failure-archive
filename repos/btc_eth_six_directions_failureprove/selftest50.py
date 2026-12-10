# -*- coding: utf-8 -*-
"""
第五十轮自检。用法：py selftest50.py
1. 未来函数：数据截短到某一天，截止日 3 天以前平仓的交易不变（4 个候选）。
2. 两种写法：逐根循环和一次算很多笔的出场一致（最长持有按各自的规则）。
3. 限价单：用最直白的循环重算 L3、L4 每个信号的挂单价、哪一根成交、成交价，和主程序逐笔一致。
4. 随手进场的对照：抽查，都在“前后 30 天、去掉前后各 hold 根”的范围里，止损倍数相同，R 和逐根循环一致（最长持有按各自的规则）。
5. 安慰剂：随机进场当“规则”，超出随手进场的 t 应该以 0 为中心。
"""
import csv
import datetime
import gzip
import json
import math
import os
import pickle
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = "specs50"
KEYS = ["sym", "t_e", "t_x", "d", "F", "px", "exit"]

if len(sys.argv) > 2 and sys.argv[1] == "dump":
    X = __import__(MOD)
    out = {s["id"]: X.run(s)[KEYS + ["R_net"]].values.tolist() for s in X.SPECS}
    pickle.dump(out, open(sys.argv[2], "wb"))
    sys.exit(0)

import numpy as np          # noqa: E402
import pandas as pd         # noqa: E402

X = __import__(MOD)
G = X.G
ok_all = True


def say(name, ok, detail):
    global ok_all
    ok_all &= bool(ok)
    print("%s  %s：%s" % ("通过" if ok else "没通过", name, detail), flush=True)


MAIN = {s["id"]: X.run(s) for s in X.SPECS}

# ---------- 1. 未来函数 ----------
for cut in ("2022-06-30", "2025-03-31"):
    tmp = os.path.join(HERE, "_cut.pkl")
    subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), "dump", tmp], check=True, env=dict(os.environ, R10_END=cut))
    z = pickle.load(open(tmp, "rb"))
    os.remove(tmp)
    lim = (pd.Timestamp(cut) - pd.Timedelta(days=3)).value // 10 ** 6
    bad, n = [], 0
    for sid, tr in MAIN.items():
        a = [tuple(r) for r in tr[KEYS + ["R_net"]].values.tolist() if r[2] < lim]
        b = [tuple(r) for r in z[sid] if r[2] < lim]
        n += len(a)
        if a != b:
            bad.append((sid, len(a), len(b)))
    say("未来函数（数据截到 %s）" % cut, not bad, "截止日前 3 天之前平仓的 %d 笔交易，不一致的候选 %s" % (n, bad or "没有"))

# ---------- 2. 两种写法 ----------
bad, n = [], 0
for opt in (False, True):
    for sid, tr in (MAIN.items() if not opt else [(k, X.run(X.BY_ID[k], optimistic=True)) for k in MAIN]):
        for s_id, g in tr.groupby("sid"):
            S = X.ALL[s_id]
            x, px, code = G.run_vec(S, g.e.values, g.d.values, g.F.values, g["S"].values, g["T"].values, g.lmt.values, hold=X.KIND[X.BY_ID[sid]["kind"]]["hold"], optimistic=opt)
            same = (x == g.x.values) & np.isclose(px, g.px.values, rtol=0, atol=1e-12) & (np.array([G.CODE[c] for c in code]) == g.exit.values)
            n += len(g)
            if not same.all():
                bad.append((sid, opt, int((~same).sum())))
say("两种写法", not bad, "%d 笔（两种 K 线内顺序的假设各算一遍），不一致 %s" % (n, bad or "0 笔"))

# ---------- 3. 限价单重算 ----------
from signals49 import SIG   # noqa: E402
for sid in ("L3", "L4"):
    cfg = X.KIND[X.BY_ID[sid]["kind"]]
    tr = MAIN[sid]
    mine = []
    for S in X.SERIES:
        sig = SIG[cfg["sig"]](S)[0].tolist()
        o, h, l, c, atr, inu = (z.tolist() for z in (S.o, S.h, S.l, S.c, S.atr, S.inu))
        ends = {int(r.e): int(r.x) for r in tr[tr.sid == S.id].itertuples()}
        busy = -1
        for t in range(S.n):
            if sig[t] == 0 or t <= busy or not atr[t] > 0:
                continue
            d = sig[t]
            E = c[t]
            busy = min(t + cfg["nb"], S.n - 1)
            for u in range(t + 1, min(t + cfg["nb"], S.n - 1) + 1):
                if (l[u] <= E) if d > 0 else (h[u] >= E):
                    if inu[u]:
                        mine.append((S.id, t, u, d, min(o[u], E) if d > 0 else max(o[u], E)))
                        busy = ends.get(u, busy)            # 出场的那一根用主程序的（出场另有第 2 项核对）
                    break
    got = [(int(r.sid), int(r.sig), int(r.e), int(r.d), float(r.F)) for r in tr.sort_values(["sid", "e"]).itertuples()]
    say("限价单重算·" + sid, sorted(mine) == got, "主程序 %d 笔，重算 %d 笔，%s" % (len(got), len(mine), "逐笔一致" if sorted(mine) == got else "不一致"))

# ---------- 4. 随手进场的对照 ----------
bad, n = 0, 0
for sid in ("L1", "L2", "L3", "L4"):
    HOLD_ = X.KIND[X.BY_ID[sid]["kind"]]["hold"]
    tr = MAIN[sid]
    smp = tr.sample(150, random_state=1).sort_index()
    dbg = []
    _ov, _og = G.run_vec, G.GAP_BARS
    G.run_vec = lambda *a_, **k_: _ov(*a_, **dict(k_, hold=HOLD_)); G.GAP_BARS = HOLD_
    m, cnt = G.controls(X.ALL, smp, seed=7, debug=dbg)
    G.run_vec, G.GAP_BARS = _ov, _og
    for z in dbg:
        S = X.ALL[z["sid"]]
        for i in range(len(z["u"])):
            row = smp.loc[z["own"][i]]
            u = int(z["u"][i])
            okw = abs(S.t[u] - S.t[row.e]) <= 30 * 86400000 and abs(u - row.e) > HOLD_ and u >= 1 and bool(z["lmt"][i]) == bool(row.lmt)
            x, px, typ = G.run_trade(S, u, int(z["d"][i]), z["F"][i], z["S"][i], z["T"][i], bool(z["lmt"][i]), HOLD_)
            okr = abs(int(z["d"][i]) * (px - z["F"][i]) / z["D"][i] - z["Rg"][i]) < 1e-9 and abs(z["D"][i] / S.atr[u - 1] - row.s_atr) < 1e-9
            n += 1
            bad += int(not (okw and okr))
say("随机对照重算", bad == 0, "抽查 4 个候选各 150 笔交易的 %d 笔对照，不在范围里或 R 不一致的 %d 笔" % (n, bad))

# ---------- 5. 安慰剂 ----------
rng = np.random.default_rng(2026112950)
pool = [(S.id, i) for S in X.SERIES for i in np.flatnonzero(S.inu[1:] & np.isfinite(S.atr[:-1])) + 1]
pool = np.array(pool)


def placebo(lmt, m=1500):
    rows = []
    while len(rows) < m:
        sid, e = pool[rng.integers(len(pool))]
        S = X.ALL[sid]
        d = 1 if rng.random() < 0.5 else -1
        A = S.atr[e - 1]
        D = rng.uniform(0.5, 2.0) * A
        if lmt:
            E = S.c[e - 1] - d * rng.uniform(0.2, 1.5) * A
            if not ((S.l[e] <= E) if d > 0 else (S.h[e] >= E)):
                continue
            F = min(S.o[e], E) if d > 0 else max(S.o[e], E)
        else:
            E = F = S.o[e]
        Sp, Tp = E - d * D, E + d * 2 * D
        x, px, typ = G.run_trade(S, e, d, F, Sp, Tp, lmt)
        rows.append(G.book(S, e - 1, e, d, F, E, Sp, Tp, D, lmt, x, px, typ))
    tr = pd.DataFrame(rows)
    c, _ = G.controls(X.ALL, tr, seed=int(rng.integers(1 << 30)))
    return X.edge_stats(tr, c)["t"]


for lmt, reps in ((False, 60), (True, 40)):
    ts = np.array([placebo(lmt) for _ in range(reps)])
    say("安慰剂（%s，%d 次，每次 1500 笔）" % ("限价单" if lmt else "市价单", reps), abs(ts.mean()) < 0.3 and 0.75 < ts.std() < 1.3 and (np.abs(ts) >= 2).mean() <= 0.12,
        "超出随机进场的 t：平均 %.2f，标准差 %.2f，|t| ≥ 2 的占 %.0f%%（应该在 5%% 左右）" % (ts.mean(), ts.std(), 100 * (np.abs(ts) >= 2).mean()))

print("全部通过" if ok_all else "有没通过的项")
sys.exit(0 if ok_all else 1)
