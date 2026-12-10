# -*- coding: utf-8 -*-
"""
第十二轮自检。用法：py selftest.py（约 1 分半）
1. 未来函数：把数据截短到某一天，截止日之前已经平仓的交易必须和用全部数据算出来的完全一样。
2. 两种写法：每笔交易的出场（逐根循环的写法和一次算很多笔的写法）必须一致，两种 K 线内顺序的假设都比。
3. 规则重算：不用 numpy 和 pandas，直接读 CSV，另写一遍 6 个候选（摆动点、双底双顶、头肩、三角形，包含处理、分型、笔、MACD、一买二买三买），从信号到每笔净 R 重算，必须一致。
4. 随机对照重算：抽查的交易，对照进场的那一根必须在“前后 30 天、去掉前后 48 根”的范围里，对照的 R 和逐根循环的写法一致。
5. 安慰剂：用和行情无关的随机进场当“规则”，超出随机进场的 t 应该以 0 为中心、标准差约 1；|t| ≥ 2 的约占 5%。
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
MOD = "specs12" if os.path.exists(os.path.join(HERE, "specs12.py")) else "specs"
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

# ---------- 3. 规则重算（不用 numpy、pandas） ----------
DATA = os.path.join(HERE, "data")
U = json.load(open(os.path.join(DATA, "universe.json")))
FUND = {}
with open(os.path.join(DATA, "funding_daily.csv")) as f:
    rd = csv.reader(f)
    head = next(rd)
    for r in rd:
        FUND[r[0][:10]] = {head[i]: (float(r[i]) if r[i] else 0.0) for i in range(1, len(r))}


def segments(sym):
    rows = []
    with gzip.open(os.path.join(DATA, "h1", sym + ".csv.gz"), "rt") as f:
        rd = csv.reader(f)
        next(rd)
        for r in rd:
            rows.append((int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])))
    segs, cur = [], [rows[0]]
    for r in rows[1:]:
        if r[0] - cur[-1][0] > 86400000:
            segs.append(cur)
            cur = []
        cur.append(r)
    segs.append(cur)
    return segs


def prep(sym, rows):
    t = [r[0] for r in rows]; o = [r[1] for r in rows]; h = [r[2] for r in rows]; l = [r[3] for r in rows]; c = [r[4] for r in rows]; qv = [r[5] for r in rows]
    n = len(t)
    atr = [None] * n
    tr = [h[0] - l[0]] + [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])) for i in range(1, n)]
    if n >= 14:
        a = sum(tr[:14]) / 14.0
        atr[13] = a
        for i in range(14, n):
            a = (a * 13 + tr[i]) / 14.0
            atr[i] = a
    inu, fh = [], []
    for ti in t:
        dt = datetime.datetime.utcfromtimestamp(ti / 1000.0)
        q = "%04d-%02d-01" % (dt.year, (dt.month - 1) // 3 * 3 + 1)
        inu.append(sym in U.get(q, []))
        fh.append(FUND.get(dt.strftime("%Y-%m-%d"), {}).get(sym, 0.0) / 24.0)
    return dict(t=t, o=o, h=h, l=l, c=c, qv=qv, atr=atr, inu=inu, fh=fh, n=n)


def swing(h, l, j, k):
    if j < k or j + k >= len(h):
        return False, False
    return (h[j] > max(h[j - k:j]) and h[j] >= max(h[j + 1:j + k + 1])), (l[j] < min(l[j - k:j]) and l[j] <= min(l[j + 1:j + k + 1]))


def trade(P, e, d, F, S, T, lmt):
    last = min(e + 47, P["n"] - 1)
    for i in range(e, last + 1):
        o, h, l = P["o"][i], P["h"][i], P["l"][i]
        if d > 0:
            if i > e and o <= S:
                return i, o, "stop"
            if i > e and o >= T:
                return i, o, "target"
            if l <= S:
                return i, (min(F, S) if i == e else S), "stop"
            if (i > e or not lmt) and h >= T:
                return i, T, "target"
        else:
            if i > e and o >= S:
                return i, o, "stop"
            if i > e and o <= T:
                return i, o, "target"
            if h >= S:
                return i, (max(F, S) if i == e else S), "stop"
            if (i > e or not lmt) and l <= T:
                return i, T, "target"
    return last, P["c"][last], ("time" if last == e + 47 else "end")


def rec(sym, P, e, d, F, E, S, T, D, lmt):
    x, px, typ = trade(P, e, d, F, S, T, lmt)
    cin = 0.0002 if lmt else 0.001
    cout = 0.0002 if typ == "target" else 0.001
    fund = d * sum(P["fh"][e:x + 1])
    net = d * (px / F - 1.0) - cin - cout - fund
    return (sym, P["t"][e], P["t"][x], d, F, px, typ, net * F / D)


def ema_list(x, n):
    a = 2.0 / (n + 1.0)
    out, e = [], None
    for i, v in enumerate(x):
        e = v if i == 0 else a * v + (1 - a) * e
        out.append(e)
    return out


def macd_lists(c):
    e12, e26 = ema_list(c, 12), ema_list(c, 26)
    m = [p - q for p, q in zip(e12, e26)]
    s9 = ema_list(m, 9)
    hist = [p - q for p, q in zip(m, s9)]
    for i in range(min(33, len(c))):
        m[i] = None
        hist[i] = None
    return m, hist


def pat_double(P):
    n, h, l, c, atr = P["n"], P["h"], P["l"], P["c"], P["atr"]
    out = []
    lows, highs = [], []
    armL = armS = None
    for t in range(n):
        A = atr[t]
        lg = sh_ = None
        if armL is not None:
            H, bot, b = armL
            if l[t] < bot or t - b > 60:
                armL = None
            elif c[t] > H:
                lg = bot - 0.1 * A
                armL = None
        if armS is not None:
            Lq, top, b = armS
            if h[t] > top or t - b > 60:
                armS = None
            elif c[t] < Lq:
                sh_ = top + 0.1 * A
                armS = None
        if lg is not None and sh_ is None:
            out.append((t, 1, lg))
        elif sh_ is not None and lg is None:
            out.append((t, -1, sh_))
        j = t - 3
        if j < 0:
            continue
        isH, isL = swing(h, l, j, 3)
        good = A is not None and A > 0
        if isL:
            if lows and good:
                a, b = lows[-1], j
                if 6 <= b - a <= 120 and abs(l[b] - l[a]) <= 0.5 * A:
                    H = max(h[a:b + 1])
                    bot = min(l[a], l[b])
                    if H - bot >= 1.5 * A and max(c[b + 1:t + 1]) <= H:
                        armL = (H, bot, b)
            lows.append(j)
        if isH:
            if highs and good:
                a, b = highs[-1], j
                if 6 <= b - a <= 120 and abs(h[b] - h[a]) <= 0.5 * A:
                    Lq = min(l[a:b + 1])
                    top = max(h[a], h[b])
                    if top - Lq >= 1.5 * A and min(c[b + 1:t + 1]) >= Lq:
                        armS = (Lq, top, b)
            highs.append(j)
    return out


def pat_hs(P):
    n, h, l, c, atr = P["n"], P["h"], P["l"], P["c"], P["atr"]
    out = []
    lows, highs = [], []
    armL = armS = None
    line = lambda q, x: q[1] + (q[3] - q[1]) * (x - q[0]) / (q[2] - q[0])
    for t in range(n):
        A = atr[t]
        lg = sh_ = None
        if armL is not None:
            q, rs, cc = armL
            if l[t] < rs or t - cc > 60:
                armL = None
            elif c[t] > line(q, t):
                lg = rs - 0.1 * A
                armL = None
        if armS is not None:
            q, rs, cc = armS
            if h[t] > rs or t - cc > 60:
                armS = None
            elif c[t] < line(q, t):
                sh_ = rs + 0.1 * A
                armS = None
        if lg is not None and sh_ is None:
            out.append((t, 1, lg))
        elif sh_ is not None and lg is None:
            out.append((t, -1, sh_))
        j = t - 3
        if j < 0:
            continue
        isH, isL = swing(h, l, j, 3)
        good = A is not None and A > 0
        if isL:
            if len(lows) >= 2 and good:
                a, b, cc = lows[-2], lows[-1], j
                if l[b] < l[a] and l[b] < l[cc] and abs(l[a] - l[cc]) <= 1.0 * A and min(l[a], l[cc]) - l[b] >= 0.5 * A and cc - a <= 200:
                    seg1, seg2 = h[a:b + 1], h[b:cc + 1]
                    n1 = a + seg1.index(max(seg1))
                    n2 = b + seg2.index(max(seg2))
                    if n1 < n2:
                        q = (n1, h[n1], n2, h[n2])
                        if min(h[n1], h[n2]) - l[b] >= 1.5 * A and all(c[x] <= line(q, x) for x in range(cc + 1, t + 1)):
                            armL = (q, l[cc], cc)
            lows.append(j)
        if isH:
            if len(highs) >= 2 and good:
                a, b, cc = highs[-2], highs[-1], j
                if h[b] > h[a] and h[b] > h[cc] and abs(h[a] - h[cc]) <= 1.0 * A and h[b] - max(h[a], h[cc]) >= 0.5 * A and cc - a <= 200:
                    seg1, seg2 = l[a:b + 1], l[b:cc + 1]
                    n1 = a + seg1.index(min(seg1))
                    n2 = b + seg2.index(min(seg2))
                    if n1 < n2:
                        q = (n1, l[n1], n2, l[n2])
                        if h[b] - max(l[n1], l[n2]) >= 1.5 * A and all(c[x] >= line(q, x) for x in range(cc + 1, t + 1)):
                            armS = (q, h[cc], cc)
            highs.append(j)
    return out


def pat_tri(P):
    n, h, l, c, atr = P["n"], P["h"], P["l"], P["c"], P["atr"]
    out = []
    lows, highs = [], []
    arm = None
    seen = set()
    for t in range(n):
        A = atr[t]
        if arm is not None:
            a1, a2, b1, b2, last = arm
            up = h[a1] + (h[a2] - h[a1]) * (t - a1) / (a2 - a1)
            dn = l[b1] + (l[b2] - l[b1]) * (t - b1) / (b2 - b1)
            if t - last > 60 or up <= dn:
                arm = None
            elif c[t] > up:
                out.append((t, 1, l[b2] - 0.1 * A))
                arm = None
            elif c[t] < dn:
                out.append((t, -1, h[a2] + 0.1 * A))
                arm = None
        j = t - 3
        if j < 0:
            continue
        isH, isL = swing(h, l, j, 3)
        if isL:
            lows.append(j)
        if isH:
            highs.append(j)
        if not (isH or isL) or len(highs) < 2 or len(lows) < 2 or A is None or not A > 0:
            continue
        a1, a2, b1, b2 = highs[-2], highs[-1], lows[-2], lows[-1]
        if (a2, b2) in seen:
            continue
        if not (h[a2] < h[a1] and l[b2] > l[b1] and max(a1, b1) < min(a2, b2) and t - min(a1, b1) <= 120 and h[a1] - l[b1] >= 2.0 * A):
            continue
        U = lambda x: h[a1] + (h[a2] - h[a1]) * (x - a1) / (a2 - a1)
        D = lambda x: l[b1] + (l[b2] - l[b1]) * (x - b1) / (b2 - b1)
        if U(t) - D(t) < 0.5 * A:
            continue
        last = max(a2, b2)
        if all(D(x) <= c[x] <= U(x) for x in range(last + 1, t + 1)):
            arm = (a1, a2, b1, b2, last)
            seen.add((a2, b2))
    return out


def chan_pure(h, l, gap=4):
    """包含处理、分型、笔：另写一遍。返回 [(确认的那一根, 最后几个端点)]。端点 = (类型, 合并序号, 高, 低, 极值那一根)。"""
    bars = []
    pts = []
    events = []
    for i in range(len(h)):
        if bars:
            last = bars[-1]
            if (h[i] <= last[0] and l[i] >= last[1]) or (h[i] >= last[0] and l[i] <= last[1]):
                rising = len(bars) == 1 or bars[-1][0] > bars[-2][0]
                nh = max(last[0], h[i]) if rising else min(last[0], h[i])
                nl = max(last[1], l[i]) if rising else min(last[1], l[i])
                if nh != last[0]:
                    last[2] = i
                if nl != last[1]:
                    last[3] = i
                last[0], last[1] = nh, nl
                continue
        bars.append([h[i], l[i], i, i])
        if len(bars) < 3:
            continue
        p, q, r = bars[-3], bars[-2], bars[-1]
        mi = len(bars) - 2
        if q[0] > p[0] and q[0] > r[0]:
            f = (1, mi, q[0], q[1], q[2])
        elif q[1] < p[1] and q[1] < r[1]:
            f = (-1, mi, q[0], q[1], q[3])
        else:
            continue
        if not pts:
            pts.append(f)
            continue
        lp = pts[-1]
        if f[0] == lp[0]:
            if (f[0] == 1 and f[2] > lp[2]) or (f[0] == -1 and f[3] < lp[3]):
                pts[-1] = f
                events.append((i, pts[-7:]))
        else:
            top, bot = (lp, f) if lp[0] == 1 else (f, lp)
            if f[1] - lp[1] >= gap and top[2] > bot[2] and bot[3] < top[3]:
                pts.append(f)
                events.append((i, pts[-7:]))
    return events


def force(hist, a, b, d):
    seg = hist[a:b + 1]
    if not seg or any(v is None for v in seg):
        return None
    return sum(max(-v, 0.0) for v in seg) if d == -1 else sum(max(v, 0.0) for v in seg)


def beichi(hist, Q):
    p0, p1, p2, p3 = Q
    d = p3[0]
    if (d == -1 and not p3[3] < p1[3]) or (d == 1 and not p3[2] > p1[2]):
        return False
    cur, prev = force(hist, p2[4], p3[4], d), force(hist, p0[4], p1[4], d)
    return cur is not None and prev is not None and cur < prev


def pat_chan(P, which):
    h, l, atr = P["h"], P["l"], P["atr"]
    _, hist = macd_lists(P["c"])
    out = {}
    used = set()
    for i, Q in chan_pure(h, l):
        cur = Q[-1]
        if len(Q) < 2:
            continue
        tag = (Q[-2][4], cur[0])
        if tag in used:
            continue
        A = atr[i]
        if A is None or not A > 0:
            continue
        d = -cur[0]
        hit = False
        if which == 1 and len(Q) >= 4:
            hit = beichi(hist, Q[-4:])
        elif which == 2 and len(Q) >= 6:
            prev = Q[-3]
            hit = beichi(hist, Q[-6:-2]) and ((d > 0 and cur[3] > prev[3]) or (d < 0 and cur[2] < prev[2]))
        elif which == 3 and len(Q) >= 6:
            z = Q[-6:]
            if d > 0:
                zg, zd = min(z[0][2], z[2][2]), max(z[1][3], z[3][3])
                hit = zg > zd and cur[3] > zg
            else:
                zd, zg = max(z[0][3], z[2][3]), min(z[1][2], z[3][2])
                hit = zg > zd and cur[2] < zd
        if hit:
            used.add(tag)
            s = cur[3] - 0.1 * A if d > 0 else cur[2] + 0.1 * A
            out[i] = (d, s) if i not in out else None   # 同一根两个信号：不做（实际上一根最多一个）
    return [(i, v[0], v[1]) for i, v in sorted(out.items()) if v is not None]


PAT = {"G1": pat_double, "G2": pat_hs, "G3": pat_tri,
       "C1": lambda P: pat_chan(P, 1), "C2": lambda P: pat_chan(P, 2), "C3": lambda P: pat_chan(P, 3)}


def indep(kind):
    out = []
    for sym in sorted(f.split(".")[0] for f in os.listdir(os.path.join(DATA, "h1"))):
        for rows in segments(sym):
            P = prep(sym, rows)
            n, o, atr, inu = P["n"], P["o"], P["atr"], P["inu"]
            busy = -1
            for t, d, stop in PAT[kind](P):
                e = t + 1
                if e >= n:
                    break
                if busy > t or not inu[e]:
                    continue
                A = atr[t]
                if A is None or not A > 0:
                    continue
                D = max(d * (o[e] - stop), 0.5 * A)
                if D > 3.0 * A:
                    continue
                r = rec(sym, P, e, d, o[e], o[e], o[e] - d * D, o[e] + d * 2 * D, D, False)
                out.append(r)
                busy = P["t"].index(r[2])
    return sorted(out, key=lambda r: (r[1], r[0]))


for sid in ("G1", "G2", "G3", "C1", "C2", "C3"):
    a = indep(sid)
    b = [tuple(r) for r in MAIN[sid][KEYS + ["R_net"]].values.tolist()]
    b = sorted(b, key=lambda r: (r[1], r[0]))
    same = len(a) == len(b) and all(x[:4] == y[:4] and x[6] == y[6] and abs(x[4] - y[4]) <= 1e-12 * abs(y[4]) and abs(x[5] - y[5]) <= 1e-12 * abs(y[5])
                                    and abs(x[7] - y[7]) < 1e-9 for x, y in zip(a, b))
    say("规则重算 %s" % sid, same, "另写的循环 %d 笔，程序 %d 笔，逐笔比较进出时间、方向、价格、净 R" % (len(a), len(b)))

# ---------- 4. 随机对照重算 ----------
bad, n = 0, 0
for sid in ("G1", "G3", "C1", "C3"):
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

# ---------- 5. 安慰剂 ----------
rng = np.random.default_rng(20261128)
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
