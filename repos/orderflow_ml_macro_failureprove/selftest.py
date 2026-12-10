# -*- coding: utf-8 -*-
"""
第十五轮自检。用法：py selftest.py            全部（十几分钟）
                    py selftest.py 1 4        只跑指定的几项（1 到 7）
1. 未来函数：把数据截短到某一天，截止日以前已经平仓的交易（OF2、OF3、V1、D1、M3）、截止日以前每天的组合收益（OF1、ML1、ML2，真实的和 20 个随机组合的平均）、
   截止日以前每天的择时仓位（V2、M1、M2、S1），以及对照窗口完全在截止日以前的那些笔的对照平均，必须和用全部数据算的完全一样。
2. 规则重算（OF2、OF3、V1、D1）：不用 numpy 和 pandas，直接读 CSV，另写一遍规则和随手进场的抽样范围，每一笔的净收益和对照平均必须一致。
   随机数生成器本身不重写（同一个种子、同一个函数抽）。V1 的百分位用 Python 自带的 statistics.quantiles 算。
3. 规则重算（M3）：同上，1 小时 K 线；美国夏令时用一张写死的起止日期表（另外用 zoneinfo 核对，电脑上没有就跳过）。
4. 规则重算（OF1、ML1、ML2）：OF1 每天的收益和 20 个随机组合的平均；ML 的 12 个原始特征和排名；
   岭回归用 numpy.linalg.solve 另解一遍（每周的分数、选中的币）；梯度提升树用纯 Python 另写一遍，抽 3 周重新训练，分数必须一致。
5. 规则重算（V2、M1、M2、S1）：不用 numpy、pandas 算每天的仓位和净收益；择时超额的 t 用第九轮的矩阵写法、也用 statsmodels（有的话）核对；平移检验抽 41 种用循环重算。
6. 规则核对：每笔都在币池里、同一个币没有重叠的持仓；对照都在窗口里、避开了真实交易、拿满、没有重复；组合每周多空各 3 个、总仓位 1；
   ML 每一周只用之前的周训练；择时规则的仓位只有 0 和 1，M2 用的美元指数日期都在 10 天以前。
7. 安慰剂：事件类把随手进场当成“真实的”、周度组合把一个随机组合当成“真实的”、择时规则用和价格无关的随机仓位，t 应该以 0 为中心、标准差约 1，平移检验的 p 大致均匀。
"""
import bisect
import csv
import datetime
import gzip
import json
import math
import os
import pickle
import statistics
import subprocess
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = "specs15" if os.path.exists(os.path.join(HERE, "specs15.py")) else "specs"
SIMM = "sim15" if os.path.exists(os.path.join(HERE, "sim15.py")) else "sim"
EV = ["OF2", "OF3", "V1", "D1", "M3"]
PO = ["OF1", "ML1", "ML2"]
TI = ["V2", "M1", "M2", "S1"]
if not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "fng_daily.csv")):
    TI.remove("S1")                 # 恐惧贪婪指数不随仓库公开；没有下载就跳过 S1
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
    for sid in TI:
        sp = X.BY_ID[sid]
        lo, hi, _ = X.period(sp)
        B = X.spot()
        days = B.days[(B.days >= lo) & (B.days <= hi)]
        pos = X.timing_pos(sp, days)
        out[sid] = [(str(d.date()), float(p)) for d, p in zip(days, pos)]
    return out


if len(sys.argv) > 2 and sys.argv[1] == "dump":
    X = __import__(MOD)
    pickle.dump(dump_main(X), open(sys.argv[2], "wb"))
    sys.exit(0)

import numpy as np          # noqa: E402  （只用来抽随机数、另解岭回归、做安慰剂的统计）
import pandas as pd         # noqa: E402

X = __import__(MOD)
Z = __import__(SIMM)
WANT = set(int(a) for a in sys.argv[1:] if a.isdigit()) or {1, 2, 3, 4, 5, 6, 7}
ok_all = True


def say(name, ok, detail):
    global ok_all
    ok_all &= bool(ok)
    print("%s  %s：%s" % ("通过" if ok else "没通过", name, detail), flush=True)


MAIN = dump_main(X) if (WANT & {1, 2, 3, 4, 5}) else None

# ---------- 1. 未来函数 ----------
if 1 in WANT:
    WIN = {"OF2": 30, "OF3": 30, "V1": 30, "D1": 90, "M3": 30}
    HOLD = {"OF2": 3, "OF3": 3, "V1": 7, "D1": 7, "M3": 2}
    for cut in ("2022-06-30", "2025-03-31"):
        tmp = os.path.join(HERE, "_cut.pkl")
        subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), "dump", tmp], check=True, env=dict(os.environ, R10_END=cut))
        z = pickle.load(open(tmp, "rb"))
        os.remove(tmp)
        cut_ms = (pd.Timestamp(cut) + pd.Timedelta(days=1)).value // 10 ** 6
        bad, n_tr, n_c, n_d, n_p = [], 0, 0, 0, 0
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
        for sid in TI:
            a = [r for r in MAIN[sid] if r[0] <= cut]
            b = [r for r in z[sid] if r[0] <= cut]
            n_p += len(a)
            if a != b:
                bad.append(sid)
        say("未来函数（数据截到 %s）" % cut, not bad,
            "截止日以前平仓的 %d 笔、对照窗口在截止日以前的 %d 笔的对照平均、OF1 和 ML 截止日以前 %d 个组合日（真实的和随机的）、择时规则截止日以前 %d 个仓位，不一致的 %s"
            % (n_tr, n_c, n_d, n_p, bad or "没有"))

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


