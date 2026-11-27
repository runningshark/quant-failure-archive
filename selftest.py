# -*- coding: utf-8 -*-
"""
第八轮自检。用法：py selftest.py
1. 未来函数：把数据截短到某一天，截止日之前每个调仓日的仓位必须和用全部数据算出来的完全一样。
2. 信号和选币：挑几个调仓日，直接读原始表格，用逐个币、逐天的循环重算三个信号并重新选多空两边，必须和程序里的仓位完全一致。
3. 安慰剂：把信号换成随机数，t 值应该在 0 附近。
"""
import os
import subprocess
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = "specs8" if os.path.exists(os.path.join(HERE, "specs8.py")) else "specs"

if len(sys.argv) > 2 and sys.argv[1] == "dump":
    X = __import__(MOD)
    np.savez_compressed(sys.argv[2], n=len(X.IDX), **{s["id"]: X.book(s).values for s in X.SPECS})
    sys.exit(0)

X = __import__(MOD)
S = X.S
ok_all = True


def say(name, ok, detail):
    global ok_all
    ok_all &= bool(ok)
    print("%s  %s：%s" % ("通过" if ok else "没通过", name, detail), flush=True)


# ---------- 1. 未来函数 ----------
for cut in ("2023-06-30", "2025-09-30"):
    tmp = os.path.join(HERE, "_cut.npz")
    subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), "dump", tmp], check=True, env=dict(os.environ, R8_END=cut))
    z = np.load(tmp)
    n = int(z["n"])
    wk = X.P.weekly[:n]
    worst = {s["id"]: float(np.abs(X.book(s).values[:n][wk] - z[s["id"]][wk]).max()) for s in X.SPECS}
    os.remove(tmp)
    say("未来函数（数据截到 %s）" % cut, max(worst.values()) == 0.0, "截止日之前 %d 个调仓日的仓位，最大差 %s" % (int(wk.sum()), worst))

# ---------- 2. 信号和选币，笨办法重算 ----------
close = pd.read_csv(os.path.join(S.DATA, "close.csv.gz"), index_col=0, parse_dates=True)
qvol = pd.read_csv(os.path.join(S.DATA, "qvol.csv.gz"), index_col=0, parse_dates=True)
U = S.universe(X.P, 30, True)
bad, checked = [], 0
for day in ("2021-05-30", "2023-07-30", "2025-11-02"):
    d = pd.Timestamp(day)
    i = close.index.get_loc(d)
    coins = [c for c in X.COLS if bool(U.at[d, c])]
    ill, abv, m7 = {}, {}, {}
    for c in coins:
        px, q = close[c].values, qvol[c].values
        vals = []
        for j in range(i - 29, i + 1):
            if j >= 1 and px[j] == px[j] and px[j - 1] == px[j - 1] and q[j] == q[j] and q[j] > 0:
                vals.append(abs(px[j] / px[j - 1] - 1.0) / q[j])
        if len(vals) >= 20:
            ill[c] = sum(vals) / len(vals)
        recent = [q[j] for j in range(i - 6, i + 1)]
        base = [q[j] for j in range(i - 62, i - 6) if q[j] == q[j]]
        if all(x == x for x in recent) and len(base) >= 42 and sum(base) > 0:
            abv[c] = sum(recent) / (sum(base) * 7.0 / 56.0)
        if px[i] == px[i] and px[i - 7] == px[i - 7] and all(px[j] == px[j] for j in range(i - 7, i + 1)):
            m7[c] = px[i] / px[i - 7] - 1.0

    def legs(sig, n_leg, min_n):
        names = [c for c in coins if c in sig]
        if len(names) < max(min_n, 2 * n_leg):
            return set(), set()
        order = sorted(names, key=lambda c: (sig[c], list(X.COLS).index(c)))
        return set(order[-n_leg:]), set(order[:n_leg])

    med = float(np.median([abv[c] for c in coins if c in abv]))
    up = {c: m7[c] for c in coins if c in abv and abv[c] >= med and c in m7}
    for sid, (lo_, sh_) in (("L1", legs(ill, 10, 24)), ("L2", legs(abv, 10, 24)), ("L3", legs(up, 5, 12))):
        w = X.book(X.BY_ID[sid]).loc[d]
        checked += 1
        if set(w.index[w > 0]) != lo_ or set(w.index[w < 0]) != sh_:
            bad.append((day, sid, sorted(set(w.index[w > 0]) ^ lo_)[:4], sorted(set(w.index[w < 0]) ^ sh_)[:4]))
say("信号和选币重算", not bad, "3 个调仓日 × 3 个候选，共 %d 组多空名单，不一致的 %d 组 %s" % (checked, len(bad), bad[:2] if bad else ""))

# ---------- 3. 安慰剂 ----------
rng = np.random.default_rng(20261127)
ts = []
for k in range(40):
    sig = pd.DataFrame(rng.standard_normal(X.P.close.shape), index=X.IDX, columns=X.COLS).where(X.P.close.notna())
    r, _ = S.simulate(X.xs(sig), X.P.ret, F=X.P.fund, cost=S.COST, rebal=X.P.weekly, pen=X.P.pen, start=X.START)
    ts.append(S.nw_t(r.values))
ts = np.array(ts)
say("安慰剂（随机信号，40 次）", abs(ts.mean()) < 1.0, "t 平均 %.2f，标准差 %.2f，范围 %.2f 到 %.2f" % (ts.mean(), ts.std(), ts.min(), ts.max()))

print("全部通过" if ok_all else "有没通过的项")
sys.exit(0 if ok_all else 1)
