# -*- coding: utf-8 -*-
"""
第二十轮自检。用法：py selftest.py            全部（一两分钟）
                    py selftest.py 1 4        只跑指定的几项（1 到 5）
1. 未来函数：把数据截短到某一天，截止日以前已经平仓的交易（OI1）、对照窗口完全在截止日以前的那些笔的对照平均、
   截止日以前每天的择时仓位（MOON1、DOW1、TOM1），必须和用全部数据算的完全一样。
2. 规则重算（OI1）：不用 numpy 和 pandas，直接读 CSV，另写一遍持仓量、信号、每一笔和随手进场的抽样范围，每一笔的净收益和对照平均必须一致。
   随机数生成器本身不重写（同一个种子、同一个函数抽）。
3. 规则重算（MOON1、DOW1、TOM1）：不用 numpy、pandas，另写一遍持有的日子、每天的仓位和净收益；择时超额的 t 另用矩阵写法（numpy）算一遍。
4. 规则核对：OI1 每笔都在币池里、同一个币没有重叠的持仓、对照都在窗口里并避开了真实交易、拿满、没有重复、每一笔的信号都满足规则；
   择时仓位只有 0 和 1；MOON1 持有的正好是新月前后 7 天、DOW1 只有周一、TOM1 只有月末最后一天和 1、2、3 日；随机相位检验的周期首尾相接、完整的周期长度和持有天数都对。
5. 安慰剂：OI1 把随手进场当成“真实的”、择时规则用和价格无关的随机仓位（换仓频率和 DOW1、MOON1 一样，不扣成本），t 应该以 0 为中心、标准差约 1；
   随机相位检验拿一次随机相位当成“真实的”，p 应该大致均匀。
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
MOD = "specs20" if os.path.exists(os.path.join(HERE, "specs20.py")) else "specs"
SIMM = "sim20" if os.path.exists(os.path.join(HERE, "sim20.py")) else "sim"
EV = ["OI1"]
TI = ["MOON1", "DOW1", "TOM1"]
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
    WIN = {"OI1": 90 * DAY_MS}
    HOLD = {"OI1": 7 * DAY_MS}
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

    # 持仓量
    OI = {"BTCUSDT": {}, "ETHUSDT": {}}
    with open(os.path.join(DATA, "oi_daily.csv")) as f:
        for r in csv.DictReader(f):
            if int(r["last_time"][11:13]) >= 23 and float(r["oi"]) > 0:
                OI[r["sym"]][r["date"]] = float(r["oi"])

    def r_sig(s, t, th=0.08):
        j = J[s]
        if t < 1:
            return False
        a, b = OI[s].get(ISO[t]), OI[s].get(ISO[t - 1])
        if a is None or b is None or P[t][j] is None or P[t - 1][j] is None:
            return False
        return a / b - 1.0 <= -th and P[t][j] < P[t - 1][j]

    def r_oi1(th=0.08, hold=7):
        out = []
        for s in ("BTCUSDT", "ETHUSDT"):
            busy = -1
            for t in range(1, N):
                if not r_sig(s, t, th):
                    continue
                if t + hold > N - 1 or t <= busy or s not in UNI[t]:
                    continue
                rr = r_trade(s, 1, t, hold)
                if rr is None:
                    continue
                out.append((s, t, rr[2], 1, rr[0], rr[1]))
                busy = rr[2]
        return out

# ---------- 2. 规则重算：OI1 ----------
if 2 in WANT:
    ref = r_oi1()
    mine = [(s, MS[e], MS[x], d, g, n, r_ctrl(X.SEED["OI1"], s, d, e, 7)) for s, e, x, d, g, n in ref]
    main = sorted(MAIN["OI1"], key=lambda r: (r[0], r[1]))
    mine = sorted(mine, key=lambda r: (r[0], r[1]))
    dmax = max([abs(a[k] - b[k]) for a, b in zip(main, mine) for k in (4, 5, 6) if a[k] == a[k]] or [0.0])
    say("规则重算 OI1", close(main, mine), "另写一遍得到 %d 笔（程序 %d 笔），每一笔的毛收益、净收益、对照平均最大相差 %.1e" % (len(mine), len(main), dmax))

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
    NM = []
    with open(os.path.join(DATA, "moon_phases.csv")) as f:
        for r in csv.DictReader(f):
            if r["phase"] == "new":
                NM.append(datetime.date.fromisoformat(r["utc"][:10]))

    def r_held(sid, d):
        if sid == "MOON1":
            return any(abs((d - c).days) <= 7 for c in NM)
        if sid == "DOW1":
            return d.weekday() == 0
        nxt = d + datetime.timedelta(days=1)
        return nxt.day == 1 or d.day in (1, 2, 3)

    def r_pos(sid, days):
        return [1.0 if r_held(sid, d + datetime.timedelta(days=1)) else 0.0 for d in days]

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
    for sid in TI:
        days, ret = series_of(CM, "2013-01-01", "2026-05-23")
        pos = r_pos(sid, days)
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
    say("规则重算 MOON1、DOW1、TOM1", not bad, "每天的仓位完全一致，净收益最大相差 %.1e；择时超额的 t 和矩阵写法最大相差 %.1e。问题：%s" % (dmax, tmax, bad or "没有"))

# ---------- 4. 规则核对 ----------
if 4 in WANT:
    bad = []
    Xd = X.daily()
    sp = X.BY_ID["OI1"]
    tr = X.run(sp)
    dbg = []
    X.controls(sp, tr, debug=dbg)
    for s, g in tr.groupby("sym"):
        g = g.sort_values("e")
        if (g.e.values[1:] <= g.x.values[:-1]).any():
            bad.append("OI1 重叠")
        if not all(s in Xd.member[e] for e in g.e):
            bad.append("OI1 不在币池")
    for dct in dbg:
        k = dct["k"]
        e, h, s = int(tr.e.iloc[k]), int(tr.hold.iloc[k]), tr.sym.iloc[k]
        u = dct["u"]
        if len(set(u)) != len(u) or any(abs(v - e) <= 7 or abs(v - e) > 90 for v in u):
            bad.append("OI1 对照窗口")
        if any(s not in Xd.member[v] or not np.isfinite(Xd.P[v + h, Xd.col[s]]) for v in u):
            bad.append("OI1 对照没拿满")
    O = Z.load_oi(Xd)
    for r in tr.itertuples():
        t, j = int(r.sig), Xd.col[r.sym]
        if not (O[r.sym][t] / O[r.sym][t - 1] - 1.0 <= -0.08 and Xd.P[t, j] < Xd.P[t - 1, j]) or r.d != 1 or int(r.e) != t or int(r.x) != t + 7:
            bad.append("OI1 信号")
            break
    for sid in TI:
        sp = X.BY_ID[sid]
        B = X.series(sp)
        p = X.positions(sp)
        if not set(np.unique(p)) <= {0.0, 1.0}:
            bad.append(sid + " 仓位")
        nm, _ = Z.moon_days()
        for t, d in enumerate(B.days):
            nd = d.date() + datetime.timedelta(days=1)
            want = {"MOON1": any(abs((nd - c).days) <= 7 for c in nm), "DOW1": nd.weekday() == 0,
                    "TOM1": (nd + datetime.timedelta(days=1)).day == 1 or nd.day in (1, 2, 3)}[sid]
            if bool(p[t]) != want:
                bad.append(sid + " 日历")
                break
        days_ext = [d.date() for d in B.days] + [B.days[-1].date() + datetime.timedelta(days=1)]
        cyc = Z.cycles(sp["kind"], days_ext)
        if [c[0] for c in cyc] != sorted(c[0] for c in cyc) or sum(c[1] for c in cyc) != len(days_ext) or any(
                cyc[i][0] + cyc[i][1] != cyc[i + 1][0] for i in range(len(cyc) - 1)):
            bad.append(sid + " 周期没有首尾相接")
        H = X.held(sp, B)
        h = [1 if d in H else 0 for d in days_ext]
        need = {"MOON1": 15, "DOW1": 1, "TOM1": 4}[sid]
        for i, L, ok in cyc:
            if ok and (sum(h[i:i + L]) != need or h[i] != 1):
                bad.append(sid + " 周期里持有的天数")
                break
            if ok and sp["kind"] == "dow" and L != 7:
                bad.append(sid + " 周期长度")
                break
    say("规则核对", not bad, "OI1 的持仓不重叠、都在币池里、对照都在窗口里并避开了真实交易、拿满、没有重复，每一笔的持仓量和价格都满足信号、拿满 7 天；"
        "择时仓位只有 0 和 1，持有的日子和日历一致；随机相位检验的周期首尾相接，完整的周期里持有的天数对。问题：%s" % (bad or "没有"))

# ---------- 5. 安慰剂 ----------
if 5 in WANT:
    Xd = X.daily()
    ts = []
    for sid in ("OI1",):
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
        lo = X.OI_START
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
        "OI1 25 次：t 平均 %+.2f，标准差 %.2f，|t| ≥ 2 的占 %.0f%%" % (ts.mean(), ts.std(), 100 * (np.abs(ts) >= 2).mean()))
    tt = []
    for sid in ("DOW1", "MOON1"):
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
            net = Z.net_returns(q, B.ret, 0.0)       # 不扣成本：看统计量本身；DOW1 这样一周换两次仓的随机仓位，扣成本一年要亏约 10%
            tt.append(Z.ols_alpha(net, B.ret)[2])
    tt = np.array(tt)
    say("安慰剂（择时规则：和价格无关的随机仓位，不扣成本）", abs(tt.mean()) < 0.6 and 0.6 < tt.std() < 1.4,
        "按 DOW1、MOON1 的换仓频率各 20 次：t 平均 %+.2f，标准差 %.2f，|t| ≥ 2 的占 %.0f%%" % (tt.mean(), tt.std(), 100 * (np.abs(tt) >= 2).mean()))
    pp = []
    for sid in TI:
        sp = X.BY_ID[sid]
        B = X.series(sp)
        H = X.held(sp, B)
        days_ext = [d.date() for d in B.days] + [B.days[-1].date() + datetime.timedelta(days=1)]
        h = np.array([1.0 if d in H else 0.0 for d in days_ext])
        cyc = Z.cycles(sp["kind"], days_ext)
        for rep in range(20):
            rng = np.random.default_rng(key("placebo_phase", sid, rep))
            hh = h.copy()
            for i, L, ok in cyc:
                if ok:
                    hh[i:i + L] = np.roll(h[i:i + L], int(rng.integers(0, L)))
            fake = {d for d, v in zip(days_ext, hh) if v}
            pp.append(Z.phase_test(B, sp["kind"], fake, key("placebo_seed", sid, rep), n_perm=199)[0])
    pp = np.array(pp)
    say("安慰剂（随机相位检验：一次随机相位当成真实的）", 0.35 < pp.mean() < 0.65 and (pp <= 0.05).mean() < 0.15,
        "MOON1、DOW1、TOM1 各 20 次（每次 199 个随机相位）：p 平均 %.2f，p ≤ 0.05 的占 %.0f%%，p ≤ 0.10 的占 %.0f%%" % (pp.mean(), 100 * (pp <= 0.05).mean(), 100 * (pp <= 0.10).mean()))

print("全部通过" if ok_all else "有没通过的项", flush=True)
