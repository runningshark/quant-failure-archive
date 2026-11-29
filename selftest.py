# -*- coding: utf-8 -*-
"""
第四十九轮自检。用法：py selftest.py（约 5 分钟）
1. 未来函数：把数据截短到某一天，截止日之前已经平仓的交易必须和用全部数据算出来的完全一样（14 个候选都查）。
2. 两种写法：每笔交易的出场（逐根循环的写法和一次算很多笔的写法）必须一致。
3. 规则重算：不用 numpy，另写一遍 6 个候选（X1、X2、X3、X8、X9、X13）的信号和止损价，必须和主程序逐根一致。
4. 手工小例子：NR7、内包线、旗形、等高被扫、回归通道各造一段价格，信号应该出现在预期的那一根。
5. 随机对照重算。  6. 安慰剂。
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


def py_avwap(o, h, l, c, qv, atr, k=10):
    """每个锚点从头累加（不用前缀和）。"""
    sh, sl = py_swings(h, l, k)
    out = {}
    N = len(c)
    anchors = [(j, 1) for j in range(N) if sh[j]] + [(j, -1) for j in range(N) if sl[j]]
    nxt = {1: sorted(j for j, d in anchors if d == 1), -1: sorted(j for j, d in anchors if d == -1)}
    for d in (1, -1):
        A = nxt[d]
        for i, j in enumerate(A):
            end = (A[i + 1] + k) if i + 1 < len(A) else N        # 下一个同类锚点确认的那一根起换成新的
            pv = v = 0.0
            prev = None
            for t in range(j, min(end, N)):
                pv += (h[t] + l[t] + c[t]) / 3.0 * qv[t]; v += qv[t]
                cur = pv / v if v > 0 else None
                if t >= j + k and prev is not None and cur is not None and atr[t] is not None and atr[t] > 0:
                    if d == 1 and c[t] > cur and c[t - 1] <= prev:
                        out.setdefault(t, []).append((1, cur - atr[t])); break
                    if d == -1 and c[t] < cur and c[t - 1] >= prev:
                        out.setdefault(t, []).append((-1, cur + atr[t])); break
                prev = cur
    res = {}
    for t, v in out.items():
        if len({x[0] for x in v}) == 1:
            res[t] = v[0]
    return res


def py_cvd(o, h, l, c, qv, atr, tb, k=5, lo=6, hi=60, det=168):
    N = len(c)
    d = [2 * tb[i] - qv[i] for i in range(N)]
    cvd, run = [], 0.0
    for i in range(N):
        a = max(i - det, 0)
        base = sum(d[a:i]) / (i - a) if i > a else 0.0
        run += d[i] - base
        cvd.append(run)
    sh, sl = py_swings(h, l, k)
    out, ph, pl = {}, None, None
    for t in range(k, N):
        j = t - k
        A = atr[t]
        cand = []
        if sh[j]:
            if ph is not None and lo <= j - ph <= hi and h[j] > h[ph] and cvd[j] < cvd[ph] and A is not None and A > 0:
                cand.append((-1, h[j] + 0.1 * A))
            ph = j
        if sl[j]:
            if pl is not None and lo <= j - pl <= hi and l[j] < l[pl] and cvd[j] > cvd[pl] and A is not None and A > 0:
                cand.append((1, l[j] - 0.1 * A))
            pl = j
        if len(cand) == 1:
            out[t] = cand[0]
    return out


def py_hvn(o, h, l, c, qv, atr, k=5, mult=2.0, life=120):
    sh, sl = py_swings(h, l, k)
    N = len(c)
    out, lo, hi = {}, None, None
    for t in range(N):
        A = atr[t]
        cand = []
        if lo is not None and t > lo[0]:
            if t - lo[0] > life or c[t] < lo[1]:
                lo = None
            elif A is not None and A > 0 and l[t] <= lo[1] + 0.25 * A and c[t] > lo[1]:
                cand.append((1, lo[1] - A)); lo = None
        if hi is not None and t > hi[0]:
            if t - hi[0] > life or c[t] > hi[1]:
                hi = None
            elif A is not None and A > 0 and h[t] >= hi[1] - 0.25 * A and c[t] < hi[1]:
                cand.append((-1, hi[1] + A)); hi = None
        if len(cand) == 1:
            out[t] = cand[0]
        j = t - k
        if j >= 50 and (sh[j] or sl[j]) and qv[j] >= mult * sum(qv[j - 50:j]) / 50.0:
            if sl[j]:
                lo = (t, l[j])
            if sh[j]:
                hi = (t, h[j])
    return out


def py_break(h, l, c, atr, setup, hi, lo, wait=3):
    out, cur = {}, None
    for t in range(len(c)):
        if cur is not None:
            A = atr[t]
            if t - cur > wait:
                cur = None
            elif A is not None and A > 0 and c[t] > hi[cur]:
                out[t] = (1, lo[cur] - 0.1 * A); cur = None
            elif A is not None and A > 0 and c[t] < lo[cur]:
                out[t] = (-1, hi[cur] + 0.1 * A); cur = None
        if setup[t]:
            cur = t
    return out


def py_nr7(o, h, l, c, qv, atr):
    r = [h[i] - l[i] for i in range(len(c))]
    setup = [i >= 6 and r[i] < min(r[i - 6:i]) for i in range(len(c))]
    return py_break(h, l, c, atr, setup, h, l)


def py_ib(o, h, l, c, qv, atr):
    setup = [i >= 1 and h[i] <= h[i - 1] and l[i] >= l[i - 1] for i in range(len(c))]
    return py_break(h, l, c, atr, setup, [None] + h[:-1], [None] + l[:-1])


def py_eq(o, h, l, c, qv, atr, k=3, tol=0.1, lo=4, hi=60, life=60):
    sh, sl = py_swings(h, l, k)
    out, ph, pl, eh, el = {}, None, None, None, None
    for t in range(len(c)):
        A = atr[t]
        cand = []
        if eh is not None and t > eh[0]:
            if t - eh[0] > life or c[t] > eh[1]:
                eh = None
            elif A is not None and A > 0 and h[t] > eh[1] and c[t] < eh[1]:
                cand.append((-1, h[t] + 0.1 * A)); eh = None
        if el is not None and t > el[0]:
            if t - el[0] > life or c[t] < el[1]:
                el = None
            elif A is not None and A > 0 and l[t] < el[1] and c[t] > el[1]:
                cand.append((1, l[t] - 0.1 * A)); el = None
        if len(cand) == 1:
            out[t] = cand[0]
        j = t - k
        if j >= 0 and A is not None and A > 0:
            if sh[j]:
                if ph is not None and lo <= j - ph <= hi and abs(h[j] - h[ph]) <= tol * A and max(h[j + 1:t + 1]) <= max(h[j], h[ph]):
                    eh = (t, max(h[j], h[ph]))
                ph = j
            if sl[j]:
                if pl is not None and lo <= j - pl <= hi and abs(l[j] - l[pl]) <= tol * A and min(l[j + 1:t + 1]) >= min(l[j], l[pl]):
                    el = (t, min(l[j], l[pl]))
                pl = j
    return out


def cols(S):
    h, l, c = S.h.tolist(), S.l.tolist(), S.c.tolist()
    return S.o.tolist(), h, l, c, S.qv.tolist(), py_atr(h, l, c)


def same(S, kind, mine, **o):
    sig, stop, _ = SG.SIG[kind](S, **o)
    got = {int(i): (int(sig[i]), float(stop[i])) for i in np.flatnonzero(sig)}
    if set(got) != set(mine):
        return len(set(got) ^ set(mine)), len(got)
    bad = sum(1 for i in got if got[i][0] != mine[i][0] or abs(got[i][1] - mine[i][1]) > 1e-7 * abs(mine[i][1]))
    return bad, len(got)


PICK = [S for S in X.SERIES if S.sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "DOGEUSDT")]
C = {S.id: cols(S) for S in PICK}
for kind, name, fn in (("avwap", "X1 摆动点锚定 VWAP", lambda S: py_avwap(*C[S.id])), ("cvd", "X2 CVD 背离", lambda S: py_cvd(*C[S.id], tb=SG.taker(S).tolist())),
                       ("hvn", "X3 高成交量节点", lambda S: py_hvn(*C[S.id])), ("nr7", "X8 NR7", lambda S: py_nr7(*C[S.id])),
                       ("ib", "X9 内包线", lambda S: py_ib(*C[S.id])), ("eq", "X13 等高等低被扫", lambda S: py_eq(*C[S.id]))):
    bad = tot = 0
    for S in PICK:
        b, n = same(S, kind, fn(S))
        bad += b; tot += n
    say("规则重算·" + name, bad == 0 and tot > 0, "4 个合约 %d 个信号，方向或止损价不一致 %d 个" % (tot, bad))

# ---------- 4. 手工小例子 ----------


def fake(rows, atr=None):
    S = G.Series()
    n = len(rows)
    S.sym, S.id, S.n = "TEST", 10 ** 6 + n, n
    S.t = 1700006400000 // 86400000 * 86400000 + np.arange(n) * H1MS
    S.o, S.h, S.l, S.c = (np.array([r[i] for r in rows], float) for i in range(4))
    S.qv = np.array([r[4] if len(r) > 4 else 1.0 for r in rows], float)
    S.atr = np.full(n, 1.0) if atr is None else np.asarray(atr, float)
    S.inu = np.ones(n, bool)
    return S


bar = lambda p, r=1.0: (p, p + r, p - r, p)
# NR7：6 根高低差 2，第 6 根高低差 0.4（99.8–100.2），第 7 根收 100.5 → 做多，止损 99.8 − 0.1
rows = [bar(100)] * 6 + [(100, 100.2, 99.8, 100.0), (100.0, 100.6, 99.9, 100.5), bar(100.5)]
s, st, _ = SG.sig_nr7(fake(rows))
say("手工例子·X8 NR7", list(np.flatnonzero(s)) == [7] and s[7] == 1 and abs(st[7] - 99.7) < 1e-9, "信号在第 %s 根（应为第 7 根、做多、止损 99.7）" % list(np.flatnonzero(s)))
# 内包线：母线 99–101，内包线 99.5–100.5，下一根收 98.8 → 做空，止损 101 + 0.1
rows = [(100, 102, 98, 100), (100, 101, 99, 100), (100, 100.5, 99.5, 100), (100, 100.2, 98.7, 98.8), bar(98.8)]
s, st, _ = SG.sig_inside(fake(rows))
ok = s[3] == -1 and abs(st[3] - 101.1) < 1e-9 and s[2] == 0
say("手工例子·X9 内包线", ok, "第 3 根：方向 %s，止损 %s（应为做空、101.1）" % (s[3], st[3]))
# 旗形：12 根横在 100（99.9–100.1），第 12 根冲到 105（旗杆，高度 5.1），之后 6 根在 103–104.5，第 19 根收 105.5 → 做多，止损 103 − 0.1
rows = [(100, 100.1, 99.9, 100)] * 12 + [(100, 105, 100, 104.5)] + [(104, 104.5, 103, 104)] * 6 + [(104, 105.6, 104, 105.5), bar(105.5, 0.2)]
s, st, _ = SG.sig_flag(fake(rows))
say("手工例子·X4 旗形", list(np.flatnonzero(s)) == [19] and s[19] == 1 and abs(st[19] - 102.9) < 1e-9, "信号在第 %s 根（应为第 19 根、做多、止损 102.9）" % list(np.flatnonzero(s)))
# 回归通道：100 根在 100 上下交替 ±0.1，第 100 根收 99.0（远低于下沿 99.8）→ 做多，止损 99.0 − 1.5，止盈约 100
rows = [(100, 100.2, 99.8, 100 + (0.1 if i % 2 else -0.1)) for i in range(100)] + [(100, 100, 98.9, 99.0), bar(99.0, 0.2)]
s, st, tg = SG.sig_reg(fake(rows))
say("手工例子·X7 回归通道", list(np.flatnonzero(s)) == [100] and s[100] == 1 and abs(st[100] - 97.5) < 1e-9 and 99.9 < tg[100] < 100.05, "信号在第 %s 根，止盈 %.3f（应为第 100 根、做多、止损 97.5、止盈约 100）" % (list(np.flatnonzero(s)), tg[100] if len(tg) > 100 else float("nan")))

# ---------- 5. 随机对照重算 ----------
bad, n = 0, 0
for sid in ("X1", "X5", "X9", "X10"):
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
rng = np.random.default_rng(2026112949)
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
