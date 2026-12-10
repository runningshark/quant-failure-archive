# -*- coding: utf-8 -*-
"""
第十八轮自检。用法：py selftest.py            全部（几分钟）
                    py selftest.py 1 4        只跑指定的几项（1 到 5）
1. 未来函数：把数据截短到某一天，截止日以前已经平仓的交易（B1、OB2、FS1）、对照窗口完全在截止日以前的那些笔的对照平均、
   截止日以前每天的择时仓位（M4、OB1、CNY），必须和用全部数据算的完全一样。
2. 规则重算（B1、OB2、FS1）：不用 numpy 和 pandas，直接读 CSV，另写一遍规则和随手进场的抽样范围，每一笔的净收益和对照平均必须一致。
   随机数生成器本身不重写（同一个种子、同一个函数抽）。
3. 规则重算（M4、OB1、CNY）：不用 numpy、pandas 算每天的仓位和净收益；择时超额的 t 另用矩阵写法（numpy）算一遍。
4. 规则核对：每笔都在币池里、同一个币没有重叠的持仓；对照都在窗口里、避开了真实交易、拿满、没有重复；B1、OB2、FS1 每一笔的信号都满足规则；
   FS1 每笔都在结算前 1 小时进场、结算后 1 小时平仓；M4 用的 M2 都在 70 天以前；CNY 每年空仓的正好是春节前 14 天；择时仓位只有 0 和 1。
5. 安慰剂：事件类把随手进场当成“真实的”、择时规则用和价格无关的随机仓位（换仓频率和 OB1、M4 一样），t 应该以 0 为中心、标准差约 1，平移检验的 p 大致均匀。
"""
import bisect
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
MOD = "specs18" if os.path.exists(os.path.join(HERE, "specs18.py")) else "specs"
SIMM = "sim18" if os.path.exists(os.path.join(HERE, "sim18.py")) else "sim"
EV = ["B1", "OB2", "FS1"]
TI = ["M4", "OB1", "CNY"]
TOL = 1e-10
DAY_MS = 86400000
H1 = 3600000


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
    WIN = {"B1": 90 * DAY_MS, "OB2": 30 * DAY_MS, "FS1": 30 * DAY_MS}
    HOLD = {"B1": 60 * DAY_MS, "OB2": 7 * DAY_MS, "FS1": 3 * H1}
    for cut in ("2023-09-30", "2025-03-31"):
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
    IDX = {k: i for i, k in enumerate(ISO)}
    MS = [utc_ms(d) for d in DAYS]
    P = [PR.get(k, [None] * len(SY)) for k in ISO]
    fcol = {s: i for i, s in enumerate(FH)}
    F = []
    for k in ISO:
        row = FR.get(k)
        F.append([(row[fcol[s]] if row is not None and s in fcol and row[fcol[s]] is not None else 0.0) for s in SY])
    UNI = [set(U.get(qk(d), ())) for d in DAYS]
    START, LAST = datetime.date(2020, 4, 1), datetime.date(2026, 10, 31)
    OB0 = datetime.date(2023, 1, 1)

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

    def r_ret(j, t):
        a, b = P[t - 1][j], P[t][j]
        return b / a - 1.0 if t >= 1 and a is not None and b is not None else None

    def close(a, b):
        return len(a) == len(b) and all(x[:4] == y[:4] and all((abs(u - v) < TOL) or (u != u and v != v) for u, v in zip(x[4:], y[4:])) for x, y in zip(a, b))

    def r_ctrl(seed, s, d, e, h, W=30, gap=3):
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

    # B1
    def r_ema():
        E = [None] * N
        e = None
        for t in range(N):
            r = [r_ret(J[s], t) for s in sorted(UNI[t]) if s in J]
            r = [v for v in r if v is not None]
            a = sum(1 for v in r if v > 0)
            b = sum(1 for v in r if v < 0)
            if a + b > 0:
                v = a / (a + b)
                e = v if e is None else e + (2.0 / 11.0) * (v - e)
            E[t] = e
        return E

    def r_b1(lo=0.40, hi=0.615, win=10, hold=30):
        E = r_ema()
        out = []
        busy = -1
        for t in range(win, N):
            if DAYS[t] < START or E[t] is None or not E[t] > hi:
                continue
            w = [v for v in E[t - win:t] if v is not None]
            if not w or not min(w) < lo or t <= busy or "BTCUSDT" not in UNI[t]:
                continue
            rr = r_trade("BTCUSDT", 1, t, hold)
            if rr is None:
                continue
            out.append(("BTCUSDT", t, rr[2], 1, rr[0], rr[1]))
            busy = rr[2]
        return out

    # 订单簿
    BOOK = {}
    with open(os.path.join(DATA, "bookdepth_daily.csv")) as f:
        for r in csv.DictReader(f):
            if int(r["n_snap"]) < 1000:
                continue
            for lv in (1, 2, 5):
                b, a = float(r["b%d" % lv]), float(r["a%d" % lv])
                if b + a > 0:
                    BOOK[(r["sym"], lv, r["date"])] = (b - a) / (b + a)

    def r_ob2(thr=2.0, hold=3):
        out = []
        for s in ("BTCUSDT", "ETHUSDT"):
            busy = -1
            for t in range(30, N):
                if DAYS[t] < OB0:
                    continue
                v = BOOK.get((s, 1, ISO[t]))
                if v is None:
                    continue
                w = [BOOK[(s, 1, ISO[u])] for u in range(t - 30, t) if (s, 1, ISO[u]) in BOOK]
                if len(w) < 20:
                    continue
                m, sd = msd(w)
                if not sd > 0:
                    continue
                zz = (v - m) / sd
                d = 1 if zz >= thr else (-1 if zz <= -thr else 0)
                if d == 0 or t <= busy or s not in UNI[t]:
                    continue
                rr = r_trade(s, d, t, hold)
                if rr is None:
                    continue
                out.append((s, t, rr[2], d, rr[0], rr[1]))
                busy = rr[2]
        return out

    # FS1
    HO, HC, HT = {}, {}, {}
    for fn in sorted(os.listdir(os.path.join(DATA, "h1"))):
        s = fn.split(".")[0]
        o, c, ts = {}, {}, []
        with gzip.open(os.path.join(DATA, "h1", fn), "rt") as f:
            rd = csv.reader(f)
            next(rd)
            for r in rd:
                t = int(r[0])
                o[t], c[t] = float(r[1]), float(r[4])
                ts.append(t)
        HO[s], HC[s], HT[s] = o, c, ts
    FE = {}
    with gzip.open(os.path.join(DATA, "funding_events.csv.gz"), "rt") as f:
        rd = csv.reader(f)
        next(rd)
        for r in rd:
            FE.setdefault(r[0], []).append((int(r[1]) // H1 * H1, float(r[3])))
    for s in FE:
        FE[s].sort()

    def day_of_ms(t):
        return datetime.datetime.fromtimestamp(t / 1000.0, datetime.timezone.utc).date()

    def h_uni(s, t):
        return s in U.get(qk(day_of_ms(t)), ())

    def r_fs1(thr=0.0005):
        out = []
        lo_ms, hi_ms = utc_ms(START), utc_ms(LAST) + DAY_MS
        for s in sorted(FE):
            if s not in HO:
                continue
            busy = -1
            ev = FE[s]
            for k in range(1, len(ev)):
                T, r = ev[k]
                if ev[k - 1][1] < thr or not (lo_ms <= T < hi_ms) or not h_uni(s, T):
                    continue
                te, tx = T - H1, T
                if te <= busy or te not in HO[s] or tx not in HC[s] or tx + H1 > hi_ms:
                    continue
                px = HC[s][tx] / HO[s][te] - 1.0
                g = -px + r
                out.append((s, te, tx + H1, -1, g, g - 0.002, -px))
                busy = tx
        return out

    def r_ctrl_fs(seed, s, te, nb=2):
        ts = HT[s]
        a, b = bisect.bisect_left(ts, te - 30 * DAY_MS), bisect.bisect_right(ts, te + 30 * DAY_MS)
        pool, val = [], []
        for u in ts[a:b]:
            if abs(u - te) <= 48 * H1 or not h_uni(s, u):
                continue
            tx = u + (nb - 1) * H1
            if u in HO[s] and tx in HC[s]:
                pool.append(u)
                val.append(-(HC[s][tx] / HO[s][u] - 1.0))
        if not pool:
            return float("nan")
        pick = draw(key("ctrlfs", seed, s, te, nb), len(pool))
        return sum(val[i] for i in pick) / len(pick)

# ---------- 2. 规则重算：B1、OB2、FS1 ----------
if 2 in WANT:
    for sid, fn, h, W, gap in (("B1", r_b1, 30, 90, 7), ("OB2", r_ob2, 3, 30, 3)):
        ref = fn()
        mine = [(s, MS[e], MS[x], d, g, n, r_ctrl(X.SEED[sid], s, d, e, h, W, gap)) for s, e, x, d, g, n in ref]
        main = sorted(MAIN[sid], key=lambda r: (r[0], r[1]))
        mine = sorted(mine, key=lambda r: (r[0], r[1]))
        dmax = max([abs(a[k] - b[k]) for a, b in zip(main, mine) for k in (4, 5, 6) if a[k] == a[k]] or [0.0])
        say("规则重算 %s" % sid, close(main, mine), "另写一遍得到 %d 笔（程序 %d 笔），每一笔的毛收益、净收益、对照平均最大相差 %.1e" % (len(mine), len(main), dmax))
    ref = r_fs1()
    mine = [(s, te, tx, d, g, n, r_ctrl_fs(X.SEED["FS1"], s, te)) for s, te, tx, d, g, n, px in ref]
    main = sorted(MAIN["FS1"], key=lambda r: (r[0], r[1]))
    mine = sorted(mine, key=lambda r: (r[0], r[1]))
    dmax = max([abs(a[k] - b[k]) for a, b in zip(main, mine) for k in (4, 5, 6) if a[k] == a[k]] or [0.0])
    say("规则重算 FS1", close(main, mine), "另写一遍得到 %d 笔（程序 %d 笔），每一笔的毛收益、净收益、对照平均（只比价格）最大相差 %.1e" % (len(mine), len(main), dmax))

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
    SP = read_close(os.path.join(DATA, "btc_spot_daily.csv"), "close")
    M2 = []
    with open(os.path.join(DATA, "m2_monthly.csv")) as f:
        for r in csv.DictReader(f):
            M2.append((datetime.date.fromisoformat(r["month_end"]), float(r["m2"])))
    CNYS = [datetime.date.fromisoformat(x) for x in open(os.path.join(DATA, "cny_dates.csv")).read().split()[1:]]

    def r_m4(days, lag=70, back=3):
        out = []
        for d in days:
            ok = [i for i, (e, v) in enumerate(M2) if e + datetime.timedelta(days=lag) <= d]
            j = ok[-1] if ok else -1
            out.append(1.0 if j - back >= 0 and M2[j][1] > M2[j - back][1] else 0.0)
        return out

    def r_ob1(days):
        out, cur = [], 0.0
        for d in days:
            v = BOOK.get(("BTCUSDT", 1, d.isoformat()))
            if v is not None:
                cur = 1.0 if v > 0 else 0.0
            out.append(cur)
        return out

    def r_cny(days):
        out = []
        for d in days:
            x = d + datetime.timedelta(days=1)
            out.append(0.0 if any(c - datetime.timedelta(days=14) <= x <= c - datetime.timedelta(days=1) for c in CNYS) else 1.0)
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
    for sid, rows, lo, hi, fn in (("M4", CM, "2013-01-01", "2026-05-23", r_m4), ("OB1", SP, "2023-01-01", "2026-10-31", r_ob1), ("CNY", CM, "2013-01-01", "2026-05-23", r_cny)):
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
    say("规则重算 M4、OB1、CNY", not bad, "每天的仓位完全一致，净收益最大相差 %.1e；择时超额的 t 和矩阵写法最大相差 %.1e。问题：%s" % (dmax, tmax, bad or "没有"))

# ---------- 4. 规则核对 ----------
if 4 in WANT:
    bad = []
    Xd = X.daily()
    for sid in ("B1", "OB2"):
        sp = X.BY_ID[sid]
        tr = X.run(sp)
        dbg = []
        X.controls(sp, tr, debug=dbg)
        W, gap = (90, 7) if sid == "B1" else (30, 3)
        for s, g in tr.groupby("sym"):
            g = g.sort_values("e")
            if (g.e.values[1:] <= g.x.values[:-1]).any():
                bad.append(sid + " 重叠")
            if not all(s in Xd.member[e] for e in g.e):
                bad.append(sid + " 不在币池")
        for dct in dbg:
            k = dct["k"]
            e, h, s = int(tr.e.iloc[k]), int(tr.hold.iloc[k]), tr.sym.iloc[k]
            u = dct["u"]
            if len(set(u)) != len(u) or any(abs(v - e) <= gap or abs(v - e) > W for v in u):
                bad.append(sid + " 对照窗口")
            if any(s not in Xd.member[v] or not np.isfinite(Xd.P[v + h, Xd.col[s]]) for v in u):
                bad.append(sid + " 对照没拿满")
        if sid == "B1":
            E = Z.breadth_ema(Xd)
            if not all(E[t] > 0.615 and min(Z.finite(E[t - 10:t])) < 0.40 for t in tr.sig):
                bad.append("B1 信号")
        else:
            BK = Z.book_daily(Xd)
            for r in tr.itertuples():
                I = BK[r.sym][1]
                t = int(r.sig)
                m, sd = Z.mean_sd(Z.finite(I[t - 30:t]))
                zz = (I[t] - m) / sd
                if not ((r.d > 0 and zz >= 2) or (r.d < 0 and zz <= -2)):
                    bad.append("OB2 信号")
                    break
    H = X.hourly()
    tr = X.run(X.BY_ID["FS1"])
    dbg = []
    X.controls(X.BY_ID["FS1"], tr, debug=dbg)
    prev = {}
    for s, ev in H.fund.items():
        for k in range(1, len(ev)):
            prev[(s, ev[k][0])] = ev[k - 1][1]
    for r in tr.itertuples():
        if int(r.t_e) != int(r.T) - H1 or int(r.t_x) != int(r.T) + H1 or prev.get((r.sym, int(r.T)), -1) < 0.0005 or not Z.h_in_u(H, r.sym, int(r.T)):
            bad.append("FS1 进出场")
            break
    for s, g in tr.groupby("sym"):
        g = g.sort_values("t_e")
        if (g.t_e.values[1:] < g.t_x.values[:-1]).any():
            bad.append("FS1 重叠")
    for dct in dbg:
        te = int(tr.t_e.iloc[dct["k"]])
        if len(set(dct["u"])) != len(dct["u"]) or any(abs(v - te) <= 48 * H1 or abs(v - te) > 30 * DAY_MS for v in dct["u"]):
            bad.append("FS1 对照窗口")
            break
    B = X.series(X.BY_ID["M4"])
    pos = X.positions(X.BY_ID["M4"])
    ends, vals = Z.load_m2()
    for d, p in zip(B.days[::97], pos[::97]):
        ok = [i for i, e in enumerate(ends) if e + datetime.timedelta(days=70) <= d.date()]
        if ok and (d.date() - ends[ok[-1]]).days < 70:
            bad.append("M4 滞后")
    q = X.positions(X.BY_ID["CNY"])
    Bc = X.series(X.BY_ID["CNY"])
    out_days = [Bc.days[i].date() + datetime.timedelta(days=1) for i in range(Bc.n) if q[i] == 0]
    for c in Z.load_cny():
        w = [x for x in out_days if c - datetime.timedelta(days=30) <= x <= c + datetime.timedelta(days=30)]
        if w != [c - datetime.timedelta(days=k) for k in range(14, 0, -1)] and c > datetime.date(2013, 1, 15):
            bad.append("CNY 区间 %s" % c)
    for sid in TI:
        p = X.positions(X.BY_ID[sid])
        if not set(np.unique(p)) <= {0.0, 1.0}:
            bad.append(sid + " 仓位")
    say("规则核对", not bad, "事件类的持仓不重叠、都在币池里、对照都在窗口里并避开了真实交易、拿满、没有重复；B1、OB2、FS1 每一笔的信号都满足规则；"
        "FS1 每笔在结算前 1 小时进场、结算后 1 小时平仓；M4 用的 M2 都在 70 天以前；CNY 每年空仓的正好是春节前 14 天；择时仓位只有 0 和 1。问题：%s" % (bad or "没有"))

# ---------- 5. 安慰剂 ----------
if 5 in WANT:
    Xd = X.daily()
    ts = []
    for sid in ("B1", "OB2"):
        sp = X.BY_ID[sid]
        tr = X.run(sp)
        W, gap = (90, 7) if sid == "B1" else (30, 3)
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
        lo = Z.START if sid == "B1" else Z.OB_START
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
        "B1、OB2 各 25 次：t 平均 %+.2f，标准差 %.2f，|t| ≥ 2 的占 %.0f%%" % (ts.mean(), ts.std(), 100 * (np.abs(ts) >= 2).mean()))
    tt, pp = [], []
    for sid in ("OB1", "M4"):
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
        "按 OB1、M4 的换仓频率各 20 次：t 平均 %+.2f，标准差 %.2f；平移检验的 p 平均 %.2f，p ≤ 0.05 的占 %.0f%%" % (tt.mean(), tt.std(), pp.mean(), 100 * (pp <= 0.05).mean()))

print("全部通过" if ok_all else "有没通过的项", flush=True)
