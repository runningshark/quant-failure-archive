# -*- coding: utf-8 -*-
"""
第十一轮自检。用法：py selftest.py（约 2 分钟）
1. 未来函数：把数据截短到某一天，截止日之前已经平仓的交易必须和用全部数据算出来的完全一样。
2. 两种写法：每笔交易的出场（逐根循环的写法和一次算很多笔的写法）必须一致，两种 K 线内顺序的假设都比。
3. 规则重算：不用 numpy 和 pandas，直接读 CSV，用另写的逐根循环把 F2（整数关口）、F3（枢轴点）、F4（VWAP）、F5（RSI 背离）从指标到每笔净 R 重算一遍，必须一致。
4. 随机对照重算：抽查的交易，对照进场的那一根必须在“前后 30 天、去掉前后 48 根、（限价单）会成交”的范围里，对照的 R 和逐根循环的写法一致。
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
MOD = "specs11" if os.path.exists(os.path.join(HERE, "specs11.py")) else "specs"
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
    # 4 小时方向
    blocks = []
    for i in range(n):
        b = t[i] // (4 * 3600000)
        if not blocks or blocks[-1][0] != b:
            blocks.append([b, h[i], l[i], c[i]])
        else:
            blocks[-1][1] = max(blocks[-1][1], h[i]); blocks[-1][2] = min(blocks[-1][2], l[i]); blocks[-1][3] = c[i]
    nb = len(blocks)
    BH = [x[1] for x in blocks]; BL = [x[2] for x in blocks]
    bias_b, state, lh, ll = [], 0, None, None
    for b in range(nb):
        up = lh is not None and blocks[b][3] > lh
        dn = ll is not None and blocks[b][3] < ll
        if up and not dn:
            state = 1
        elif dn and not up:
            state = -1
        bias_b.append(state)
        j = b - 3
        if j >= 3 and j + 3 < nb:
            if BH[j] > max(BH[j - 3:j]) and BH[j] >= max(BH[j + 1:j + 4]):
                lh = BH[j]
            if BL[j] < min(BL[j - 3:j]) and BL[j] <= min(BL[j + 1:j + 4]):
                ll = BL[j]
    bias, bi = [], -1
    for i in range(n):
        while bi + 1 < nb and (blocks[bi + 1][0] + 1) * 4 * 3600000 <= t[i] + 3600000:
            bi += 1
        bias.append(bias_b[bi] if bi >= 0 else 0)
    return dict(t=t, o=o, h=h, l=l, c=c, qv=qv, atr=atr, inu=inu, fh=fh, bias=bias, n=n)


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


def rsi_list(c, n=14):
    out = [None] * len(c)
    if len(c) <= n:
        return out
    ups = [max(c[i] - c[i - 1], 0.0) for i in range(1, len(c))]
    dns = [max(c[i - 1] - c[i], 0.0) for i in range(1, len(c))]
    au, ad = sum(ups[:n]) / n, sum(dns[:n]) / n
    for i in range(n, len(c)):
        if i > n:
            au = (au * (n - 1) + ups[i - 1]) / n
            ad = (ad * (n - 1) + dns[i - 1]) / n
        out[i] = 100.0 if ad == 0 else 100.0 - 100.0 / (1.0 + au / ad)
    return out


def indep(kind):
    out = []
    for sym in sorted(f.split(".")[0] for f in os.listdir(os.path.join(DATA, "h1"))):
        for rows in segments(sym):
            P = prep(sym, rows)
            n, o, h, l, c, atr, inu = P["n"], P["o"], P["h"], P["l"], P["c"], P["atr"], P["inu"]
            days = [ti // 86400000 for ti in P["t"]]
            hrs = [(ti // 3600000) % 24 for ti in P["t"]]
            dtab = {}
            for i in range(n):
                x = dtab.setdefault(days[i], [h[i], l[i], c[i], 0])
                x[0], x[1], x[2], x[3] = max(x[0], h[i]), min(x[1], l[i]), c[i], x[3] + 1
            vw = []
            cq = cv = 0.0
            for i in range(n):
                if i == 0 or days[i] != days[i - 1]:
                    cq = cv = 0.0
                tp = (h[i] + l[i] + c[i]) / 3.0
                if P["qv"][i] > 0 and tp > 0:
                    cq += P["qv"][i]
                    cv += P["qv"][i] / tp
                vw.append(cq / cv if cv > 0 else None)
            R = rsi_list(c)
            busy = -1
            order = None
            done = set()
            pl = ph = None
            for t in range(n):
                if order is not None and t > busy and inu[t]:
                    d, E, S, T, D, tag = order
                    if (d > 0 and l[t] <= E) or (d < 0 and h[t] >= E):
                        F = min(o[t], E) if d > 0 else max(o[t], E)
                        r = rec(sym, P, t, d, F, E, S, T, D, True)
                        out.append(r)
                        busy = P["t"].index(r[2])
                        if tag:
                            done.add(tag)
                order = None
                A = atr[t]
                sig = 0
                if kind == "F5":
                    j = t - 3
                    lng = sht = False
                    if j >= 0:
                        a, b = swing(h, l, j, 3)
                        if b:
                            if pl is not None and j - pl <= 60 and l[j] < l[pl] and R[j] is not None and R[pl] is not None and R[j] > R[pl]:
                                lng = True
                            pl = j
                        if a:
                            if ph is not None and j - ph <= 60 and h[j] > h[ph] and R[j] is not None and R[ph] is not None and R[j] < R[ph]:
                                sht = True
                            ph = j
                    if lng != sht:
                        sig = 1 if lng else -1
                        stop = l[j] - 0.1 * A if lng else h[j] + 0.1 * A
                if busy > t or A is None:
                    continue
                if sig and t + 1 < n and inu[t + 1]:
                    e = t + 1
                    D = max(sig * (o[e] - stop), 0.5 * A)
                    if D <= 3.0 * A:
                        r = rec(sym, P, e, sig, o[e], o[e], o[e] - sig * D, o[e] + sig * 2 * D, D, False)
                        out.append(r)
                        busy = P["t"].index(r[2])
                    continue
                cands = []
                if kind == "F2":
                    p = c[t]
                    k = math.floor(math.log10(p))
                    step = 10.0 ** (k - 1)
                    dn = math.floor(p / step + 1e-9) * step
                    up = math.ceil(p / step - 1e-9) * step
                    if p - dn <= 2 * A and p > dn + 0.1 * A:
                        cands.append((abs(p - (dn + 0.1 * A)), 1, dn + 0.1 * A, None))
                    if up - p <= 2 * A and p < up - 0.1 * A:
                        cands.append((abs(p - (up - 0.1 * A)), -1, up - 0.1 * A, None))
                if kind == "F3" and t + 1 < n and (days[t + 1] - 1) in dtab and dtab[days[t + 1] - 1][3] >= 20:
                    Hd, Ld, Cd, _ = dtab[days[t + 1] - 1]
                    pv = (Hd + Ld + Cd) / 3.0
                    s1, r1 = 2 * pv - Hd, 2 * pv - Ld
                    if c[t] > s1 and (days[t + 1], "L") not in done:
                        cands.append((abs(c[t] - s1), 1, s1, (days[t + 1], "L")))
                    if c[t] < r1 and (days[t + 1], "S") not in done:
                        cands.append((abs(c[t] - r1), -1, r1, (days[t + 1], "S")))
                if kind == "F4" and t + 1 < n and hrs[t] >= 3 and days[t + 1] == days[t] and t >= 3 and days[t - 3] == days[t] and vw[t] is not None:
                    if all(c[i] > vw[i] for i in range(t - 3, t + 1)):
                        cands.append((0.0, 1, vw[t], None))
                    elif all(c[i] < vw[i] for i in range(t - 3, t + 1)):
                        cands.append((0.0, -1, vw[t], None))
                if cands and t + 1 < n:
                    _, d, E, tag = min(cands, key=lambda z: z[0])
                    order = (d, E, E - d * A, E + d * 2 * A, A, tag)
    return sorted(out, key=lambda r: (r[1], r[0]))


for sid in ("F2", "F3", "F4", "F5"):
    a = indep(sid)
    b = [tuple(r) for r in MAIN[sid][KEYS + ["R_net"]].values.tolist()]
    b = sorted(b, key=lambda r: (r[1], r[0]))
    same = len(a) == len(b) and all(x[:4] == y[:4] and x[6] == y[6] and abs(x[4] - y[4]) <= 1e-12 * abs(y[4]) and abs(x[5] - y[5]) <= 1e-12 * abs(y[5])
                                    and abs(x[7] - y[7]) < 1e-9 for x, y in zip(a, b))
    say("规则重算 %s" % sid, same, "另写的循环 %d 笔，程序 %d 笔，逐笔比较进出时间、方向、价格、净 R" % (len(a), len(b)))

# ---------- 4. 随机对照重算 ----------
bad, n = 0, 0
for sid in ("F1", "F3", "F4", "F6"):
    tr = MAIN[sid]
    smp = tr.sample(150, random_state=1).sort_index()
    dbg = []
    m, cnt = G.controls(X.SERIES, smp, seed=7, debug=dbg)
    for z in dbg:
        S = X.SERIES[z["sid"]]
        for i in range(len(z["u"])):
            row = smp.loc[z["own"][i]]
            u = int(z["u"][i])
            okw = abs(S.t[u] - S.t[row.e]) <= 30 * 86400000 and abs(u - row.e) > 48 and u >= 1
            if row.lmt:
                Eu = S.c[u - 1] - row.d * row.g_atr * S.atr[u - 1]
                okw &= (S.l[u] <= Eu) if row.d > 0 else (S.h[u] >= Eu)
            x, px, typ = G.run_trade(S, u, int(z["d"][i]), z["F"][i], z["S"][i], z["T"][i], bool(z["lmt"][i]))
            okr = abs(int(z["d"][i]) * (px - z["F"][i]) / z["D"][i] - z["Rg"][i]) < 1e-9 and abs(z["D"][i] / S.atr[u - 1] - row.s_atr) < 1e-9
            n += 1
            bad += int(not (okw and okr))
say("随机对照重算", bad == 0, "抽查 4 个候选各 150 笔交易的 %d 笔对照，不在范围里或 R 不一致的 %d 笔" % (n, bad))

# ---------- 5. 安慰剂 ----------
rng = np.random.default_rng(20261127)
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


for lmt, reps in ((False, 120), (True, 60)):
    ts = np.array([placebo(lmt) for _ in range(reps)])
    say("安慰剂（%s，%d 次，每次 1500 笔）" % ("限价单" if lmt else "市价单", reps), abs(ts.mean()) < 0.3 and 0.75 < ts.std() < 1.3 and (np.abs(ts) >= 2).mean() <= 0.12,
        "超出随机进场的 t：平均 %.2f，标准差 %.2f，|t| ≥ 2 的占 %.0f%%（应该在 5%% 左右）" % (ts.mean(), ts.std(), 100 * (np.abs(ts) >= 2).mean()))

print("全部通过" if ok_all else "有没通过的项")
sys.exit(0 if ok_all else 1)
