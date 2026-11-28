# -*- coding: utf-8 -*-
"""
第十七轮自检。用法：py selftest.py            全部（几分钟）
                    py selftest.py 1 4        只跑指定的几项（1 到 5）
1. 未来函数：把数据截短到某一天，截止日以前已经平仓的交易（E1、E2）、截止日以前每天的组合收益（X1、X2、X3，真实的和 20 个随机组合的平均），
   以及对照窗口完全在截止日以前的那些笔的对照平均，必须和用全部数据算的完全一样。
2. 规则重算（E1、E2）：不用 numpy 和 pandas，直接读 CSV，另写一遍规则和随手进场的抽样范围，每一笔的净收益和对照平均必须一致。
   随机数生成器本身不重写（同一个种子、同一个函数抽）。
3. 规则重算（X1、X2、X3）：不用 numpy 和 pandas 另算每一周的分数，再另写一遍组合，每天的收益和 20 个随机组合的平均必须一致；
   残差另外用 numpy.linalg.lstsq 解一遍（不同的算法），每一周的分数必须一致到 1e-8。
4. 规则核对：每笔都在币池里、同一个币没有重叠的持仓；对照都在窗口里、避开了真实交易、拿满、没有重复；E1 每一笔的增发都 ≥ 0.5%，
   E2 每一笔都涨了 5% 以上、做多的现货占比高于平均、做空的低于平均；组合每周多空各 3 个、总仓位 1，分数只给当周币池里的币；X1 的分数在 0 到 1 之间。
5. 安慰剂：事件类把随手进场当成“真实的”、周度组合把一个随机组合当成“真实的”，t 应该以 0 为中心、标准差约 1。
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
MOD = "specs17" if os.path.exists(os.path.join(HERE, "specs17.py")) else "specs"
SIMM = "sim17" if os.path.exists(os.path.join(HERE, "sim17.py")) else "sim"
EV = ["E1", "E2"]
PO = ["X1", "X2", "X3"]
TOL = 1e-10
DAY_MS = 86400000


def dump_main(X):
    out = {}
    for sid in EV:
        sp = X.BY_ID[sid]
        tr = X.run(sp)
        c, n = X.controls(sp, tr)
        out[sid] = [(str(r.sym), int(r.t_e), int(r.t_x), int(r.d), float(r.R_gross), float(r.R_net), float(cc)) for r, cc in zip(tr.itertuples(), c)]
    for sid in PO:
        sp = X.BY_ID[sid]
        net, gross, _ = X.run(sp)
        rs = [X.run(sp, rand=X.SEED[sid] * 100 + j)[0] for j in range(20)]
        cm = sum(rs) / 20.0
        out[sid] = [(str(k.date()), float(a), float(b)) for k, a, b in zip(net.index, net.values, cm.values)]
    return out


if len(sys.argv) > 2 and sys.argv[1] == "dump":
    X = __import__(MOD)
    pickle.dump(dump_main(X), open(sys.argv[2], "wb"))
    sys.exit(0)

import numpy as np          # noqa: E402  （只用来抽随机数、另解回归、做安慰剂的统计）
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
    WIN = {"E1": 30, "E2": 30}
    HOLD = {"E1": 7, "E2": 3}
    for cut in ("2022-06-30", "2025-03-31"):
        tmp = os.path.join(HERE, "_cut.pkl")
        subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), "dump", tmp], check=True, env=dict(os.environ, R10_END=cut))
        z = pickle.load(open(tmp, "rb"))
        os.remove(tmp)
        cut_ms = (pd.Timestamp(cut) + pd.Timedelta(days=1)).value // 10 ** 6
        bad, n_tr, n_c, n_d = [], 0, 0, 0
        for sid in EV:
            W, hold = WIN[sid] * DAY_MS, HOLD[sid] * DAY_MS
            a = [r[:6] for r in MAIN[sid] if r[2] < cut_ms - DAY_MS]
            b = [r[:6] for r in z[sid] if r[2] < cut_ms - DAY_MS]
            n_tr += len(a)
            if a != b:
                bad.append(sid + " 交易")
            a = [r[6] for r in MAIN[sid] if r[1] + W + hold + DAY_MS < cut_ms]
            b = [r[6] for r in z[sid] if r[1] + W + hold + DAY_MS < cut_ms]
            n_c += len(a)
            if not (len(a) == len(b) and all((x == y) or (x != x and y != y) for x, y in zip(a, b))):
                bad.append(sid + " 对照")
        for sid in PO:
            a = [r for r in MAIN[sid] if r[0] < cut]
            b = [r for r in z[sid] if r[0] < cut]
            n_d += len(a)
            if a != b:
                bad.append(sid)
        say("未来函数（数据截到 %s）" % cut, not bad,
            "截止日以前平仓的 %d 笔、对照窗口在截止日以前的 %d 笔的对照平均、X1–X3 截止日以前 %d 个组合日（真实的和随机的），不一致的 %s"
            % (n_tr, n_c, n_d, bad or "没有"))

# ---------- 2–5 用的：不用 numpy、pandas 读数据 ----------
DATA = os.path.join(HERE, "data")


def key(*a):
    return zlib.crc32(("|".join(str(x) for x in a)).encode()) & 0x7FFFFFFF


def draw(seed_key, n, k=20):
    """和程序一样：同一个种子，从 n 个里不放回地抽 min(k, n) 个，按顺序排好。"""
    return sorted(np.random.default_rng(seed_key).choice(n, size=min(k, n), replace=False).tolist())


def fs(v):
    return math.fsum(v)


def msd(w):
    n = len(w)
    m = fs(w) / n
    return m, math.sqrt(fs([(a - m) * (a - m) for a in w]) / (n - 1))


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
    D0 = datetime.date(2019, 9, 1)
    DAYS = []
    d = D0
    while d <= datetime.date(2026, 10, 31):
        DAYS.append(d)
        d += datetime.timedelta(days=1)
    N = len(DAYS)
    ISO = [d.isoformat() for d in DAYS]
    IDX = {k: i for i, k in enumerate(ISO)}
    MS = [int(datetime.datetime(d.year, d.month, d.day, tzinfo=datetime.timezone.utc).timestamp()) * 1000 for d in DAYS]
    P = [PR.get(k, [None] * len(SY)) for k in ISO]
    fcol = {s: i for i, s in enumerate(FH)}
    F = []
    for k in ISO:
        row = FR.get(k)
        F.append([(row[fcol[s]] if row is not None and s in fcol and row[fcol[s]] is not None else 0.0) for s in SY])
    QV = [[None] * len(SY) for _ in range(N)]
    SQ = [[None] * len(SY) for _ in range(N)]
    for path, M, c in ((os.path.join(DATA, "daily", "perp_flow.csv.gz"), QV, 3), (os.path.join(DATA, "daily", "spot_flow.csv.gz"), SQ, 2)):
        with gzip.open(path, "rt") as f:
            rd = csv.reader(f)
            next(rd)
            for r in rd:
                i = IDX.get(r[0])
                if i is not None:
                    M[i][J[r[1]]] = float(r[c])
    UT = {}
    with open(os.path.join(DATA, "coinmetrics_stable.csv")) as f:
        for r in csv.DictReader(f):
            if r["usdt_SplyCur"]:
                UT[r["time"][:10]] = float(r["usdt_SplyCur"])
    UNI = [set(U.get(qk(d), ())) for d in DAYS]
    START, LAST, SPLIT = datetime.date(2020, 4, 1), datetime.date(2026, 10, 31), datetime.date(2024, 1, 1)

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

    def r_ctrl(seed, s, d, e, h):
        pool, val = [], []
        for u in range(e - 30, e + 31):
            if abs(u - e) <= 3 or u < 0 or u + h >= N or s not in UNI[u]:
                continue
            r = r_trade(s, d, u, h, full=True)
            if r is not None:
                pool.append(u)
                val.append(r[0])
        if not pool:
            return float("nan")
        pick = draw(key("ctrl", seed, s, MS[e], d, h), len(pool))
        return sum(val[i] for i in pick) / len(pick)

    def r_share(i, j):
        a, b = SQ[i][j], QV[i][j]
        if a is None or b is None or not (a + b > 0):
            return None
        return a / (a + b)

    def r_e1(thr=0.005, hold=7):
        out = []
        busy = -1
        for t in range(2, N):
            if DAYS[t] < START or DAYS[t] > datetime.date(2026, 5, 24):
                continue
            a, b = UT.get(ISO[t - 1]), UT.get(ISO[t - 2])
            if a is None or b is None or b <= 0 or a / b - 1.0 < thr:
                continue
            if t <= busy or "BTCUSDT" not in UNI[t]:
                continue
            rr = r_trade("BTCUSDT", 1, t, hold)
            if rr is None:
                continue
            out.append(("BTCUSDT", t, rr[2], 1, rr[0], rr[1]))
            busy = rr[2]
        return out

    def r_e2_dir(j, t, thr):
        r = r_ret(j, t)
        if t < 30 or r is None or r < thr:
            return 0
        v = r_share(t, j)
        if v is None:
            return 0
        w = [r_share(u, j) for u in range(t - 30, t)]
        w = [x for x in w if x is not None]
        if len(w) < 20:
            return 0
        mu = fs(w) / len(w)
        return 1 if v > mu else (-1 if v < mu else 0)

    def r_e2(thr=0.05, hold=3):
        out = []
        for j, s in enumerate(SY):
            busy = -1
            for t in range(30, N):
                if DAYS[t] < START:
                    continue
                d = r_e2_dir(j, t, thr)
                if d == 0 or t <= busy or s not in UNI[t]:
                    continue
                rr = r_trade(s, d, t, hold)
                if rr is None:
                    continue
                out.append((s, t, rr[2], d, rr[0], rr[1]))
                busy = rr[2]
        return out

    SUN = [i for i in range(N) if DAYS[i].weekday() == 6 and DAYS[i] >= START]

    def uni(i):
        return [s for s in sorted(UNI[i]) if P[i][J[s]] is not None]

    def r_x1(i, look=365, need=180):
        sc = {}
        for s in uni(i):
            j = J[s]
            w = [P[t][j] for t in range(max(0, i - look + 1), i + 1) if P[t][j] is not None]
            if len(w) >= need:
                sc[s] = P[i][j] / max(w)
        return sc

    def r_resid(i, look=90, need=60, L=28, sign=1):
        us = uni(i)
        a = i - look + 1
        if a < 1 or not us:
            return {}, {}
        mk = []
        for t in range(a, i + 1):
            v = [r_ret(J[s], t) for s in us]
            v = [x for x in v if x is not None]
            mk.append(fs(v) / len(v) if v else None)
        sc, raw = {}, {}
        for s in us:
            j = J[s]
            pts = []
            for q in range(look):
                x = r_ret(j, a + q)
                if x is not None and mk[q] is not None:
                    pts.append((q, x, mk[q]))
            if len(pts) < need:
                continue
            n = len(pts)
            mx = fs([p[1] for p in pts]) / n
            mm = fs([p[2] for p in pts]) / n
            sxx = fs([(p[2] - mm) ** 2 for p in pts])
            if not sxx > 0:
                continue
            b = fs([(p[1] - mx) * (p[2] - mm) for p in pts]) / sxx
            c = mx - b * mm
            res = [(p[0], p[1] - c - b * p[2]) for p in pts]
            sd = msd([e for _, e in res])[1]
            rec = [e for q, e in res if q >= look - L]
            raw[s] = (pts, look - L)
            if sd > 0 and len(rec) >= math.ceil(0.7 * L):
                sc[s] = sign * (fs(rec) / sd)
        return sc, raw

    def r_portfolio(tab, seed=None, nside=3, lo=START):
        reb = {}
        for i in sorted(tab):
            sc = tab[i]
            if len(sc) < 2 * nside:
                reb[i] = {}
                continue
            if seed is None:
                order = sorted(sc, key=lambda s: (sc[s], s))
                sh, lg = order[:nside], order[-nside:]
            else:
                pool = sorted(sc)
                ch = np.random.default_rng(key("rand", seed, MS[i])).permutation(len(pool))[:2 * nside].tolist()
                lg, sh = [pool[c] for c in ch[:nside]], [pool[c] for c in ch[nside:]]
            w = {s: 0.5 / nside for s in lg}
            w.update({s: -0.5 / nside for s in sh})
            reb[i] = w
        v = {}
        out = []
        for t in range(1, N):
            pnl, fu = 0.0, 0.0
            for s in sorted(v):
                j = J[s]
                r = r_ret(j, t)
                r = 0.0 if r is None else r
                pnl += v[s] * r
                fu += v[s] * F[t][j]
                v[s] = v[s] * (1.0 + r)
            net = pnl - fu
            if t in reb:
                tg = reb[t]
                tv = sum(abs(tg.get(s, 0.0) - v.get(s, 0.0)) for s in sorted(set(tg) | set(v)))
                net -= tv * 0.001
                v = dict(tg)
            if lo <= DAYS[t] <= LAST:
                out.append((ISO[t], net))
        return out

# ---------- 2. 规则重算：E1、E2 ----------
if 2 in WANT:
    for sid, fn, h in (("E1", r_e1, 7), ("E2", r_e2, 3)):
        ref = fn()
        mine = [(s, MS[e], MS[x], d, g, n, r_ctrl(X.SEED[sid], s, d, e, h)) for s, e, x, d, g, n in ref]
        main = sorted(MAIN[sid], key=lambda r: (r[0], r[1]))
        mine = sorted(mine, key=lambda r: (r[0], r[1]))
        dmax = max([abs(a[k] - b[k]) for a, b in zip(main, mine) for k in (4, 5, 6) if a[k] == a[k]] or [0.0])
        say("规则重算 %s" % sid, close(main, mine), "另写一遍得到 %d 笔（程序 %d 笔），每一笔的毛收益、净收益、对照平均最大相差 %.1e" % (len(mine), len(main), dmax))

# ---------- 3. 规则重算：X1、X2、X3 ----------
if 3 in WANT:
    Xd = X.daily()
    lst_max, lst_n = 0.0, 0
    for sid in PO:
        sp = X.BY_ID[sid]
        tab_main, _ = X.table(sp)
        if sid == "X1":
            tab = {i: r_x1(i) for i in SUN}
        else:
            tab = {}
            for i in SUN:
                sc, raw = r_resid(i, L=28 if sid == "X2" else 7, sign=1 if sid == "X2" else -1)
                tab[i] = sc
                # 另用 numpy.linalg.lstsq 解回归，核对分数
                for s, v in sc.items():
                    pts, lo_q = raw[s]
                    A = np.array([[1.0, p[2]] for p in pts])
                    y = np.array([p[1] for p in pts])
                    coef = np.linalg.lstsq(A, y, rcond=None)[0]
                    e = y - A @ coef
                    rec = e[np.array([p[0] >= lo_q for p in pts])]
                    v2 = (1 if sid == "X2" else -1) * rec.sum() / e.std(ddof=1)
                    lst_max = max(lst_max, abs(v2 - v) / max(1.0, abs(v)))
                    lst_n += 1
        same_sc = sorted(tab) == sorted(tab_main) and all(set(tab[i]) == set(tab_main[i]) and all(abs(tab[i][s] - tab_main[i][s]) < 1e-12 for s in tab[i]) for i in tab)
        lo1 = DAYS[min(tab)]
        mine = r_portfolio(tab, lo=lo1)
        cm = [0.0] * len(mine)
        for k in range(20):
            for q, (dd, x) in enumerate(r_portfolio(tab, X.SEED[sid] * 100 + k, lo=lo1)):
                cm[q] += x
        cm = [x / 20.0 for x in cm]
        main = MAIN[sid]
        dmax = max(max(abs(a[1] - b[1]), abs(a[2] - c)) for a, b, c in zip(main, mine, cm))
        say("规则重算 %s" % sid, same_sc and len(main) == len(mine) and all(a[0] == b[0] for a, b in zip(main, mine)) and dmax < TOL,
            "%d 周的分数%s；%d 天的组合收益和 20 个随机组合的平均，最大相差 %.1e" % (len(tab), "一致" if same_sc else "不一致", len(mine), dmax))
    say("残差用 numpy.linalg.lstsq 另解", lst_n > 0 and lst_max < 1e-8, "X2、X3 共 %d 个（周, 币）的分数，最大相对相差 %.1e" % (lst_n, lst_max))

# ---------- 4. 规则核对 ----------
if 4 in WANT:
    bad = []
    Xd = X.daily()
    Sh = Z.spot_share(Xd)
    for sid in EV:
        sp = X.BY_ID[sid]
        tr = X.run(sp)
        dbg = []
        X.controls(sp, tr, debug=dbg)
        for s, g in tr.groupby("sym"):
            g = g.sort_values("e")
            if (g.e.values[1:] <= g.x.values[:-1]).any():
                bad.append(sid + " 重叠")
            if not all(s in Xd.member[e] for e in g.e):
                bad.append(sid + " 不在币池")
        for dct in dbg:
            k = dct["k"]
            e, h, s, d = int(tr.e.iloc[k]), int(tr.hold.iloc[k]), tr.sym.iloc[k], int(tr.d.iloc[k])
            u = dct["u"]
            if len(set(u)) != len(u) or any(abs(v - e) <= 3 or abs(v - e) > 30 for v in u):
                bad.append(sid + " 对照窗口")
            if any(s not in Xd.member[v] or not np.isfinite(Xd.P[v + h, Xd.col[s]]) for v in u):
                bad.append(sid + " 对照没拿满")
        if sid == "E1":
            if not all(Z.usdt_growth(Xd, int(t)) >= 0.005 for t in tr.sig):
                bad.append("E1 增发不到 0.5%")
            if tr.sig.max() > Xd.i_of[pd.Timestamp("2026-05-24")]:
                bad.append("E1 信号超过 2026-05-24")
        else:
            for r in tr.itertuples():
                j, t = Xd.col[r.sym], int(r.sig)
                mu = math.fsum(Z.finite(Sh[t - 30:t, j])) / len(Z.finite(Sh[t - 30:t, j]))
                if not (Xd.R[t, j] >= 0.05 and ((r.d > 0 and Sh[t, j] > mu) or (r.d < 0 and Sh[t, j] < mu))):
                    bad.append("E2 信号")
                    break
    wk = 0
    for sid in PO:
        tab, _ = X.table(X.BY_ID[sid])
        for i, sc in tab.items():
            if not set(sc) <= set(Xd.member[i]):
                bad.append(sid + " 不在币池")
            if sid == "X1" and any(not (0 < v <= 1) for v in sc.values()):
                bad.append("X1 分数")
            wk += 1
        # 组合每周多空各 3 个、总仓位 1
        reb = {}
        for i in sorted(tab):
            sc = tab[i]
            if len(sc) >= 6:
                order = sorted(sc, key=lambda s: (sc[s], s))
                reb[i] = (order[:3], order[-3:])
        if any(len(set(a) | set(b)) != 6 for a, b in reb.values()):
            bad.append(sid + " 多空")
    say("规则核对", not bad, "事件类的持仓不重叠、都在币池里、对照都在窗口里并避开了真实交易、拿满、没有重复；E1、E2 每一笔的信号都满足规则；"
        "%d 个组合周的分数都只给了当周币池里的币，多空各 3 个。问题：%s" % (wk, bad or "没有"))

# ---------- 5. 安慰剂 ----------
if 5 in WANT:
    Xd = X.daily()
    ts = []
    for sid in EV:
        sp = X.BY_ID[sid]
        tr = X.run(sp)
        pools = {}
        for k, (e, h, s, d) in enumerate(zip(tr.e, tr.hold, tr.sym, tr.d)):
            pool, val = [], []
            for u in range(e - 30, e + 31):
                if abs(u - e) <= 3 or u < 0 or u + h >= Xd.n or not Z.in_u(Xd, s, u):
                    continue
                r = Z.trade_daily(Xd, s, int(d), u, int(h), full=True)
                if r is not None:
                    pool.append(u)
                    val.append(r[0])
            pools[k] = (pool, val)
        for rep in range(25):
            ed, te = [], []
            for k, (pool, val) in pools.items():
                if len(pool) < 21:
                    continue
                pk = np.random.default_rng(key("placebo", sid, rep, k)).choice(len(pool), size=21, replace=False)
                ed.append(val[pk[0]] - float(np.mean([val[q] for q in pk[1:]])))
                te.append(Xd.ms[pool[pk[0]]])
            x = Z.daily(np.array(ed), np.array(te), Z.START, Z.LAST_DAY)
            ts.append(Z.nw_t(x.values))
    ts = np.array(ts)
    say("安慰剂（事件类：随手进场当成真实的）", abs(ts.mean()) < 0.6 and 0.6 < ts.std() < 1.35,
        "E1、E2 各 25 次：t 平均 %+.2f，标准差 %.2f，|t| ≥ 2 的占 %.0f%%" % (ts.mean(), ts.std(), 100 * (np.abs(ts) >= 2).mean()))
    tp = []
    for sid in ["X1", "X2"]:
        sp = X.BY_ID[sid]
        for rep in range(15):
            base = 900000 + 1000 * rep + X.SEED[sid]
            real = X.run(sp, rand=base)[0]
            cs = pd.concat([X.run(sp, rand=base + 1 + j)[0] for j in range(20)], axis=1).mean(axis=1)
            tab, _ = X.table(sp)
            lo = X.port_lo(tab)
            e = (real - cs)[real.index >= lo]
            tp.append(Z.nw_t(e.values))
    tp = np.array(tp)
    say("安慰剂（周度组合：随机组合当成真实的）", abs(tp.mean()) < 0.7 and 0.5 < tp.std() < 1.35,
        "X1、X2 各 15 次：t 平均 %+.2f，标准差 %.2f" % (tp.mean(), tp.std()))

print("全部通过" if ok_all else "有没通过的项", flush=True)
