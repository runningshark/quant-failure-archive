# -*- coding: utf-8 -*-
"""
第十四轮自检。用法：py selftest.py            全部（约 1 分钟）
                    py selftest.py 1 3        只跑指定的几项（1 到 6）
1. 未来函数：把数据截短到某一天，截止日以前已经平仓的交易、截止日以前每天的组合收益（真实的和 20 个随机组合的平均），
   以及对照窗口完全在截止日以前的那些笔的对照平均，必须和用全部数据算的完全一样。
2. 规则重算（H1、H2、H4）：不用 numpy 和 pandas，直接读 CSV，另写一遍规则和随手进场的抽样范围，每一笔的净收益和对照平均必须一致。
   随机数生成器本身不重写（同一个种子、同一个函数抽）。
3. 规则重算（H3）：同上，1 小时 K 线。
4. 规则重算（H5、H6）：同上，周度组合每天的收益，以及 20 个随机组合每天的平均。
5. 规则核对：每一笔都满足登记的信号条件；同一个币（组合）没有重叠的持仓；基差超过 5% 的日子没有发信号；
   对照都在窗口里、避开了真实交易、在币池里、拿满，没有重复；H5 按贝塔加权的那些周事前贝塔为 0、总仓位为 1。
6. 安慰剂：把一笔随手进场（或一个随机组合）当成“真实的”，和另外 20 个比，“超出的部分”的 t 应该以 0 为中心、标准差约 1。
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
MOD = "specs14" if os.path.exists(os.path.join(HERE, "specs14.py")) else "specs"
SIMM = "sim14" if os.path.exists(os.path.join(HERE, "sim14.py")) else "sim"
EV = ["H1", "H2", "H3", "H4"]
PO = ["H5", "H6"]
TOL = 1e-10


def dump_main(X):
    """所有要比的东西：每一笔（币、进场、平仓、方向、净收益、对照平均）；组合每天的收益和随机组合的平均。"""
    out = {}
    for sid in EV:
        sp = X.BY_ID[sid]
        tr = X.run(sp)
        c, n = X.controls(sp, tr)
        out[sid] = [(r.sym, int(r.t_e), int(r.t_x), int(r.d), float(r.R_gross), float(r.R_net), float(cc)) for r, cc in zip(tr.itertuples(), c)]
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

import numpy as np          # noqa: E402  （只用来抽随机数和做安慰剂的统计）
import pandas as pd         # noqa: E402

X = __import__(MOD)
Z = __import__(SIMM)
G = X.G
WANT = set(int(a) for a in sys.argv[1:] if a.isdigit()) or {1, 2, 3, 4, 5, 6}
ok_all = True


def say(name, ok, detail):
    global ok_all
    ok_all &= bool(ok)
    print("%s  %s：%s" % ("通过" if ok else "没通过", name, detail), flush=True)


MAIN = dump_main(X) if (WANT & {1, 2, 3, 4}) else None
DAY_MS = 86400000

# ---------- 1. 未来函数 ----------
if 1 in WANT:
    for cut in ("2022-06-30", "2025-03-31"):
        tmp = os.path.join(HERE, "_cut.pkl")
        subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), "dump", tmp], check=True, env=dict(os.environ, R10_END=cut))
        z = pickle.load(open(tmp, "rb"))
        os.remove(tmp)
        cut_ms = (pd.Timestamp(cut) + pd.Timedelta(days=1)).value // 10 ** 6       # 截止日结束的时刻
        bad, n_tr, n_c, n_d = [], 0, 0, 0
        for sid in EV:
            W = (90 if sid == "H4" else 30) * DAY_MS
            hold = {"H1": 3, "H2": 3, "H3": 1, "H4": 7}[sid] * DAY_MS
            a = [r[:6] for r in MAIN[sid] if r[2] < cut_ms - DAY_MS]
            b = [r[:6] for r in z[sid] if r[2] < cut_ms - DAY_MS]
            n_tr += len(a)
            if a != b:
                bad.append(sid + " 交易")
            a = [r[6] for r in MAIN[sid] if r[1] + W + hold + DAY_MS < cut_ms]
            b = [r[6] for r in z[sid] if r[1] + W + hold + DAY_MS < cut_ms]
            n_c += len(a)
            if a != b:
                bad.append(sid + " 对照")
        for sid in PO:
            a = [r for r in MAIN[sid] if r[0] < cut]
            b = [r for r in z[sid] if r[0] < cut]
            n_d += len(a)
            if a != b:
                bad.append(sid)
        say("未来函数（数据截到 %s）" % cut, not bad,
            "截止日以前平仓的 %d 笔、对照窗口在截止日以前的 %d 笔的对照平均、H5 和 H6 截止日以前 %d 天的组合收益（真实的和随机的），不一致的 %s"
            % (n_tr, n_c, n_d, bad or "没有"))

# ---------- 2–4 用的：不用 numpy、pandas 读数据 ----------
if WANT & {2, 3, 4}:
    DATA = os.path.join(HERE, "data")
    U = json.load(open(os.path.join(DATA, "universe.json")))
    META = json.load(open(os.path.join(DATA, "daily", "spot_map.json")))

    def qk(d):
        return "%04d-%02d-01" % (d.year, 3 * ((d.month - 1) // 3) + 1)

    def read_wide(path):
        with gzip.open(path, "rt") as f:
            rd = csv.reader(f)
            head = next(rd)
            rows = {r[0][:10]: [float(v) if v else None for v in r[1:]] for r in rd}
        return head[1:], rows

    SY, PR = read_wide(os.path.join(DATA, "daily", "perp_close.csv.gz"))
    SY2, SR = read_wide(os.path.join(DATA, "daily", "spot_close.csv.gz"))
    assert SY == SY2
    J = {s: j for j, s in enumerate(SY)}
    FUND = {}
    with open(os.path.join(DATA, "funding_daily.csv")) as f:
        rd = csv.reader(f)
        head = next(rd)
        for r in rd:
            FUND[r[0][:10]] = {head[i]: (float(r[i]) if r[i] else 0.0) for i in range(1, len(r))}
    D0 = datetime.date(2019, 9, 1)
    DAYS = []
    d = D0
    while d <= datetime.date(2026, 10, 31):
        DAYS.append(d)
        d += datetime.timedelta(days=1)
    N = len(DAYS)
    ISO = [d.isoformat() for d in DAYS]
    MS = [int(datetime.datetime(d.year, d.month, d.day, tzinfo=datetime.timezone.utc).timestamp()) * 1000 for d in DAYS]
    P = [PR.get(k, [None] * len(SY)) for k in ISO]
    SP = [SR.get(k, [None] * len(SY)) for k in ISO]
    F = [[FUND.get(k, {}).get(s, 0.0) for s in SY] for k in ISO]
    UNI = [set(U.get(qk(d), ())) for d in DAYS]
    START, LAST, SPLIT = datetime.date(2020, 4, 1), datetime.date(2026, 10, 31), datetime.date(2024, 1, 1)

    def key(*a):
        return zlib.crc32(("|".join(str(x) for x in a)).encode()) & 0x7FFFFFFF

    def draw(seed_key, n):
        """和程序一样：同一个种子，从 n 个里不放回地抽 min(20, n) 个，按顺序排好。"""
        return sorted(np.random.default_rng(seed_key).choice(n, size=min(20, n), replace=False).tolist())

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

    def r_basket_alts(i):
        return [s for s in sorted(UNI[i]) if s != "BTCUSDT" and P[i][J[s]] is not None]

    def r_basket(d, e, h, full=False):
        b = r_leg(J["BTCUSDT"], e, h, full)
        alts = r_basket_alts(e)
        if b is None or not alts:
            return None
        L = [r_leg(J[s], e, h, full) for s in alts]
        if full and any(v is None for v in L):
            return None
        L = [v for v in L if v is not None]
        if not L:
            return None
        ra = sum(v[0] for v in L) / len(L)
        fa = sum(v[1] for v in L) / len(L)
        g = d * (ra - b[0]) - d * (fa - b[1])
        return g, g - 0.004, min(e + h, N - 1)

    def close(a, b):
        return len(a) == len(b) and all(x[:4] == y[:4] and all(abs(u - v) < TOL for u, v in zip(x[4:], y[4:])) for x, y in zip(a, b))


# ---------- 2. 规则重算：H1、H2、H4 ----------
if 2 in WANT:
    def r_events(kind):
        out = []
        if kind in ("fund", "basis"):
            d = 1 if kind == "fund" else -1
            for s in SY:
                j = J[s]
                busy = -1
                for t in range(N):
                    if kind == "fund":
                        hit = F[t][j] <= -0.0003 and P[t][j] is not None
                    else:
                        p, q = P[t][j], SP[t][j]
                        hit = p is not None and q is not None and 0.0015 <= p / (q * META["mult"][s]) - 1.0 <= 0.05
                    if not hit or t <= busy or s not in UNI[t]:
                        continue
                    r = r_trade(s, d, t, 3)
                    if r is None:
                        continue
                    out.append((s, t, r[2], d, r[0], r[1]))
                    busy = r[2]
        else:
            jb = J["BTCUSDT"]
            busy = -1
            for t in range(30, N):
                if "BTCUSDT" not in UNI[t]:
                    continue
                alts = r_basket_alts(t)
                ra = [P[t][J[s]] / P[t - 30][J[s]] - 1.0 for s in alts if P[t - 30][J[s]] is not None]
                b0, b1 = P[t - 30][jb], P[t][jb]
                if not ra or b0 is None or b1 is None:
                    continue
                sp_ = sum(ra) / len(ra) - (b1 / b0 - 1.0)
                d = 1 if sp_ <= -0.15 else (-1 if sp_ >= 0.15 else 0)
                if d == 0 or t <= busy:
                    continue
                r = r_basket(d, t, 7)
                if r is None:
                    continue
                out.append(("BASKET", t, r[2], d, r[0], r[1]))
                busy = r[2]
        return out

    def r_ctrl(kind, sid, s, d, e, h):
        W, gap = (90, 7) if kind == "rot" else (30, 3)
        pool, val = [], []
        for u in range(e - W, e + W + 1):
            if abs(u - e) <= gap or u < 0 or u + h >= N:
                continue
            if kind == "rot":
                r = r_basket(d, u, h, full=True) if "BTCUSDT" in UNI[u] else None
            else:
                r = r_trade(s, d, u, h, full=True) if s in UNI[u] else None
            if r is not None:
                pool.append(u)
                val.append(r[0])
        if not pool:
            return float("nan")
        pick = draw(key("ctrl", X.SEED[sid], s, MS[e], d, h), len(pool))
        return sum(val[i] for i in pick) / len(pick)

    for sid, kind in (("H1", "fund"), ("H2", "basis"), ("H4", "rot")):
        h = 7 if kind == "rot" else 3
        ref = r_events(kind)
        mine = [(s, MS[e], MS[x], d, g, n, r_ctrl(kind, sid, s, d, e, h)) for s, e, x, d, g, n in ref]
        main = sorted(MAIN[sid], key=lambda r: (r[0], r[1]))
        mine = sorted(mine, key=lambda r: (r[0], r[1]))
        dmax = max([abs(a[k] - b[k]) for a, b in zip(main, mine) for k in (4, 5, 6)] or [0.0])
        say("规则重算 %s" % sid, close(main, mine), "另写一遍得到 %d 笔（程序 %d 笔），每一笔的毛收益、净收益、对照平均最大相差 %.1e" % (len(mine), len(main), dmax))

# ---------- 3. 规则重算：H3 ----------
if 3 in WANT:
    def h1_rows(sym):
        rows = []
        with gzip.open(os.path.join(DATA, "h1", sym + ".csv.gz"), "rt") as f:
            rd = csv.reader(f)
            next(rd)
            for r in rd:
                rows.append((int(r[0]), float(r[1]), float(r[4])))
        return rows

    def segs(sym):
        rows = h1_rows(sym)
        out, cur = [], [rows[0]]
        for r in rows[1:]:
            if r[0] - cur[-1][0] > DAY_MS:
                out.append(cur)
                cur = []
            cur.append(r)
        out.append(cur)
        res = []
        for sg in out:
            T = [r[0] for r in sg]
            dd = [datetime.datetime.fromtimestamp(t / 1000, datetime.timezone.utc).date() for t in T]
            inu = [sym in UNI_Q.get(qk(x), ()) for x in dd]
            fh = [FUND.get(x.isoformat(), {}).get(sym, 0.0) / 24.0 if sym in FUND_COLS else 0.0 for x in dd]
            res.append(dict(t=T, o=[r[1] for r in sg], c=[r[2] for r in sg], inu=inu, fh=fh))
        return res

    UNI_Q = {k: set(v) for k, v in U.items()}
    FUND_COLS = set(head[1:])
    syms = sorted(f.split(".")[0] for f in os.listdir(os.path.join(DATA, "h1")))
    BT = {t: c for t, o, c in h1_rows("BTCUSDT")}
    ref, cmine = [], []
    for sym in syms:
        if sym == "BTCUSDT":
            continue
        A = {}
        for t, o, c in h1_rows(sym):
            A[t] = c
        for sg in segs(sym):
            n = len(sg["t"])
            busy = -1
            for t in range(n):
                T = sg["t"][t]
                b1, b0, a0 = BT.get(T), BT.get(T - DAY_MS), A.get(T - DAY_MS)
                if b1 is None or b0 is None or a0 is None:
                    continue
                rb = b1 / b0 - 1.0
                ra = sg["c"][t] / a0 - 1.0
                if rb >= 0.03 and ra <= rb - 0.03:
                    d = 1
                elif rb <= -0.03 and ra >= rb + 0.03:
                    d = -1
                else:
                    continue
                e = t + 1
                if e >= n or e <= busy or not sg["inu"][e]:
                    continue
                x = min(e + 23, n - 1)
                fu = sum(sg["fh"][e:x + 1])
                g = d * (sg["c"][x] / sg["o"][e] - 1.0) - d * fu
                # 对照：前后 30 天、去掉前后 48 根、在币池里、拿满 24 根
                lo_ = bisect.bisect_left(sg["t"], sg["t"][e] - 30 * DAY_MS)
                hi_ = bisect.bisect_right(sg["t"], sg["t"][e] + 30 * DAY_MS)
                pool = [u for u in range(lo_, hi_) if abs(u - e) > 48 and u + 23 < n and sg["inu"][u]]
                pick = draw(key("ctrlh", X.SEED["H3"], sym, sg["t"][e], d, 24), len(pool))
                cg = [d * (sg["c"][pool[i] + 23] / sg["o"][pool[i]] - 1.0) - d * sum(sg["fh"][pool[i]:pool[i] + 24]) for i in pick]
                ref.append((sym, sg["t"][e], sg["t"][x], d, g, g - 0.002, sum(cg) / len(cg)))
                busy = x
    main = sorted(MAIN["H3"], key=lambda r: (r[0], r[1]))
    ref = sorted(ref, key=lambda r: (r[0], r[1]))
    dmax = max([abs(a[k] - b[k]) for a, b in zip(main, ref) for k in (4, 5, 6)] or [0.0])
    say("规则重算 H3", close(main, ref), "另写一遍得到 %d 笔（程序 %d 笔），每一笔的毛收益、净收益、对照平均最大相差 %.1e" % (len(ref), len(main), dmax))

# ---------- 4. 规则重算：H5、H6 ----------
if 4 in WANT:
    RET = [[None] * len(SY)] + [[(P[t][j] / P[t - 1][j] - 1.0) if (P[t][j] is not None and P[t - 1][j] is not None) else None for j in range(len(SY))]
                                for t in range(1, N)]

    def r_scores(i, kind):
        look, need = (60, 40) if kind == "beta" else (30, 20)
        a = i - look + 1
        if a < 1:
            return {}
        uni = [s for s in sorted(UNI[i]) if P[i][J[s]] is not None]
        sc = {}
        if kind == "beta":
            m = []
            for r in range(a, i + 1):
                v = [RET[r][J[s]] for s in uni if RET[r][J[s]] is not None]
                m.append(sum(v) / len(v) if v else None)
            for s in uni:
                pr = [(RET[r][J[s]], m[r - a]) for r in range(a, i + 1) if RET[r][J[s]] is not None and m[r - a] is not None]
                if len(pr) < need:
                    continue
                mx = sum(p[0] for p in pr) / len(pr)
                mm = sum(p[1] for p in pr) / len(pr)
                den = sum((p[1] - mm) * (p[1] - mm) for p in pr)
                if den > 0:
                    sc[s] = sum((p[0] - mx) * (p[1] - mm) for p in pr) / den
        else:
            for s in uni:
                x = [RET[r][J[s]] for r in range(a, i + 1) if RET[r][J[s]] is not None]
                if len(x) < need:
                    continue
                mu = sum(x) / len(x)
                m2 = sum((v - mu) * (v - mu) for v in x) / len(x)
                m3 = sum((v - mu) * (v - mu) * (v - mu) for v in x) / len(x)
                if m2 > 0:
                    sc[s] = m3 / (m2 * math.sqrt(m2))
        return sc

    def r_weights(lo, hi, sc, kind):
        if kind == "beta":
            bl = sum(sc[s] for s in lo) / 3.0
            bh = sum(sc[s] for s in hi) / 3.0
            if bl >= 0.2 and bh >= 0.2:
                raw = {s: 1.0 / (3 * bl) for s in lo}
                raw.update({s: -1.0 / (3 * bh) for s in hi})
                g = sum(abs(v) for v in raw.values())
                return {s: v / g for s, v in raw.items()}
        w = {s: 0.5 / 3 for s in lo}
        w.update({s: -0.5 / 3 for s in hi})
        return w

    def r_port(kind, tab, rand=None, sid=None):
        reb = {}
        for i in sorted(tab):
            sc = tab[i]
            if len(sc) < 6:
                reb[i] = {}
                continue
            if rand is None:
                order = sorted(sc, key=lambda s: (sc[s], s))
                lo, hi = order[:3], order[-3:]
            else:
                pool = sorted(sc)
                ch = np.random.default_rng(key("rand", rand, kind, MS[i])).permutation(len(pool))[:6].tolist()
                lo, hi = [pool[c] for c in ch[:3]], [pool[c] for c in ch[3:]]
            reb[i] = r_weights(lo, hi, sc, kind)
        v = {}
        net = [0.0] * N
        for j in range(1, N):
            pnl = fu = 0.0
            for s in sorted(v):
                r = RET[j][J[s]]
                r = 0.0 if r is None else r
                pnl += v[s] * r
                fu += v[s] * F[j][J[s]]
                v[s] = v[s] * (1.0 + r)
            net[j] = pnl - fu
            if j in reb:
                tgt = reb[j]
                net[j] -= sum(abs(tgt.get(s, 0.0) - v.get(s, 0.0)) for s in sorted(set(tgt) | set(v))) * 0.001
                v = dict(tgt)
        return net

    for sid, kind in (("H5", "beta"), ("H6", "skew")):
        tab = {i: r_scores(i, kind) for i in range(N) if DAYS[i].weekday() == 6}
        net = r_port(kind, tab)
        rs = [r_port(kind, tab, rand=X.SEED[sid] * 100 + j) for j in range(20)]
        keep = [t for t in range(N) if START <= DAYS[t] <= LAST]
        mine = [(ISO[t], net[t], sum(r[t] for r in rs) / 20.0) for t in keep]
        main = MAIN[sid]
        ok = len(main) == len(mine) and all(a[0] == b[0] for a, b in zip(main, mine))
        dmax = max(max(abs(a[1] - b[1]), abs(a[2] - b[2])) for a, b in zip(main, mine))
        say("规则重算 %s" % sid, ok and dmax < TOL, "另写一遍 %d 天的组合收益和 20 个随机组合的平均，最大相差 %.1e" % (len(mine), dmax))

# ---------- 5. 规则核对 ----------
if 5 in WANT:
    Xd = X.daily()
    S1 = X.hourly()
    bas = Z.basis(Xd)
    msg = []
    bad = 0
    for sid in ("H1", "H2", "H4"):
        sp = X.BY_ID[sid]
        tr = X.run(sp)
        for s, g in tr.groupby("sym"):
            e, x = g.e.values, g.x.values
            bad += int(np.any(e[1:] <= x[:-1]))
        if sid == "H1":
            bad += int(not all(Xd.F[r.e, Xd.col[r.sym]] <= -0.0003 and r.sig == r.e and r.sym in Xd.member[r.e] for r in tr.itertuples()))
        if sid == "H2":
            bad += int(not all(0.0015 <= bas[r.e, Xd.col[r.sym]] <= 0.05 and r.sym in Xd.member[r.e] for r in tr.itertuples()))
            with np.errstate(invalid="ignore"):
                big = [(s, int(t)) for s in Xd.syms for t in np.flatnonzero(np.abs(bas[:, Xd.col[s]]) > 0.05) if s in Xd.member[t]]
            bad += int(any((r.sym, r.e) in set(big) for r in tr.itertuples()))
            msg.append("基差超过 5%% 的币池日 %d 个（%s），都没有发信号" % (len(big), "、".join("%s %s" % (s[:-4], Xd.days[t].date()) for s, t in big)))
        if sid == "H4":
            jb = Xd.col["BTCUSDT"]
            for r in tr.itertuples():
                t = r.sig
                alts = Z.basket_on(Xd, t)
                ra = [Xd.P[t, Xd.col[s]] / Xd.P[t - 30, Xd.col[s]] - 1 for s in alts if np.isfinite(Xd.P[t - 30, Xd.col[s]])]
                spd = np.mean(ra) - (Xd.P[t, jb] / Xd.P[t - 30, jb] - 1)
                bad += int(not ((r.d == 1 and spd <= -0.15) or (r.d == -1 and spd >= 0.15)))
        dbg = []
        c, n = X.controls(sp, tr, debug=dbg)
        W, gap, h = (90, 7, 7) if sid == "H4" else (30, 3, 3)
        for it in dbg:
            r = tr.iloc[it["k"]]
            u = np.array(it["u"])
            bad += int(len(set(u.tolist())) != len(u) or len(u) != 20)
            bad += int(np.any(np.abs(u - r.e) > W) or np.any(np.abs(u - r.e) <= gap) or np.any(u + h >= Xd.n))
            if sid == "H4":
                bad += int(not all("BTCUSDT" in Xd.member[v] for v in u))
                bad += int(not all(np.isfinite(Xd.P[v, Xd.col[s]]) and np.isfinite(Xd.P[v + h, Xd.col[s]]) for v in u for s in Z.basket_on(Xd, v) + ["BTCUSDT"]))
            else:
                bad += int(not all(r.sym in Xd.member[v] and np.isfinite(Xd.P[v, Xd.col[r.sym]]) and np.isfinite(Xd.P[v + h, Xd.col[r.sym]]) for v in u))
        msg.append("%s %d 笔、%d 笔对照" % (sid, len(tr), sum(len(it["u"]) for it in dbg)))
    # H3
    sp = X.BY_ID["H3"]
    tr = X.run(sp)
    bt, bc = Z.btc_close(S1)
    for (sid_, g) in tr.groupby("sid"):
        S = S1[sid_]
        e, x = g.e.values, g.x.values
        bad += int(np.any(e[1:] <= x[:-1]))
        for r in g.itertuples():
            T = S.t[r.sig]
            rb = Z.at(bt, bc, np.array([T]))[0] / Z.at(bt, bc, np.array([T - DAY_MS]))[0] - 1
            ra = S.c[r.sig] / Z.at(S.t, S.c, np.array([T - DAY_MS]))[0] - 1
            okk = (r.d == 1 and rb >= 0.03 and ra <= rb - 0.03) or (r.d == -1 and rb <= -0.03 and ra >= rb + 0.03)
            bad += int(not okk or r.e != r.sig + 1 or not S.inu[r.e] or S.sym == "BTCUSDT")
    dbg = []
    X.controls(sp, tr, debug=dbg)
    for it in dbg:
        r = tr.iloc[it["k"]]
        S = S1[r.sid]
        u = np.array(it["u"])
        bad += int(len(set(u.tolist())) != len(u) or len(u) != 20)
        bad += int(np.any(np.abs(S.t[u] - S.t[r.e]) > 30 * DAY_MS) or np.any(np.abs(u - r.e) <= 48) or np.any(u + 23 >= S.n) or not np.all(S.inu[u]))
    msg.append("H3 %d 笔、%d 笔对照" % (len(tr), sum(len(it["u"]) for it in dbg)))
    # H5：按贝塔加权的那些周，事前贝塔为 0、总仓位为 1
    tab = Z.score_table(Xd, "beta")
    nb = nd = 0
    for i, sc in tab.items():
        if len(sc) < 6:
            continue
        o = sorted(sc, key=lambda s: (sc[s], s))
        w = Z.weights(o[:3], o[-3:], sc, "beta")
        bad += int(abs(sum(abs(v) for v in w.values()) - 1) > 1e-12)
        if len(set(round(abs(v), 12) for v in w.values())) == 1:
            nd += 1
        else:
            nb += 1
            bad += int(abs(sum(w[s] * sc[s] for s in w)) > 1e-12)
    msg.append("H5 按贝塔加权的 %d 周事前贝塔都是 0、改用等额的 %d 周" % (nb, nd))
    say("规则核对", bad == 0, "；".join(msg) + "；不符合的 %d 处" % bad)

# ---------- 6. 安慰剂 ----------
if 6 in WANT:
    Xd = X.daily()
    S1 = X.hourly()
    REP = 40
    out = []
    for sid in EV:
        sp = X.BY_ID[sid]
        kind = sp["kind"]
        tr = X.run(sp)
        pools = []
        if kind == "leadlag":
            for r in tr.itertuples():
                S = S1[r.sid]
                lo = np.searchsorted(S.t, S.t[r.e] - 30 * DAY_MS, "left")
                hi = np.searchsorted(S.t, S.t[r.e] + 30 * DAY_MS, "right")
                u = np.arange(lo, hi)
                u = u[(np.abs(u - r.e) > 48) & (u + 23 < S.n)]
                u = u[S.inu[u]]
                g = [Z.trade_hour(S, r.d, int(v), 24, full=True)[0] for v in u]
                pools.append((S.t[u], np.array(g)))
        else:
            W, gap, h = (90, 7, 7) if kind == "rot" else (30, 3, 3)
            for r in tr.itertuples():
                uu, gg = [], []
                for v in range(r.e - W, r.e + W + 1):
                    if abs(v - r.e) <= gap or v < 0 or v + h >= Xd.n:
                        continue
                    if kind == "rot":
                        q = Z.trade_basket(Xd, r.d, v, h, Z.basket_on(Xd, v), full=True) if "BTCUSDT" in Xd.member[v] else None
                    else:
                        q = Z.trade_daily(Xd, r.sym, r.d, v, h, full=True) if r.sym in Xd.member[v] else None
                    if q is not None:
                        uu.append(Xd.ms[v])
                        gg.append(q[0])
                pools.append((np.array(uu), np.array(gg)))
        ts = []
        for rep in range(REP):
            rng = np.random.default_rng(9000 + rep)
            ed, te = [], []
            for tt, gg in pools:
                if len(gg) < 21:
                    continue
                p = rng.choice(len(gg), size=21, replace=False)
                ed.append(gg[p[0]] - gg[p[1:]].mean())
                te.append(tt[p[0]])
            ts.append(X.pair_stats(np.array(ed), np.array(te))["t"])
        ts = np.array(ts)
        out.append((sid, float(ts.mean()), float(ts.std(ddof=1)), int((np.abs(ts) >= 2).sum())))
    for sid in PO:
        sp = X.BY_ID[sid]
        rs = [X.run(sp, rand=X.SEED[sid] * 100 + j)[0] for j in range(20)]
        cm = sum(rs) / 20.0
        ts = np.array([X.day_stats(X.run(sp, rand=777000 + rep)[0] - cm)["t"] for rep in range(REP)])
        out.append((sid, float(ts.mean()), float(ts.std(ddof=1)), int((np.abs(ts) >= 2).sum())))
    ok = all(abs(m) < 0.5 and s < 1.35 for _, m, s, _ in out)
    say("安慰剂", ok, "；".join("%s：%d 次的 t 平均 %+.2f、标准差 %.2f、|t| ≥ 2 的 %d 次" % (sid, REP, m, s, k) for sid, m, s, k in out)
        + "（要求平均在 ±0.5 以内、标准差不超过 1.35，也就是不会把“显著”放大）")

print("全部通过" if ok_all else "有没通过的项目", flush=True)