if WANT & {2, 3, 4, 5, 6, 7}:
    U = json.load(open(os.path.join(DATA, "universe.json")))
    META = json.load(open(os.path.join(DATA, "daily", "spot_map.json")))

    def qk(d):
        return "%04d-%02d-01" % (d.year, 3 * ((d.month - 1) // 3) + 1)

    def read_wide(path, op=gzip.open):
        with op(path, "rt") as f:
            rd = csv.reader(f)
            head = next(rd)
            rows = {r[0][:10]: [float(v) if v else None for v in r[1:]] for r in rd}
        return head[1:], rows

    SY, PR = read_wide(os.path.join(DATA, "daily", "perp_close.csv.gz"))
    SY2, SR = read_wide(os.path.join(DATA, "daily", "spot_close.csv.gz"))
    assert SY == SY2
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
    SP = [SR.get(k, [None] * len(SY)) for k in ISO]
    fcol = {s: i for i, s in enumerate(FH)}
    F = []
    for k in ISO:
        row = FR.get(k)
        F.append([(row[fcol[s]] if row is not None and s in fcol and row[fcol[s]] is not None else 0.0) for s in SY])
    QV = [[None] * len(SY) for _ in range(N)]
    NT = [[None] * len(SY) for _ in range(N)]
    TQ = [[None] * len(SY) for _ in range(N)]
    with gzip.open(os.path.join(DATA, "daily", "perp_flow.csv.gz"), "rt") as f:
        rd = csv.reader(f)
        next(rd)
        for r in rd:
            i = IDX.get(r[0])
            if i is None:
                continue
            j = J[r[1]]
            QV[i][j], NT[i][j], TQ[i][j] = float(r[3]), float(r[4]), float(r[5])
    UNI = [set(U.get(qk(d), ())) for d in DAYS]
    BV = {}
    with open(os.path.join(DATA, "bvol_daily.csv")) as f:
        rd = csv.reader(f)
        next(rd)
        for r in rd:
            BV[r[0]] = float(r[1])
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
        return len(a) == len(b) and all(x[:4] == y[:4] and all((abs(u - v) < TOL) or (u != u and v != v) for u, v in zip(x[4:], y[4:])) for x, y in zip(a, b))

    def r_ctrl(kind, seed, s, d, e, h):
        W, gap = (90, 7) if kind == "d1" else (30, 3)
        pool, val = [], []
        for u in range(e - W, e + W + 1):
            if abs(u - e) <= gap or u < 0 or u + h >= N:
                continue
            if kind == "d1":
                r = r_basket(d, u, h, full=True) if "BTCUSDT" in UNI[u] else None
            else:
                r = r_trade(s, d, u, h, full=True) if s in UNI[u] else None
            if r is not None:
                pool.append(u)
                val.append(r[0])
        if not pool:
            return float("nan")
        pick = draw(key("ctrl", seed, s, MS[e], d, h), len(pool))
        return sum(val[i] for i in pick) / len(pick)

# ---------- 2. 规则重算：OF2、OF3、V1、D1 ----------
if 2 in WANT:
    def zs(kind):
        """每个币每天的偏离（和前 30 天比，至少 20 天）。"""
        out = {}
        for j in range(len(SY)):
            v = []
            for i in range(N):
                a, b = (TQ[i][j], QV[i][j]) if kind == "share" else (QV[i][j], NT[i][j])
                v.append(a / b if a is not None and b is not None else None)
            for t in range(30, N):
                if v[t] is None:
                    continue
                w = [x for x in v[t - 30:t] if x is not None]
                if len(w) < 20:
                    continue
                m, sd = msd(w)
                if sd > 0:
                    out[(j, t)] = (v[t] - m) / sd
        return out

    def r_flow(kind, thr=2.0, hold=3):
        Zs = zs(kind)
        out = []
        for j, s in enumerate(SY):
            busy = -1
            for t in range(N):
                z = Zs.get((j, t))
                if z is None or DAYS[t] < START:
                    continue
                if kind == "share":
                    d = 1 if z >= thr else (-1 if z <= -thr else 0)
                else:
                    if z < thr or P[t][j] is None or P[t - 1][j] is None:
                        continue
                    r = P[t][j] / P[t - 1][j] - 1.0
                    d = 1 if r > 0 else (-1 if r < 0 else 0)
                if d == 0 or t <= busy or s not in UNI[t]:
                    continue
                rr = r_trade(s, d, t, hold)
                if rr is None:
                    continue
                out.append((s, t, rr[2], d, rr[0], rr[1]))
                busy = rr[2]
        return out

    def r_v1():
        out = []
        busy = -1
        for t in range(IDX["2023-06-20"], N):
            v = BV.get(ISO[t])
            if v is None:
                continue
            w = [BV[ISO[u]] for u in range(max(0, t - 90), t) if ISO[u] in BV]
            if len(w) < 60:
                continue
            q90 = statistics.quantiles(w, n=100, method="inclusive")[89]
            if v < q90 or t <= busy:
                continue
            rr = r_trade("BTCUSDT", 1, t, 7)
            if rr is None:
                continue
            out.append(("BTCUSDT", t, rr[2], 1, rr[0], rr[1]))
            busy = rr[2]
        return out

    DOM = {}
    with open(os.path.join(DATA, "dominance_daily.csv")) as f:
        for r in csv.DictReader(f):
            DOM[r["date"]] = float(r["btc_share"])

    def r_d1():
        out = []
        busy = -1
        for t in range(N):
            if DAYS[t] < START or DAYS[t] > datetime.date(2026, 5, 24):
                continue
            a, b = DOM.get(ISO[t - 1]), DOM.get(ISO[t - 31]) if t >= 31 else None
            if a is None or b is None:
                continue
            ch = a - b
            d = 1 if ch <= -0.02 else (-1 if ch >= 0.02 else 0)
            if d == 0 or t <= busy or "BTCUSDT" not in UNI[t]:
                continue
            rr = r_basket(d, t, 7)
            if rr is None:
                continue
            out.append(("BASKET", t, rr[2], d, rr[0], rr[1]))
            busy = rr[2]
        return out

    for sid, fn, kind, h in (("OF2", lambda: r_flow("share"), "x", 3), ("OF3", lambda: r_flow("size"), "x", 3), ("V1", r_v1, "x", 7), ("D1", r_d1, "d1", 7)):
        ref = fn()
        mine = [(s, MS[e], MS[x], d, g, n, r_ctrl(kind, X.SEED[sid], s, d, e, h)) for s, e, x, d, g, n in ref]
        main = sorted(MAIN[sid], key=lambda r: (r[0], r[1]))
        mine = sorted(mine, key=lambda r: (r[0], r[1]))
        dmax = max([abs(a[k] - b[k]) for a, b in zip(main, mine) for k in (4, 5, 6) if a[k] == a[k]] or [0.0])
        say("规则重算 %s" % sid, close(main, mine), "另写一遍得到 %d 笔（程序 %d 笔），每一笔的毛收益、净收益、对照平均最大相差 %.1e" % (len(mine), len(main), dmax))

# ---------- 3. 规则重算：M3 ----------
if 3 in WANT:
    DST = {2017: ("03-12", "11-05"), 2018: ("03-11", "11-04"), 2019: ("03-10", "11-03"), 2020: ("03-08", "11-01"), 2021: ("03-14", "11-07"),
           2022: ("03-13", "11-06"), 2023: ("03-12", "11-05"), 2024: ("03-10", "11-03"), 2025: ("03-09", "11-02"), 2026: ("03-08", "11-01")}
    HT = {}
    with gzip.open(os.path.join(DATA, "btc_spot_1h.csv.gz"), "rt") as f:
        rd = csv.reader(f)
        next(rd)
        TT = []
        for r in rd:
            t = int(r[0])
            HT[t] = (float(r[1]), float(r[2]))
            TT.append(t)
    fomc = [l.strip() for l in open(os.path.join(DATA, "fomc_dates.csv")).read().split()[1:]]

    def stmt(dstr):
        y = int(dstr[:4])
        a, b = DST[y]
        edt = "%d-%s" % (y, a) <= dstr < "%d-%s" % (y, b)
        dd = datetime.date.fromisoformat(dstr)
        return int(datetime.datetime(dd.year, dd.month, dd.day, 18 if edt else 19, tzinfo=datetime.timezone.utc).timestamp()) * 1000

    zi_ok, zi_n = True, 0
    try:
        import zoneinfo
        ny = zoneinfo.ZoneInfo("America/New_York")
        for dstr in fomc:
            dd = datetime.date.fromisoformat(dstr)
            t = int(datetime.datetime(dd.year, dd.month, dd.day, 14, tzinfo=ny).timestamp()) * 1000
            zi_ok &= (t == stmt(dstr) == Z.statement_ms(dd))
            zi_n += 1
    except Exception:
        zi_n = -1
    ref = []
    for dstr in fomc:
        if not ("2017-09-01" <= dstr <= "2026-10-31"):
            continue
        T = stmt(dstr)
        te, tx = T - 24 * 3600000, T - 3600000
        if te not in HT or tx not in HT:
            continue
        g = HT[tx][1] / HT[te][0] - 1.0
        lo_i, hi_i = bisect.bisect_left(TT, te - 30 * DAY_MS), bisect.bisect_right(TT, te + 30 * DAY_MS)
        pool = [u for u in range(lo_i, hi_i) if abs(TT[u] - te) > 48 * 3600000 and (TT[u] + 23 * 3600000) in HT]
        pick = draw(key("ctrlm3", X.SEED["M3"], te, 24), len(pool))
        cg = [HT[TT[pool[i]] + 23 * 3600000][1] / HT[TT[pool[i]]][0] - 1.0 for i in pick]
        ref.append(("BTCUSDT", te, tx, 1, g, g - 0.002, sum(cg) / len(cg)))
    main = MAIN["M3"]
    dmax = max([abs(a[k] - b[k]) for a, b in zip(main, ref) for k in (4, 5, 6)] or [0.0])
    say("规则重算 M3", close(main, ref) and zi_ok,
        "另写一遍得到 %d 笔（程序 %d 笔），最大相差 %.1e；夏令时用写死的表%s" % (len(ref), len(main), dmax,
                                                       ("，和 zoneinfo 换算的 %d 次公布时间全部一致" % zi_n) if zi_n > 0 else "（这台电脑上没有 zoneinfo 的时区数据，跳过这一步）"))

# ---------- 4. 规则重算：OF1、ML1、ML2 ----------
if 4 in WANT:
    def r_returns(j, t):
        a, b = P[t - 1][j], P[t][j]
        return b / a - 1.0 if a is not None and b is not None else None

    SUN = [i for i in range(N) if DAYS[i].weekday() == 6 and DAYS[i] >= START]

    def uni(i):
        return [s for s in sorted(UNI[i]) if P[i][J[s]] is not None]

    def share(j, i, look, need):
        a, b = [], []
        for t in range(max(0, i - look + 1), i + 1):
            if TQ[t][j] is not None and QV[t][j] is not None and QV[t][j] > 0:
                a.append(TQ[t][j])
                b.append(QV[t][j])
        return fs(a) / fs(b) if len(b) >= need else None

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
                r = r_returns(j, t)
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

    tab1 = {}
    for i in SUN:
        sc = {}
        for s in uni(i):
            x = share(J[s], i, 7, 5)
            if x is not None:
                sc[s] = x
        tab1[i] = sc
    lo1 = DAYS[min(tab1)]
    mine = r_portfolio(tab1, lo=lo1)
    cm = [0.0] * len(mine)
    for k in range(20):
        for q, (dd, x) in enumerate(r_portfolio(tab1, X.SEED["OF1"] * 100 + k, lo=lo1)):
            cm[q] += x
    cm = [x / 20.0 for x in cm]
    main = MAIN["OF1"]
    dmax = max(max(abs(a[1] - b[1]), abs(a[2] - c)) for a, b, c in zip(main, mine, cm))
    say("规则重算 OF1", len(main) == len(mine) and all(a[0] == b[0] for a, b in zip(main, mine)) and dmax < TOL,
        "%d 天的组合收益和 20 个随机组合的平均，最大相差 %.1e" % (len(mine), dmax))

    # ML 的特征
    def r_raw(i):
        us = uni(i)
        rets = {s: [r_returns(J[s], t) for t in range(i - 59, i + 1)] for s in us}
        mk = []
        for k in range(60):
            v = [rets[s][k] for s in us if rets[s][k] is not None]
            mk.append(sum(v) / len(v) if v else None)
        out = {}
        for s in us:
            j = J[s]
            f = {}
            for k, nm in ((7, "r7"), (28, "r28"), (84, "r84")):
                f[nm] = P[i][j] / P[i - k][j] - 1.0 if i - k >= 0 and P[i - k][j] is not None else None
            w = [r_returns(j, t) for t in range(i - 29, i + 1)]
            w = [x for x in w if x is not None]
            if len(w) >= 20:
                m, sd = msd(w)
                f["vol30"] = sd
                mm = sum(w) / len(w)
                m2 = sum((x - mm) ** 2 for x in w) / len(w)
                m3 = sum((x - mm) ** 3 for x in w) / len(w)
                f["skew30"] = m3 / m2 ** 1.5 if m2 > 0 else None
                f["max30"] = max(w)
            else:
                f["vol30"] = f["skew30"] = f["max30"] = None
            xs = [(rets[s][k], mk[k]) for k in range(60) if rets[s][k] is not None and mk[k] is not None]
            if len(xs) >= 40:
                ax = sum(a for a, b in xs) / len(xs)
                bx = sum(b for a, b in xs) / len(xs)
                vv = sum((b - bx) ** 2 for a, b in xs)
                f["beta60"] = sum((a - ax) * (b - bx) for a, b in xs) / vv if vv > 0 else None
            else:
                f["beta60"] = None
            f["fund7"] = fs([F[t][j] for t in range(i - 6, i + 1)])
            b = P[i][j] / (SP[i][j] * META["mult"][s]) - 1.0 if SP[i][j] is not None else None
            f["basis"] = b if b is not None and abs(b) <= 0.05 else None
            q7 = [QV[t][j] for t in range(i - 6, i + 1) if QV[t][j] is not None]
            q28 = [QV[t][j] for t in range(i - 27, i + 1) if QV[t][j] is not None]
            f["vchg"] = (fs(q7) / len(q7)) / (fs(q28) / len(q28)) if len(q7) >= 5 and len(q28) >= 20 else None
            f["taker7"] = share(j, i, 7, 5)
            il = []
            for t in range(i - 29, i + 1):
                r = r_returns(j, t)
                if r is not None and QV[t][j] is not None and QV[t][j] > 0:
                    il.append(abs(r) / QV[t][j])
            f["illiq"] = fs(il) / len(il) if len(il) >= 20 else None
            out[s] = f
        return out

    def r_rank(vals):
        v = {s: x for s, x in vals.items() if x is not None}
        m = len(v)
        if m <= 1:
            return {s: 0.0 for s in v}
        srt = sorted(v.values())
        out = {}
        for s, x in v.items():
            lo_, hi_ = bisect.bisect_left(srt, x), bisect.bisect_right(srt, x)
            avg_rank = (lo_ + 1 + hi_) / 2.0
            out[s] = (avg_rank - 1) / (m - 1) - 0.5
        return out

    Xd = X.daily()
    weeks = Z.ml_dataset(Xd)
    feat_bad, rank_bad, nfeat = 0, 0, 0
    worst = 0.0
    for w in weeks:
        i = w["i"]
        raw = r_raw(i)
        assert sorted(raw) == w["coins"]
        for c, nm in enumerate(Z.FEATS):
            rk = r_rank({s: raw[s][nm] for s in w["coins"]})
            for r, s in enumerate(w["coins"]):
                a, b = raw[s][nm], w["raw"][s][nm]
                nfeat += 1
                if a is None:
                    feat_bad += int(b == b)
                elif b != b:
                    feat_bad += 1
                else:
                    rel = abs(a - b) / max(1e-12, abs(a))
                    worst = max(worst, rel)
                    feat_bad += int(rel > 1e-9)
                rank_bad += int(abs(rk.get(s, 0.0) - w["X"][r, c]) > 1e-12)
    say("规则重算 ML 的特征", feat_bad == 0 and rank_bad == 0,
        "%d 周、%d 个特征值：原始值不一致的 %d 个（最大相对差 %.1e），排名不一致的 %d 个" % (len(weeks), nfeat, feat_bad, worst, rank_bad))

    # ML1：另解一遍
    tab, _ = X.table(X.BY_ID["ML1"])
    p = len(Z.FEATS)
    diffs, sel_bad, nw = 0.0, 0, 0
    labeled = []
    for k, w in enumerate(weeks):
        if len(labeled) >= 52:
            Xs = np.concatenate([weeks[q]["X"][np.isfinite(weeks[q]["y"])] for q in labeled])
            ys = np.concatenate([weeks[q]["y"][np.isfinite(weeks[q]["y"])] for q in labeled])
            A = Xs.T @ Xs + 0.01 * len(ys) * np.eye(p)
            beta = np.linalg.solve(A, Xs.T @ ys)
            pr = w["X"] @ beta
            sc = tab[w["i"]]
            mine_sc = {s: float(pr[r]) for r, s in enumerate(w["coins"])}
            diffs = max(diffs, max(abs(mine_sc[s] - sc[s]) for s in sc))
            o1 = sorted(sc, key=lambda s: (sc[s], s))
            o2 = sorted(mine_sc, key=lambda s: (mine_sc[s], s))
            sel_bad += int(set(o1[:3]) != set(o2[:3]) or set(o1[-3:]) != set(o2[-3:]))
            nw += 1
        if np.isfinite(w["y"]).any():
            labeled.append(k)
    say("规则重算 ML1（岭回归）", nw == len(tab) and diffs < 1e-9 and sel_bad == 0,
        "%d 周：用 numpy.linalg.solve 另解，分数最大相差 %.1e，选中的多空币不一样的周 %d 个" % (nw, diffs, sel_bad))

    # ML2：纯 Python 的梯度提升树
    def py_gbm(Xs, ys, grid, n_trees=100, depth=2, lr=0.05, min_leaf=50):
        n, pp = len(ys), len(Xs[0])
        bins = [[bisect.bisect_left(grid[f], Xs[r][f]) for f in range(pp)] for r in range(n)]
        Fv = [0.0] * n
        trees = []

        def best(idx, res):
            m = len(idx)
            if m < 2 * min_leaf:
                return None
            bst = None
            for f in range(pp):
                nb = len(grid[f])
                cnt = [0] * nb
                sm = [0.0] * nb
                for r in idx:
                    b = bins[r][f]
                    cnt[b] += 1
                    sm[b] += res[r]
                cc, cs = 0, 0.0
                cum_c, cum_s = [], []
                for b in range(nb):
                    cc += cnt[b]
                    cs += sm[b]
                    cum_c.append(cc)
                    cum_s.append(cs)
                tot = cum_s[-1]
                gbest, kbest = None, None
                for b in range(nb - 1):
                    nL = cum_c[b]
                    nR = m - nL
                    if cnt[b] == 0 or nL < min_leaf or nR < min_leaf:
                        continue
                    sL = cum_s[b]
                    sR = tot - sL
                    g = sL * sL / nL + sR * sR / nR - tot * tot / m
                    if gbest is None or g > gbest:
                        gbest, kbest = g, b
                if gbest is not None and gbest > 0 and (bst is None or gbest > bst[0]):
                    bst = (gbest, f, kbest)
            return bst

        def node(idx, res, dep, leaves):
            sp = best(idx, res) if dep > 0 else None
            if sp is None:
                val = lr * (fs([res[r] for r in idx]) / len(idx))
                leaves.append((idx, val))
                return ("leaf", val)
            _, f, k = sp
            L = [r for r in idx if bins[r][f] <= k]
            R = [r for r in idx if bins[r][f] > k]
            return ("split", f, float(grid[f][k]), node(L, res, dep - 1, leaves), node(R, res, dep - 1, leaves))

        for _ in range(n_trees):
            res = [ys[r] - Fv[r] for r in range(n)]
            leaves = []
            trees.append(node(list(range(n)), res, depth, leaves))
            for idx, val in leaves:
                for r in idx:
                    Fv[r] += val
        return trees

    def py_pred(trees, x):
        acc = 0.0
        for t in trees:
            while t[0] == "split":
                t = t[3] if x[t[1]] <= t[2] else t[4]
            acc += t[1]
        return acc

    tab2, _ = X.table(X.BY_ID["ML2"])
    grid = [list(g) for g in Z.feature_grid(weeks)]
    labeled = [k for k, w in enumerate(weeks) if np.isfinite(w["y"]).any()]
    pred_weeks = [k for k in range(len(weeks)) if weeks[k]["i"] in tab2]
    pick_w = [pred_weeks[0], pred_weeks[len(pred_weeks) // 2], pred_weeks[-1]]
    gd = 0.0
    for k in pick_w:
        use = [q for q in labeled if q < k]
        Xs, ys = [], []
        for q in use:
            wq = weeks[q]
            for r in range(len(wq["coins"])):
                if wq["y"][r] == wq["y"][r]:
                    Xs.append([float(v) for v in wq["X"][r]])
                    ys.append(float(wq["y"][r]))
        trees = py_gbm(Xs, ys, grid)
        w = weeks[k]
        for r, s in enumerate(w["coins"]):
            gd = max(gd, abs(py_pred(trees, [float(v) for v in w["X"][r]]) - tab2[w["i"]][s]))
    say("规则重算 ML2（梯度提升树）", gd < 1e-12,
        "纯 Python 另写一遍，抽 %s 这 3 周重新训练（每次 %d 到 %d 个样本），分数最大相差 %.1e" % (
            "、".join(str(Xd.days[weeks[k]["i"]].date()) for k in pick_w),
            sum(np.isfinite(weeks[q]["y"]).sum() for q in labeled if q < pick_w[0]),
            sum(np.isfinite(weeks[q]["y"]).sum() for q in labeled if q < pick_w[-1]), gd))

# ---------- 5. 规则重算：择时规则 ----------
if 5 in WANT:
    SC = {}
    with open(os.path.join(DATA, "btc_spot_daily.csv")) as f:
        rd = csv.reader(f)
        next(rd)
        for r in rd:
            SC[r[0]] = float(r[1])
    sdays = sorted(SC)
    RET = {sdays[k]: SC[sdays[k]] / SC[sdays[k - 1]] - 1.0 for k in range(1, len(sdays))}
    MAC = {"real10y": [], "real5y": [], "broad_usd": []}
    with open(os.path.join(DATA, "macro_daily.csv")) as f:
        for r in csv.DictReader(f):
            for c in MAC:
                if r[c]:
                    MAC[c].append((r["date"], float(r[c])))
    FNG = []
    if "S1" in TI:
        with open(os.path.join(DATA, "fng_daily.csv")) as f:
            rd = csv.reader(f)
            next(rd)
            for r in rd:
                FNG.append((r[0], float(r[1])))
    FNGD = dict(FNG)

    def minus(dstr, k):
        return (datetime.date.fromisoformat(dstr) - datetime.timedelta(days=k)).isoformat()

    def asof(ser, dstr):
        """日期 ≤ dstr 的最后一个观测的位置。"""
        ds = [a for a, b in ser]
        return bisect.bisect_right(ds, dstr) - 1

    def r_m1(days, lag=1):
        ser = MAC["real10y"]
        out = []
        for dd in days:
            q = asof(ser, minus(dd, lag))
            out.append(1.0 if q - 20 >= 0 and ser[q][1] < ser[q - 20][1] else 0.0)
        return out

    def r_m2(days, lag=10):
        ser = MAC["broad_usd"]
        out = []
        for dd in days:
            q = asof(ser, minus(dd, lag))
            if q - 49 < 0:
                out.append(0.0)
                continue
            out.append(1.0 if ser[q][1] < fs([ser[k][1] for k in range(q - 49, q + 1)]) / 50 else 0.0)
        return out

    def r_s1(days, lag=0):
        out, st = [], 0.0
        for dd in days:
            v = FNGD.get(minus(dd, lag))
            if v is not None:
                if st == 0.0 and v <= 25:
                    st = 1.0
                elif st == 1.0 and v >= 76:
                    st = 0.0
            out.append(st)
        return out

    def r_v2(days, lag=1):
        b0 = min(BV)
        cal = []
        d = datetime.date.fromisoformat(b0)
        last = None
        BF = {}
        while d.isoformat() <= sdays[-1]:
            k = d.isoformat()
            if k in BV:
                last = BV[k]
            BF[k] = last
            d += datetime.timedelta(days=1)
        out = []
        for dd in days:
            q = minus(dd, lag)
            if q < b0:
                out.append(0.0)
                continue
            k = sdays.index(q)
            w = [RET[sdays[u]] for u in range(k - 29, k + 1)]
            rv = msd(w)[1] * math.sqrt(365.0) * 100.0
            out.append(1.0 if BF[q] - rv > 0 else 0.0)
        return out

    def r_net(pos, days):
        out, prev = [], 0.0
        for p_, dd in zip(pos, days):
            out.append(prev * RET[dd] - 0.001 * abs(p_ - prev))
            prev = p_
        return out

    def ols_matrix(y, x, lags=10):
        """第九轮的写法：numpy 的最小二乘和矩阵乘法。"""
        y, x = np.asarray(y), np.asarray(x)
        A = np.column_stack([np.ones(len(x)), x])
        b = np.linalg.lstsq(A, y, rcond=None)[0]
        u = y - A @ b
        Xu = A * u[:, None]
        S = Xu.T @ Xu
        for k in range(1, lags + 1):
            G = Xu[k:].T @ Xu[:-k]
            S += (1.0 - k / (lags + 1.0)) * (G + G.T)
        Xi = np.linalg.inv(A.T @ A)
        V = Xi @ S @ Xi
        return b[0], b[1], b[0] / math.sqrt(V[0, 0])

    try:
        import statsmodels.api as sm
    except Exception:
        sm = None
    fns = {"V2": r_v2, "M1": r_m1, "M2": r_m2, "S1": r_s1}
    for sid in TI:
        sp = X.BY_ID[sid]
        lo, hi, _ = X.period(sp)
        days = [k for k in sdays if lo.date().isoformat() <= k <= hi.date().isoformat()]
        pos = fns[sid](days)
        main = MAIN[sid]
        same_pos = [a[1] for a in main] == pos and [a[0] for a in main] == days
        net = r_net(pos, days)
        ret = [RET[dd] for dd in days]
        B = X.spot()
        zd = B.days[(B.days >= lo) & (B.days <= hi)]
        znet = Z.net_returns(np.array([a[1] for a in main]), B.ret.reindex(zd).values)
        dn = max(abs(a - b) for a, b in zip(net, znet))
        a1, b1, t1 = Z.ols_alpha(znet, B.ret.reindex(zd).values)
        a2, b2, t2 = ols_matrix(net, ret)
        extra = ""
        ok_sm = True
        if sm is not None:
            fit = sm.OLS(np.asarray(net), sm.add_constant(np.asarray(ret))).fit(cov_type="HAC", cov_kwds=dict(maxlags=10, use_correction=False))
            ok_sm = abs(fit.params[0] - a1) < 1e-12 and abs(fit.tvalues[0] - t1) < 1e-6
            extra = "，statsmodels 的 t %.6f" % fit.tvalues[0]
        rng = np.random.default_rng(key("shift", sid))
        n = len(pos)
        ks = sorted(rng.choice(np.arange(180, n - 180 + 1), size=41, replace=False).tolist())
        pv, ns, real, al = Z.shift_test(np.array(pos), np.array(ret), full=True)
        sd_max = 0.0
        for kk in ks:
            q = pos[-kk:] + pos[:-kk]
            nn = r_net(q, days)
            mx = sum(ret) / n
            mn = sum(nn) / n
            bb = sum((r - mx) * (v - mn) for r, v in zip(ret, nn)) / sum((r - mx) ** 2 for r in ret)
            sd_max = max(sd_max, abs((mn - bb * mx) - al[kk - 180]))
        say("规则重算 %s" % sid, same_pos and dn < 1e-15 and abs(a1 - a2) < 1e-12 and abs(t1 - t2) < 1e-6 and ok_sm and sd_max < 1e-12,
            "%d 天的仓位一致（满仓 %d 天），净收益最大相差 %.1e；择时超额的 t %.6f（矩阵写法 %.6f%s）；平移检验抽 41 种，超额最大相差 %.1e" % (
                n, int(sum(pos)), dn, t1, t2, extra, sd_max))

# ---------- 6. 规则核对 ----------
if 6 in WANT:
    bad = []
    Xd = X.daily()
    for sid in ["OF2", "OF3", "V1", "D1"]:
        sp = X.BY_ID[sid]
        tr = X.run(sp)
        dbg = []
        X.controls(sp, tr, debug=dbg)
        W, gap = (90, 7) if sid == "D1" else (30, 3)
        for s, g in tr.groupby("sym"):
            g = g.sort_values("e")
            if (g.e.values[1:] <= g.x.values[:-1]).any():
                bad.append(sid + " 重叠")
            if s != "BASKET" and not all(s in Xd.member[e] for e in g.e):
                bad.append(sid + " 不在币池")
        for dct in dbg:
            k = dct["k"]
            e, h, s, d = int(tr.e.iloc[k]), int(tr.hold.iloc[k]), tr.sym.iloc[k], int(tr.d.iloc[k])
            u = dct["u"]
            if len(set(u)) != len(u) or any(abs(v - e) <= gap or abs(v - e) > W for v in u):
                bad.append(sid + " 对照窗口")
            if s != "BASKET" and any(s not in Xd.member[v] or not np.isfinite(Xd.P[v + h, Xd.col[s]]) for v in u):
                bad.append(sid + " 对照没拿满")
    tr = X.run(X.BY_ID["M3"])
    dbg = []
    X.controls(X.BY_ID["M3"], tr, debug=dbg)
    H = X.hourly()
    for dct in dbg:
        te = int(tr.t_e.iloc[dct["k"]])
        if len(set(dct["u"])) != len(dct["u"]) or any(abs(v - te) <= 48 * Z.H1 or abs(v - te) > 30 * DAY_MS for v in dct["u"]):
            bad.append("M3 对照窗口")
    if not all(int(r.t_x) - int(r.t_e) == 23 * Z.H1 for r in tr.itertuples()):
        bad.append("M3 拿的根数")
    wk = 0
    for sid in PO:
        tab, _ = X.table(X.BY_ID[sid])
        for i, sc in tab.items():
            if not set(sc) <= set(Xd.member[i]):
                bad.append(sid + " 不在币池")
            wk += 1
    weeks = Z.ml_dataset(Xd)
    first = min(X.table(X.BY_ID["ML1"])[0])
    n_lab_before = sum(1 for w in weeks if w["i"] < first and np.isfinite(w["y"]).any())
    if n_lab_before != 52:
        bad.append("ML 开始的那一周之前不是 52 周")
    if any(w["i"] + 7 < Xd.n and not np.isfinite(w["y"]).any() for w in weeks):
        bad.append("ML 有一周没有标签")
    B = X.spot()
    for sid in TI:
        sp = X.BY_ID[sid]
        lo, hi, _ = X.period(sp)
        days = B.days[(B.days >= lo) & (B.days <= hi)]
        pos = X.timing_pos(sp, days)
        if not set(np.unique(pos)) <= {0.0, 1.0}:
            bad.append(sid + " 仓位")
    k = Z.asof_values(B.usd, B.days, 10)
    lagd = (B.days - B.usd.index[np.maximum(k, 0)])[k >= 0].days
    if (lagd < 10).any():
        bad.append("M2 用了 10 天以内的美元指数")
    net, gross, info = X.run(X.BY_ID["OF1"])
    say("规则核对", not bad, "事件类的持仓不重叠、都在币池里、对照都在窗口里并避开了真实交易、拿满、没有重复；M3 每笔拿 24 根；%d 个组合周都在币池里；"
        "ML 从第 53 周开始、每一周都只用之前的周；择时仓位只有 0 和 1；M2 用的美元指数最近的也在 %d 天以前。问题：%s" % (wk, int(lagd.min()), bad or "没有"))

# ---------- 7. 安慰剂 ----------
if 7 in WANT:
    Xd = X.daily()
    ts = []
    for sid in ["OF2", "OF3"]:
        sp = X.BY_ID[sid]
        tr = X.run(sp)
        dbg = []
        X.controls(sp, tr, debug=dbg)
        pools = {}
        for dct in dbg:
            k = dct["k"]
            e, h, s, d = int(tr.e.iloc[k]), int(tr.hold.iloc[k]), tr.sym.iloc[k], int(tr.d.iloc[k])
            pool, val = [], []
            for u in range(e - 30, e + 31):
                if abs(u - e) <= 3 or u < 0 or u + h >= Xd.n or not Z.in_u(Xd, s, u):
                    continue
                r = Z.trade_daily(Xd, s, d, u, h, full=True)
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
        "OF2、OF3 各 25 次：t 平均 %+.2f，标准差 %.2f，|t| ≥ 2 的占 %.0f%%" % (ts.mean(), ts.std(), 100 * (np.abs(ts) >= 2).mean()))
    tp = []
    for sid in ["OF1", "ML1"]:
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
        "OF1、ML1 各 15 次：t 平均 %+.2f，标准差 %.2f" % (tp.mean(), tp.std()))
    B = X.spot()
    tt, pp = [], []
    for sid in ["M1", "S1" if "S1" in TI else "M2"]:
        sp = X.BY_ID[sid]
        lo, hi, _ = X.period(sp)
        days = B.days[(B.days >= lo) & (B.days <= hi)]
        ret = B.ret.reindex(days).values
        real = X.timing_pos(sp, days)
        sw = max(1, int(np.abs(np.diff(real)).sum()))
        stay = 1.0 - sw / len(real)
        for rep in range(20):
            rng = np.random.default_rng(key("placebo_t", sid, rep))
            q = np.zeros(len(days))
            st = float(rng.integers(0, 2))
            for t in range(len(days)):
                if rng.random() > stay:
                    st = 1.0 - st
                q[t] = st
            net = Z.net_returns(q, ret)
            tt.append(Z.ols_alpha(net, ret)[2])
            pp.append(Z.shift_test(q, ret)[0])
    tt, pp = np.array(tt), np.array(pp)
    say("安慰剂（择时规则：和价格无关的随机仓位）", abs(tt.mean()) < 0.6 and 0.6 < tt.std() < 1.4 and 0.3 < pp.mean() < 0.7,
        "按 M1、%s 的换仓频率各 20 次：t 平均 %+.2f，标准差 %.2f；平移检验的 p 平均 %.2f，p ≤ 0.05 的占 %.0f%%" % (
            "S1" if "S1" in TI else "M2", tt.mean(), tt.std(), pp.mean(), 100 * (pp <= 0.05).mean()))

if "S1" not in TI:
    print("（没有 data/fng_daily.csv，跳过了 S1：恐惧贪婪指数不随仓库公开，先运行 py download_data.py fng 和 py build_data.py fng）")
print("全部通过" if ok_all else "有没通过的项", flush=True)
