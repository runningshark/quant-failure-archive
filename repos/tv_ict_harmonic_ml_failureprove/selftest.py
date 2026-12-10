# -*- coding: utf-8 -*-
"""
第四十三到四十六轮自检。用法：py selftest.py（约 10 分钟）
1. 未来函数：把数据截短到某一天，截止日之前已经平仓的交易必须和用全部数据算出来的完全一样（18 个候选都查）。
2. 两种写法：每笔交易的出场（逐根循环的写法和一次算很多笔的写法）必须一致，两种 K 线内顺序的假设都比。
3. 规则重算：不用 numpy，直接读 CSV，另写一遍 6 个候选（I2、I4、I5、S1、W1、R2）的信号和止损价，必须和主程序逐根一致。
4. 手工小例子：给 5 个候选各造一段价格，信号应该出现在预期的那一根。
5. 随机对照重算：抽查的交易，对照进场的那一根必须在“前后 30 天、去掉前后 48 根”的范围里，对照的 R 和逐根循环的写法一致。
6. 安慰剂：用和行情无关的随机进场当“规则”，超出随机进场的 t 应该以 0 为中心、标准差约 1。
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
MOD = "specs"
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
            S = X.SERIES[s_id]
            x, px, code = G.run_vec(S, g.e.values, g.d.values, g.F.values, g["S"].values, g["T"].values, g.lmt.values, optimistic=opt)
            same = (x == g.x.values) & np.isclose(px, g.px.values, rtol=0, atol=1e-12) & (np.array([G.CODE[c] for c in code]) == g.exit.values)
            n += len(g)
            if not same.all():
                bad.append((sid, opt, int((~same).sum())))
say("两种写法", not bad, "%d 笔（两种 K 线内顺序的假设各算一遍），不一致 %s" % (n, bad or "0 笔"))

# ---------- 3. 规则重算（不用 numpy） ----------
import signals as SG   # noqa: E402

DATA = os.path.join(HERE, "data")
H1MS = 3600000


def py_atr(h, l, c, n=14):
    N = len(h)
    tr = [h[0] - l[0]] + [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])) for i in range(1, N)]
    out = [None] * N
    if N >= n:
        a = sum(tr[:n]) / float(n)
        out[n - 1] = a
        for i in range(n, N):
            a = (a * (n - 1) + tr[i]) / n
            out[i] = a
    return out


def py_swings(h, l, k):
    N = len(h)
    sh, sl = [False] * N, [False] * N
    for j in range(k, N - k):
        sh[j] = h[j] > max(h[j - k:j]) and h[j] >= max(h[j + 1:j + k + 1])
        sl[j] = l[j] < min(l[j - k:j]) and l[j] <= min(l[j + 1:j + k + 1])
    return sh, sl


def py_pdh(t, o, h, l, c, atr):
    out, byday = {}, {}
    for i in range(len(t)):
        byday.setdefault(t[i] // 86400000, []).append(i)
    for d, idx in byday.items():
        p = byday.get(d - 1)
        if not p or len(p) < 20:
            continue
        ph, pl = max(h[i] for i in p), min(l[i] for i in p)
        for i in idx:
            if c[i] > ph:
                out[i] = (1, l[i] - 0.1 * atr[i]); break
            if c[i] < pl:
                out[i] = (-1, h[i] + 0.1 * atr[i]); break
    return out


def py_struct(t, o, h, l, c, atr, k=3):
    """返回 {根: (事件 ±1 BOS / ±2 CHoCH, 止损参考的摆动点价)}"""
    sh, sl = py_swings(h, l, k)
    out, state, lh, ll, last_h, last_l = {}, 0, None, None, None, None
    for i in range(len(t)):
        up = lh is not None and c[i] > lh
        dn = ll is not None and c[i] < ll
        if up and not dn:
            out[i] = (1 if state == 1 else 2, last_l); state, lh = 1, None
        elif dn and not up:
            out[i] = (-1 if state == -1 else -2, last_h); state, ll = -1, None
        j = i - k
        if j >= 0:
            if sh[j]:
                lh = last_h = h[j]
            if sl[j]:
                ll = last_l = l[j]
    return out


def py_bos(t, o, h, l, c, atr, which):
    out = {}
    for i, (ev, ref) in py_struct(t, o, h, l, c, atr).items():
        if abs(ev) == which and ref is not None:
            d = 1 if ev > 0 else -1
            out[i] = (d, ref - d * 0.1 * atr[i])
    return out


def py_wy(t, o, h, l, c, atr, qv, look=48, width=8.0, vol=1.5):
    out = {}
    for i in range(look, len(t)):
        A = atr[i - 1]
        if A is None or not A > 0:
            continue
        rh, rl = max(h[i - look:i]), min(l[i - look:i])
        vm = sum(qv[i - 20:i]) / 20.0
        if rh - rl > width * A or qv[i] <= vol * vm:
            continue
        if l[i] < rl and c[i] > rl:
            out[i] = (1, l[i] - 0.1 * A)
        elif h[i] > rh and c[i] < rh:
            out[i] = (-1, h[i] + 0.1 * A)
    return out


def py_lb(t, o, h, l, c, atr, nline=3):
    out, lines = {}, []
    for i in range(len(t)):
        x = c[i]
        if not lines:
            if i > 0 and x != c[i - 1]:
                lines.append((min(x, c[i - 1]), max(x, c[i - 1]), 1 if x > c[i - 1] else -1))
            continue
        lo0, hi0, d0 = lines[-1]
        last = lines[-nline:]
        A = atr[i]
        if d0 == 1:
            if x > hi0:
                lines.append((hi0, x, 1))
            elif x < min(z[0] for z in last):
                lines.append((x, lo0, -1))
                if A is not None and A > 0:
                    out[i] = (-1, max(z[1] for z in last) + 0.1 * A)
        else:
            if x < lo0:
                lines.append((x, lo0, -1))
            elif x > max(z[1] for z in last):
                lines.append((hi0, x, 1))
                if A is not None and A > 0:
                    out[i] = (1, min(z[0] for z in last) - 0.1 * A)
    return out


def py_smt(a, b, look=48, near=3):
    """a、b：(t, o, h, l, c, atr)；返回 a 上的信号。"""
    t, o, h, l, c, atr = a
    pos = {x: i for i, x in enumerate(b[0])}
    bh, bl = b[2], b[3]
    out = {}
    for i in range(look, len(t)):
        q = pos.get(t[i])
        if q is None or q < look + near:
            continue
        A = atr[i]
        s0 = q - near + 1                                   # 另一个合约最近 near 根的第一根
        ref_h, ref_l = max(bh[s0 - look:s0]), min(bl[s0 - look:s0])
        p_newh = max(bh[s0:q + 1]) > ref_h
        p_newl = min(bl[s0:q + 1]) < ref_l
        if h[i] > max(h[i - look:i]) and not p_newh and c[i] < o[i]:
            out[i] = (-1, h[i] + 0.1 * A)
        elif l[i] < min(l[i - look:i]) and not p_newl and c[i] > o[i]:
            out[i] = (1, l[i] - 0.1 * A)
    return out


def cols(S):
    atr = py_atr(S.h.tolist(), S.l.tolist(), S.c.tolist())
    return S.t.tolist(), S.o.tolist(), S.h.tolist(), S.l.tolist(), S.c.tolist(), atr


def same(S, kind, mine, **o):
    sig, stop, _ = SG.SIG[kind](S, **o)
    got = {int(i): (int(sig[i]), float(stop[i])) for i in np.flatnonzero(sig)}
    if set(got) != set(mine):
        return len(set(got) ^ set(mine)), len(got)
    bad = sum(1 for i in got if got[i][0] != mine[i][0] or abs(got[i][1] - mine[i][1]) > 1e-9 * abs(mine[i][1]))
    return bad, len(got)


PICK = [S for S in X.SERIES if S.sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "DOGEUSDT", "LINKUSDT", "XRPUSDT")]
C = {S.id: cols(S) for S in PICK}
# ATR 本身先对一遍
da = max(abs(a - b) / b for S in PICK for a, b in zip(C[S.id][5], S.atr.tolist()) if a is not None and b == b)
say("规则重算·ATR", da < 1e-9, "6 个合约，和主程序的最大相对差 %.1e" % da)
for kind, name, fn in (("pdh", "I2 前一天高低点突破", lambda S: py_pdh(*C[S.id])), ("bos", "I4 BOS", lambda S: py_bos(*C[S.id], which=1)),
                       ("choch", "I5 CHoCH", lambda S: py_bos(*C[S.id], which=2)), ("wy", "W1 威科夫", lambda S: py_wy(*C[S.id], qv=S.qv.tolist())),
                       ("lb", "R2 三线反转", lambda S: py_lb(*C[S.id]))):
    bad = tot = 0
    for S in PICK:
        b, n = same(S, kind, fn(S))
        bad += b; tot += n
    say("规则重算·" + name, bad == 0 and tot > 0, "6 个合约 %d 个信号，方向或止损价不一致 %d 个" % (tot, bad))
bad = tot = 0
by = {S.sym: S for S in PICK if S.sym in ("BTCUSDT", "ETHUSDT")}
for a, b in (("BTCUSDT", "ETHUSDT"), ("ETHUSDT", "BTCUSDT")):
    bb, n = same(by[a], "smt", py_smt(C[by[a].id], C[by[b].id]))
    bad += bb; tot += n
say("规则重算·S1 SMT 背离", bad == 0 and tot > 0, "2 个合约 %d 个信号，不一致 %d 个" % (tot, bad))

# ---------- 4. 手工小例子 ----------


def fake(rows, sym="TEST", atr=None):
    """rows：(开, 高, 低, 收[, 成交额])，从某天 00:00 起每小时一根。"""
    S = G.Series()
    n = len(rows)
    S.sym, S.id, S.n = sym, 10 ** 6 + n, n
    S.t = 1700006400000 // 86400000 * 86400000 + np.arange(n) * H1MS
    S.o, S.h, S.l, S.c = (np.array([r[i] for r in rows], float) for i in range(4))
    S.qv = np.array([r[4] if len(r) > 4 else 1.0 for r in rows], float)
    S.atr = np.full(n, 1.0) if atr is None else np.asarray(atr, float)
    S.inu = np.ones(n, bool)
    return S


flat = lambda p, n: [(p, p + 0.5, p - 0.5, p)] * n
# I1：00–08 点区间 [99.5, 100.5]；09 点那根冲到 102 收回 100.2 → 第 9 根做空，止损 102 + 0.1
rows = flat(100, 8) + [(100, 100.4, 99.8, 100.1), (100.1, 102.0, 100.0, 100.2)] + flat(100, 6)
s, st, _ = SG.sig_amd(fake(rows))
say("手工例子·I1 AMD", list(np.flatnonzero(s)) == [9] and s[9] == -1 and abs(st[9] - 102.1) < 1e-9, "信号在第 %s 根，方向 %s，止损 %s（应为第 9 根、做空、102.1）" % (list(np.flatnonzero(s)), s[9], st[9]))
# I2：第一天 24 根在 [99.5, 100.5]；第二天第 3 根收 101 → 做多，止损 = 那根最低 100.2 − 0.1
rows = flat(100, 24) + flat(100, 3) + [(100.3, 101.2, 100.2, 101.0)] + flat(101, 4)
s, st, _ = SG.sig_pdh(fake(rows))
say("手工例子·I2 前一天高点", list(np.flatnonzero(s)) == [27] and s[27] == 1 and abs(st[27] - 100.1) < 1e-9, "信号在第 %s 根（应为第 27 根、做多、止损 100.1）" % list(np.flatnonzero(s)))
# W1：48 根窄区间 [99.5, 100.5]，第 48 根放量跌到 99 收回 100 → 做多，止损 98.9
rows = flat(100, 48) + [(100, 100.3, 99.0, 100.0, 3.0)] + flat(100, 3)
s, st, _ = SG.sig_wyckoff(fake(rows))
say("手工例子·W1 弹簧", list(np.flatnonzero(s)) == [48] and s[48] == 1 and abs(st[48] - 98.9) < 1e-9, "信号在第 %s 根（应为第 48 根、做多、止损 98.9）" % list(np.flatnonzero(s)))
# R1：砖 1；收盘 100,101,102,103（三块上升砖），再 102.5（不动），再 100.9（跌满 2 块 → 转向做空，止损 103）
cl = [100, 101, 102, 103, 102.5, 100.9, 100.5]
s, st, _ = SG.sig_renko(fake([(x, x + 0.1, x - 0.1, x) for x in cl]))
say("手工例子·R1 砖形图", list(np.flatnonzero(s)) == [5] and s[5] == -1 and abs(st[5] - 103.0) < 1e-9, "信号在第 %s 根，止损 %s（应为第 5 根、做空、103）" % (list(np.flatnonzero(s)), st[5] if len(s) > 5 else None))
# R2：收盘 100,101,102,103,104（四条上升线：100–101、101–102、102–103、103–104），再 102.5（没破最近 3 条的最低 101），再 100.5（破了 → 做空，止损 104.1）
cl = [100, 101, 102, 103, 104, 102.5, 100.5, 100.4]
s, st, _ = SG.sig_linebreak(fake([(x, x + 0.1, x - 0.1, x) for x in cl]))
say("手工例子·R2 三线反转", list(np.flatnonzero(s)) == [6] and s[6] == -1 and abs(st[6] - 104.1) < 1e-9, "信号在第 %s 根，止损 %s（应为第 6 根、做空、104.1）" % (list(np.flatnonzero(s)), st[6]))

# ---------- 5. 随机对照重算 ----------
bad, n = 0, 0
for sid in ("I2", "V1", "T1", "R1"):
    tr = MAIN[sid]
    smp = tr.sample(150, random_state=1).sort_index()
    dbg = []
    m, cnt = G.controls(X.SERIES, smp, seed=7, debug=dbg)
    for z in dbg:
        S = X.SERIES[z["sid"]]
        for i in range(len(z["u"])):
            row = smp.loc[z["own"][i]]
            u = int(z["u"][i])
            okw = abs(S.t[u] - S.t[row.e]) <= 30 * 86400000 and abs(u - row.e) > 48 and u >= 1 and not z["lmt"][i]
            x, px, typ = G.run_trade(S, u, int(z["d"][i]), z["F"][i], z["S"][i], z["T"][i], bool(z["lmt"][i]))
            okr = abs(int(z["d"][i]) * (px - z["F"][i]) / z["D"][i] - z["Rg"][i]) < 1e-9 and abs(z["D"][i] / S.atr[u - 1] - row.s_atr) < 1e-9
            n += 1
            bad += int(not (okw and okr))
say("随机对照重算", bad == 0, "抽查 4 个候选各 150 笔交易的 %d 笔对照，不在范围里或 R 不一致的 %d 笔" % (n, bad))

# ---------- 6. 安慰剂 ----------
rng = np.random.default_rng(20261129)
pool = [(S.id, i) for S in X.SERIES for i in np.flatnonzero(S.inu[1:] & np.isfinite(S.atr[:-1])) + 1]
pool = np.array(pool)


def placebo(lmt, m=1500):
    rows = []
    while len(rows) < m:
        sid, e = pool[rng.integers(len(pool))]
        S = X.SERIES[sid]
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
    c, _ = G.controls(X.SERIES, tr, seed=int(rng.integers(1 << 30)))
    return X.edge_stats(tr, c)["t"]


for lmt, reps in ((False, 120),):
    ts = np.array([placebo(lmt) for _ in range(reps)])
    say("安慰剂（%s，%d 次，每次 1500 笔）" % ("限价单" if lmt else "市价单", reps), abs(ts.mean()) < 0.3 and 0.75 < ts.std() < 1.3 and (np.abs(ts) >= 2).mean() <= 0.12,
        "超出随机进场的 t：平均 %.2f，标准差 %.2f，|t| ≥ 2 的占 %.0f%%（应该在 5%% 左右）" % (ts.mean(), ts.std(), 100 * (np.abs(ts) >= 2).mean()))

print("全部通过" if ok_all else "有没通过的项")
sys.exit(0 if ok_all else 1)
