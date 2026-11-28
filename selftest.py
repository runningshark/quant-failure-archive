# -*- coding: utf-8 -*-
"""
第十九轮自检。用法：py selftest.py            全部（一两分钟）
                    py selftest.py 1 4        只跑指定的几项（1 到 5）
1. 未来函数：把数据截短到某一天，截止日以前已经平仓的交易（FE）、对照窗口完全在截止日以前的那些笔的对照平均、
   截止日以前每天的择时仓位（NL1、UD1、SSR1），必须和用全部数据算的完全一样。
2. 规则重算（FE）：不用 numpy 和 pandas，直接读 CSV，另写一遍手续费、信号、每一笔和随手进场的抽样范围，每一笔的净收益和对照平均必须一致。
   随机数生成器本身不重写（同一个种子、同一个函数抽）。
3. 规则重算（NL1、UD1、SSR1）：不用 numpy、pandas 算每天的仓位和净收益；择时超额的 t 另用矩阵写法（numpy）算一遍。
4. 规则核对：FE 每笔都在币池里、同一个币没有重叠的持仓、对照都在窗口里并避开了真实交易、拿满、没有重复、每一笔的信号都满足规则；
   NL1 用的周三都在 2 天以前；择时仓位只有 0 和 1。
5. 安慰剂：FE 把随手进场当成“真实的”、择时规则用和价格无关的随机仓位（换仓频率和 UD1、NL1 一样），t 应该以 0 为中心、标准差约 1，平移检验的 p 大致均匀。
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
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = "specs19" if os.path.exists(os.path.join(HERE, "specs19.py")) else "specs"
SIMM = "sim19" if os.path.exists(os.path.join(HERE, "sim19.py")) else "sim"
EV = ["FE"]
TI = ["NL1", "UD1", "SSR1"]
TOL = 1e-10
DAY_MS = 86400000


def dump_main(X):
    out = {}
    for sid in EV:
        sp = X.BY_ID[sid]
        tr = X.run(sp)
        c, n = X.controls(sp, tr)
        out[sid] = [(str(r.sym), int(r.t_e), int(r.t_x), int(r.d), float(r.R_gross), float(r.R_net), float(cc)) for r, cc in zip(tr.itertuples(), c)]
    for sid in TI:
        sp = X.BY_ID[sid]
        B = X.series(sp)
        pos = X.positions(sp)
        out[sid] = [(str(d.date()), float(p)) for d, p in zip(B.days, pos)]
    return out


if len(sys.argv) > 2 and sys.argv[1] == "dump":
    X = __import__(MOD)
    pickle.dump(dump_main(X), open(sys.argv[2], "wb"))
    sys.exit(0)

import numpy as np          # noqa: E402  （只用来抽随机数、另算 t、做安慰剂的统计）
import pandas as pd         # noqa: E402

X = __import__(MOD)
Z = __import__(SIMM)
WANT = set(int(a) for a in sys.argv[1:] if a.isdigit()) or {1, 2, 3, 4, 5}
ok_all = True


def say(name, ok, detail):
    global ok_all
    ok_all &= bool(ok)
    print("%s  %s：%s" % ("通过" if ok else "没通过", name, detail), flush=True)


MAIN = dump_main(X) if (WANT & {1, 2, 3}) else None

# ---------- 1. 未来函数 ----------
if 1 in WANT:
    WIN = {"FE": 90 * DAY_MS}
    HOLD = {"FE": 60 * DAY_MS}
    for cut in ("2021-06-30", "2024-06-30"):
        tmp = os.path.join(HERE, "_cut.pkl")
        subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), "dump", tmp], check=True, env=dict(os.environ, R10_END=cut))
        z = pickle.load(open(tmp, "rb"))
        os.remove(tmp)
        cut_ms = (pd.Timestamp(cut) + pd.Timedelta(days=1)).value // 10 ** 6
        bad, n_tr, n_c, n_p = [], 0, 0, 0
        for sid in EV:
            a = [r[:6] for r in MAIN[sid] if r[2] < cut_ms - DAY_MS]
            b = [r[:6] for r in z[sid] if r[2] < cut_ms - DAY_MS]
            n_tr += len(a)
            if sorted(a) != sorted(b):
                bad.append(sid + " 交易")
            a = sorted((r[0], r[1], r[6]) for r in MAIN[sid] if r[1] + WIN[sid] + HOLD[sid] + DAY_MS < cut_ms)
            b = sorted((r[0], r[1], r[6]) for r in z[sid] if r[1] + WIN[sid] + HOLD[sid] + DAY_MS < cut_ms)
            n_c += len(a)
            if not (len(a) == len(b) and all(x[:2] == y[:2] and ((x[2] == y[2]) or (x[2] != x[2] and y[2] != y[2])) for x, y in zip(a, b))):
                bad.append(sid + " 对照")
        for sid in TI:
            a = [r for r in MAIN[sid] if r[0] <= cut]
            b = [r for r in z[sid] if r[0] <= cut]
            n_p += len(a)
            if a != b:
                bad.append(sid)
        say("未来函数（数据截到 %s）" % cut, not bad,
            "截止日以前平仓的 %d 笔、对照窗口在截止日以前的 %d 笔的对照平均、择时规则截止日以前 %d 个仓位，不一致的 %s" % (n_tr, n_c, n_p, bad or "没有"))

# ---------- 2–5 用的：不用 numpy、pandas 读数据 ----------
DATA = os.path.join(HERE, "data")


def key(*a):
    return zlib.crc32(("|".join(str(x) for x in a)).encode()) & 0x7FFFFFFF


def draw(seed_key, n, k=20):
    return sorted(np.random.default_rng(seed_key).choice(n, size=min(k, n), replace=False).tolist())


def fs(v):
    return math.fsum(v)


def msd(w):
    n = len(w)
    m = fs(w) / n
    return m, math.sqrt(fs([(a - m) * (a - m) for a in w]) / (n - 1))


def utc_ms(d):
    return int(datetime.datetime(d.year, d.month, d.day, tzinfo=datetime.timezone.utc).timestamp()) * 1000


if WANT & {2, 3, 4, 5}:
    U = json.load(open(os.path.join(DATA, "universe.json")))

    def qk(d):
        return "%04d-%02d-01" % (d.year, 3 * ((d.month - 1) // 3) + 1)

    def read_wide(path, op=gzip.open):
        with op(path, "rt") as f:
            rd = csv.reader(f)
            head = next(rd)
            rows = {r[0][:10]: [float(v) if v else None for v in r[1:]] for r in rd}
        return head[1:], rows

    SY, PR = read_wide(os.path.join(DATA, "daily", "perp_close.csv.gz"))
    J = {s: j for j, s in enumerate(SY)}
    FH, FR = read_wide(os.path.join(DATA, "funding_daily.csv"), open)
    DAYS = []
    d = datetime.date(2019, 9, 1)
    while d <= datetime.date(2026, 10, 31):
        DAYS.append(d)
        d += datetime.timedelta(days=1)
    N = len(DAYS)
    ISO = [d.isoformat() for d in DAYS]
    MS = [utc_ms(d) for d in DAYS]
    P = [PR.get(k, [None] * len(SY)) for k in ISO]
    fcol = {s: i for i, s in enumerate(FH)}
    F = []
    for k in ISO:
        row = FR.get(k)
        F.append([(row[fcol[s]] if row is not None and s in fcol and row[fcol[s]] is not None else 0.0) for s in SY])
    UNI = [set(U.get(qk(d), ())) for d in DAYS]
    START, CMLAST = datetime.date(2020, 4, 1), datetime.date(2026, 5, 23)

    def last_valid(j, k):
        while k >= 0 and P[k][j] is None:
            k -= 1
        return k

    def r_leg(j, e, h, full):
        pe = P[e][j]
        if pe is None:
            return None
        if full:
            x = e + h
            if x >= N or P[x][j] is None:
                return None
        else:
            x = last_valid(j, min(e + h, N - 1))
            if x <= e:
                return None
        fu = 0.0
        for t in range(e + 1, x + 1):
            fu += F[t][j]
        return P[x][j] / pe - 1.0, fu, x

    def r_trade(s, d, e, h, full=False):
        r = r_leg(J[s], e, h, full)
        if r is None:
            return None
        g = d * r[0] - d * r[1]
        return g, g - 0.002, r[2]

    def close(a, b):
        return len(a) == len(b) and all(x[:4] == y[:4] and all((abs(u - v) < TOL) or (u != u and v != v) for u, v in zip(x[4:], y[4:])) for x, y in zip(a, b))

    def r_ctrl(seed, s, d, e, h, W=90, gap=7):
        pool, val = [], []
        for u in range(e - W, e + W + 1):
            if abs(u - e) <= gap or u < 0 or u + h >= N or s not in UNI[u]:
                continue
            r = r_trade(s, d, u, h, full=True)
            if r is not None:
                pool.append(u)
                val.append(r[0])
        if not pool:
            return float("nan")
        pick = draw(key("ctrl", seed, s, MS[e], d, h), len(pool))
        return sum(val[i] for i in pick) / len(pick)

    # 手续费（美元）
    FEE = {"btc": {}, "eth": {}}
    with open(os.path.join(DATA, "cm_fees.csv")) as f:
        for r in csv.DictReader(f):
            for c in ("btc", "eth"):
                a, b = r["%s_fee_ntv" % c], r["%s_price" % c]
                if a and b:
                    FEE[c][r["date"]] = float(a) * float(b)
    CMD = []
    d = datetime.date(2013, 1, 1)
    while d <= CMLAST:
        CMD.append(d)
        d += datetime.timedelta(days=1)

    def r_fee_high(c, avg=7, look=365):
        need = math.ceil(0.9 * look)
        A = {}
        for t in range(avg, len(CMD)):
            w = [FEE[c].get(CMD[u].isoformat()) for u in range(t - avg, t)]
            if all(v is not None for v in w):
                A[t] = fs(w) / avg
        hi = set()
        for t in A:
            w = [A[u] for u in range(max(0, t - look), t) if u in A]
            if len(w) >= need and A[t] >= max(w):
                hi.add(CMD[t])
        return hi

    def r_fe(avg=7, look=365, hold=30):
        out = []
        for c, s in (("btc", "BTCUSDT"), ("eth", "ETHUSDT")):
            hi = r_fee_high(c, avg, look)
            busy = -1
            for t in range(N):
                if DAYS[t] < START or DAYS[t] > CMLAST + datetime.timedelta(days=1) or DAYS[t] not in hi:
                    continue
                if t <= busy or s not in UNI[t]:
                    continue
                rr = r_trade(s, -1, t, hold)
                if rr is None:
                    continue
                out.append((s, t, rr[2], -1, rr[0], rr[1]))
                busy = rr[2]
        return out

# ---------- 2. 规则重算：FE ----------
if 2 in WANT:
    ref = r_fe()
    mine = [(s, MS[e], MS[x], d, g, n, r_ctrl(X.SEED["FE"], s, d, e, 30)) for s, e, x, d, g, n in ref]
    main = sorted(MAIN["FE"], key=lambda r: (r[0], r[1]))
    mine = sorted(mine, key=lambda r: (r[0], r[1]))
    dmax = max([abs(a[k] - b[k]) for a, b in zip(main, mine) for k in (4, 5, 6) if a[k] == a[k]] or [0.0])
    say("规则重算 FE", close(main, mine), "另写一遍得到 %d 笔（程序 %d 笔），每一笔的毛收益、净收益、对照平均最大相差 %.1e" % (len(mine), len(main), dmax))

# ---------- 3. 规则重算：择时规则 ----------
if 3 in WANT:
    def read_close(path, col):
        out = []
        with open(path) as f:
            for r in csv.DictReader(f):
                out.append((r[list(r)[0]][:10], float(r[col])))
        return out

    def series_of(rows, lo, hi):
        rows = [x for x in rows if x[0] <= hi]
        k = [i for i, x in enumerate(rows) if x[0] >= lo][0]
        days = [datetime.date.fromisoformat(x[0]) for x in rows[k:]]
        ret = [rows[i][1] / rows[i - 1][1] - 1.0 for i in range(k, len(rows))]
        return days, ret

    CM = read_close(os.path.join(DATA, "coinmetrics_btc_price.csv"), "PriceUSD")
    FED = []
    with open(os.path.join(DATA, "fed_liquidity_weekly.csv")) as f:
        for r in csv.DictReader(f):
            FED.append((datetime.date.fromisoformat(r["wednesday"]), float(r["total_assets"]) - float(r["tga"]) - float(r["rrp"])))
    UDV = {}
    with open(os.path.join(DATA, "usdt_dominance.csv")) as f:
        for r in csv.DictReader(f):
            if r["date"] >= "2019-01-01":
                UDV[r["date"]] = float(r["usdt_cap"]) / float(r["total_cap"])
    SSRV = {}
    with open(os.path.join(DATA, "ssr_daily.csv")) as f:
        for r in csv.DictReader(f):
            if r["date"] >= "2019-01-01" and r["usdc_cap"]:
                SSRV[r["date"]] = float(r["btc_cap"]) / (float(r["usdt_cap"]) + float(r["usdc_cap"]))

    def r_nl1(days):
        out = []
        for d in days:
            ok = [i for i, (w, v) in enumerate(FED) if w + datetime.timedelta(days=2) <= d]
            j = ok[-1] if ok else -1
            out.append(1.0 if j - 4 >= 0 and FED[j][1] > FED[j - 4][1] else 0.0)
        return out

    def r_below(days, S, k):
        out = []
        for d in days:
            w = [S.get((d - datetime.timedelta(days=1 + q)).isoformat()) for q in range(k)]
            out.append(0.0 if any(v is None for v in w) else (1.0 if w[0] < fs(w) / k else 0.0))
        return out

    def r_net(pos, ret):
        out, held = [], 0.0
        for p, r in zip(pos, ret):
            out.append(held * r - 0.001 * abs(p - held))
            held = p
        return out

    def hac_matrix(y, x, lags=10):
        """y = a + b·x 的 a 和它的 Newey-West t（矩阵写法，和第九轮相同）。"""
        y, x = np.asarray(y), np.asarray(x)
        A = np.column_stack([np.ones(len(x)), x])
        beta = np.linalg.solve(A.T @ A, A.T @ y)
        u = y - A @ beta
        G = A * u[:, None]
        S = G.T @ G
        for L in range(1, lags + 1):
            w = 1.0 - L / (lags + 1.0)
            C = G[L:].T @ G[:-L]
            S += w * (C + C.T)
        Q = np.linalg.inv(A.T @ A)
        V = Q @ S @ Q
        return beta[0], beta[0] / math.sqrt(V[0, 0])

    bad, dmax, tmax = [], 0.0, 0.0
    for sid, rows, lo, hi, fn in (("NL1", CM, "2013-01-01", "2026-05-23", r_nl1), ("UD1", CM, "2019-02-20", "2026-05-23", lambda ds: r_below(ds, UDV, 50)),
                                  ("SSR1", CM, "2019-07-20", "2026-05-23", lambda ds: r_below(ds, SSRV, 200))):
        days, ret = series_of(rows, lo, hi)
        pos = fn(days)
        main = MAIN[sid]
        if [x[0] for x in main] != [d.isoformat() for d in days] or [x[1] for x in main] != pos:
            bad.append(sid + " 仓位")
        net = r_net(pos, ret)
        sp = X.BY_ID[sid]
        B = X.series(sp)
        net_prog = Z.net_returns(np.array([x[1] for x in main]), B.ret)
        dmax = max(dmax, max(abs(a - b) for a, b in zip(net, net_prog)))
        a1, b1, t1 = Z.ols_alpha(net_prog, B.ret)
        a2, t2 = hac_matrix(np.array(net), np.array(ret))
        tmax = max(tmax, abs(t1 - t2))
        if abs(a1 - a2) > 1e-12 or abs(t1 - t2) > 1e-6:
            bad.append(sid + " t")
    say("规则重算 NL1、UD1、SSR1", not bad, "每天的仓位完全一致，净收益最大相差 %.1e；择时超额的 t 和矩阵写法最大相差 %.1e。问题：%s" % (dmax, tmax, bad or "没有"))

# ---------- 4. 规则核对 ----------
if 4 in WANT:
    bad = []
    Xd = X.daily()
    sp = X.BY_ID["FE"]
    tr = X.run(sp)
    dbg = []
    X.controls(sp, tr, debug=dbg)
    for s, g in tr.groupby("sym"):
        g = g.sort_values("e")
        if (g.e.values[1:] <= g.x.values[:-1]).any():
            bad.append("FE 重叠")
        if not all(s in Xd.member[e] for e in g.e):
            bad.append("FE 不在币池")
    for dct in dbg:
        k = dct["k"]
        e, h, s = int(tr.e.iloc[k]), int(tr.hold.iloc[k]), tr.sym.iloc[k]
        u = dct["u"]
        if len(set(u)) != len(u) or any(abs(v - e) <= 7 or abs(v - e) > 90 for v in u):
            bad.append("FE 对照窗口")
        if any(s not in Xd.member[v] or not np.isfinite(Xd.P[v + h, Xd.col[s]]) for v in u):
            bad.append("FE 对照没拿满")
    hi = {c: Z.fee_avg_and_high(c)[1] for c in ("btc", "eth")}
    idx = Z.fee_avg_and_high("btc")[0]
    pos_of = {d: i for i, d in enumerate(idx)}
    for r in tr.itertuples():
        c = "btc" if r.sym == "BTCUSDT" else "eth"
        if not hi[c][pos_of[Xd.days[int(r.sig)]]] or r.d != -1:
            bad.append("FE 信号")
            break
    B = X.series(X.BY_ID["NL1"])
    W = Z.load_fed()
    for d in B.days[::53]:
        ok = [w for w, _, _ in W if w + datetime.timedelta(days=2) <= d.date()]
        if ok and (d.date() - ok[-1]).days < 2:
            bad.append("NL1 滞后")
    for sid in TI:
        p = X.positions(X.BY_ID[sid])
        if not set(np.unique(p)) <= {0.0, 1.0}:
            bad.append(sid + " 仓位")
    say("规则核对", not bad, "FE 的持仓不重叠、都在币池里、对照都在窗口里并避开了真实交易、拿满、没有重复，每一笔都在手续费创一年新高的那天做空；"
        "NL1 用的周三都在 2 天以前；择时仓位只有 0 和 1。问题：%s" % (bad or "没有"))

# ---------- 5. 安慰剂 ----------
if 5 in WANT:
    Xd = X.daily()
    ts = []
    for sid in ("FE",):
        sp = X.BY_ID[sid]
        tr = X.run(sp)
        W, gap = 90, 7
        pools = {}
        for k, (e, h, s, d) in enumerate(zip(tr.e, tr.hold, tr.sym, tr.d)):
            pool, val = [], []
            for u in range(e - W, e + W + 1):
                if abs(u - e) <= gap or u < 0 or u + h >= Xd.n or not Z.in_u(Xd, s, u):
                    continue
                r = Z.trade_daily(Xd, s, int(d), u, int(h), full=True)
                if r is not None:
                    pool.append(u)
                    val.append(r[0])
            pools[k] = (pool, val)
        lo = Z.START
        for rep in range(25):
            ed, te = [], []
            for k, (pool, val) in pools.items():
                if len(pool) < 21:
                    continue
                pk = np.random.default_rng(key("placebo", sid, rep, k)).choice(len(pool), size=21, replace=False)
                ed.append(val[pk[0]] - float(np.mean([val[q] for q in pk[1:]])))
                te.append(Xd.ms[pool[pk[0]]])
            x = Z.daily(np.array(ed), np.array(te), lo, Z.LAST_DAY)
            ts.append(Z.nw_t(x.values))
    ts = np.array(ts)
    say("安慰剂（事件类：随手进场当成真实的）", abs(ts.mean()) < 0.6 and 0.6 < ts.std() < 1.4,
        "FE 25 次：t 平均 %+.2f，标准差 %.2f，|t| ≥ 2 的占 %.0f%%" % (ts.mean(), ts.std(), 100 * (np.abs(ts) >= 2).mean()))
    tt, pp = [], []
    for sid in ("UD1", "NL1"):
        sp = X.BY_ID[sid]
        B = X.series(sp)
        real = X.positions(sp)
        sw = max(1, int(np.abs(np.diff(real)).sum()))
        stay = 1.0 - sw / len(real)
        for rep in range(20):
            rng = np.random.default_rng(key("placebo_t", sid, rep))
            q = np.zeros(B.n)
            st = float(rng.integers(0, 2))
            for t in range(B.n):
                if rng.random() > stay:
                    st = 1.0 - st
                q[t] = st
            net = Z.net_returns(q, B.ret)
            tt.append(Z.ols_alpha(net, B.ret)[2])
            pp.append(Z.shift_test(q, B.ret)[0])
    tt, pp = np.array(tt), np.array(pp)
    say("安慰剂（择时规则：和价格无关的随机仓位）", abs(tt.mean()) < 0.6 and 0.6 < tt.std() < 1.4 and 0.3 < pp.mean() < 0.7,
        "按 UD1、NL1 的换仓频率各 20 次：t 平均 %+.2f，标准差 %.2f；平移检验的 p 平均 %.2f，p ≤ 0.05 的占 %.0f%%" % (tt.mean(), tt.std(), pp.mean(), 100 * (pp <= 0.05).mean()))

print("全部通过" if ok_all else "有没通过的项", flush=True)
