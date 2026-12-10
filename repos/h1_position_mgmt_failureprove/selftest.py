# -*- coding: utf-8 -*-
"""
第十三轮自检。用法：py selftest.py            全部（约 4 分钟）
                    py selftest.py 1 3        只跑指定的几项（1 到 5）
1. 未来函数：把数据截短到某一天，截止日 3 天以前的结果（E3–E6 已经平仓的交易、E1 和 E2 每天的组合收益）必须和用全部数据算的完全一样。
2. 打乱 K 线顺序：每一块里，用同一个排列、最直接的乘法一根一根把四个比例（开盘 ÷ 上一根收盘、最高 ÷ 开盘、最低 ÷ 开盘、收盘 ÷ 开盘）连起来，
   必须和程序打乱后的价格一致；块的最后一根收盘价和真实的一样；ATR 是在打乱后的价格上重新算的。
3. 规则重算：不用 numpy 和 pandas，直接读 CSV，另写一遍 6 个候选（网格、马丁格尔每天的组合收益；E3–E6 每一笔的净 R，B 组两个版本都算），必须一致。
   随机进场的时刻和方向用程序抽好的（随机数生成器本身不重写）。
4. 安慰剂（E3）：拿一次打乱后的 K 线当“真实的”，再和另外几次打乱比，“超出打乱的部分”的 t 应该以 0 为中心、标准差约 1。
5. 安慰剂（E1、E2）：同上。机器人的日度 t 偏保守（季度末价格相同，日度的波动在季度里互相抵消，标准差远小于 1），这里只要求它不会把“显著”放大。
"""
import csv
import datetime
import gzip
import json
import os
import pickle
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = "specs13" if os.path.exists(os.path.join(HERE, "specs13.py")) else "specs"
SIMM = "sim13" if os.path.exists(os.path.join(HERE, "sim13.py")) else "sim"
IDS = ["E1", "E2", "E3", "E4", "E5", "E6"]


def dump_real(X):
    out = {}
    for sid in ("E1", "E2"):
        s = X.run_bot(X.BY_ID[sid]["kind"])
        out[sid] = [(str(k.date()), float(v)) for k, v in s.items()]
    for sid in ("E3", "E4", "E5", "E6"):
        tr = X.run_entries(X.BY_ID[sid])
        out[sid] = tr[["sym", "t_e", "t_x", "d", "R_gross", "R_net"]].values.tolist()
        if sid != "E3":
            b = X.run_entries(X.BY_ID[sid], base=True)
            out[sid + "b"] = b[["sym", "t_e", "t_x", "d", "R_gross", "R_net"]].values.tolist()
    return out


if len(sys.argv) > 2 and sys.argv[1] == "dump":
    X = __import__(MOD)
    pickle.dump(dump_real(X), open(sys.argv[2], "wb"))
    sys.exit(0)

import numpy as np          # noqa: E402
import pandas as pd         # noqa: E402

X = __import__(MOD)
Z = __import__(SIMM)
G = X.G
WANT = set(int(a) for a in sys.argv[1:] if a.isdigit()) or {1, 2, 3, 4, 5}
ok_all = True


def say(name, ok, detail):
    global ok_all
    ok_all &= bool(ok)
    print("%s  %s：%s" % ("通过" if ok else "没通过", name, detail), flush=True)


MAIN = dump_real(X) if (1 in WANT or 3 in WANT) else None

# ---------- 1. 未来函数 ----------
if 1 in WANT:
    for cut in ("2022-06-30", "2025-03-31"):
        tmp = os.path.join(HERE, "_cut.pkl")
        subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), "dump", tmp], check=True, env=dict(os.environ, R10_END=cut))
        z = pickle.load(open(tmp, "rb"))
        os.remove(tmp)
        lim = (pd.Timestamp(cut) - pd.Timedelta(days=3))
        lim_ms = lim.value // 10 ** 6
        bad, n = [], 0
        for key, rows in MAIN.items():
            if key in ("E1", "E2"):
                a = [r for r in rows if r[0] < str(lim.date())]
                b = [r for r in z[key] if r[0] < str(lim.date())]
                n += len(a)
                same = len(a) == len(b) and all(x[0] == y[0] and abs(x[1] - y[1]) < 1e-12 for x, y in zip(a, b))
            else:
                a = [tuple(r) for r in rows if r[2] < lim_ms]
                b = [tuple(r) for r in z[key] if r[2] < lim_ms]
                n += len(a)
                same = a == b
            if not same:
                bad.append(key)
        say("未来函数（数据截到 %s）" % cut, not bad, "截止日 3 天以前的 %d 个结果（交易和每天的组合收益），不一致的 %s" % (n, bad or "没有"))

# ---------- 2. 打乱 K 线顺序 ----------
if 2 in WANT:
    bad = nb = 0
    for k in range(X.K_SHUF):
        for S, R in zip(X.SERIES, X.shuf_series(k)):
            q = Z.quarter_id(S.t)
            cut_ = np.r_[0, np.flatnonzero(np.diff(q)) + 1, S.n]
            gap = [1.0] + [S.o[i] / S.c[i - 1] for i in range(1, S.n)]
            for a, b in zip(cut_[:-1], cut_[1:]):
                nb += 1
                # 同一个种子抽出同一个排列，再用最直接的乘法一根一根连起来
                perm = np.random.default_rng(Z._key("shuf", k, S.sym, int(S.t[0]), int(S.t[a]))).permutation(b - a).tolist()
                assert sorted(perm) == list(range(b - a))
                prev = S.c[a - 1] if a > 0 else S.o[0]
                ok = True
                for i in range(a, b):
                    j = a + perm[i - a]
                    O = prev * gap[j]
                    H, L, C = O * S.h[j] / S.o[j], O * S.l[j] / S.o[j], O * S.c[j] / S.o[j]
                    if not all(abs(u / v - 1) < 1e-9 for u, v in ((O, R.o[i]), (H, R.h[i]), (L, R.l[i]), (C, R.c[i]))):
                        ok = False
                        break
                    prev = C
                ok = ok and abs(R.c[b - 1] / S.c[b - 1] - 1) < 1e-9
                bad += int(not ok)
            bad += int(not np.allclose(R.atr, G.wilder_atr(R.h, R.l, R.c), equal_nan=True))
    say("打乱 K 线顺序", bad == 0, "%d 次打乱、%d 个块：按同一个排列一根一根重连的价格和程序一致、块末收盘价和真实的一样，不一致的 %d 个" % (X.K_SHUF, nb, bad))

# ---------- 3. 规则重算（不用 numpy、pandas） ----------
if 3 in WANT:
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
                rows.append((int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4])))
        segs, cur = [], [rows[0]]
        for r in rows[1:]:
            if r[0] - cur[-1][0] > 86400000:
                segs.append(cur)
                cur = []
            cur.append(r)
        segs.append(cur)
        return segs

    def prep(sym, rows):
        t = [r[0] for r in rows]; o = [r[1] for r in rows]; h = [r[2] for r in rows]; l = [r[3] for r in rows]; c = [r[4] for r in rows]
        n = len(t)
        atr = [None] * n
        tr = [h[0] - l[0]] + [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])) for i in range(1, n)]
        if n >= 14:
            a = sum(tr[:14]) / 14.0
            atr[13] = a
            for i in range(14, n):
                a = (a * 13 + tr[i]) / 14.0
                atr[i] = a
        inu, fh, qk, day = [], [], [], []
        for ti in t:
            dt = datetime.datetime.fromtimestamp(ti / 1000.0, datetime.timezone.utc)
            q = "%04d-%02d-01" % (dt.year, (dt.month - 1) // 3 * 3 + 1)
            qk.append(q)
            inu.append(sym in U.get(q, []))
            fh.append(FUND.get(dt.strftime("%Y-%m-%d"), {}).get(sym, 0.0) / 24.0)
            day.append(dt.strftime("%Y-%m-%d"))
        return dict(sym=sym, t=t, o=o, h=h, l=l, c=c, atr=atr, inu=inu, fh=fh, q=qk, day=day, n=n)

    SEGS = []
    for sym in sorted(f.split(".")[0] for f in os.listdir(os.path.join(DATA, "h1"))):
        for rows in segments(sym):
            SEGS.append(prep(sym, rows))

    def blocks(P):
        out, i = [], 0
        while i < P["n"]:
            if not P["inu"][i]:
                i += 1
                continue
            j = i
            while j + 1 < P["n"] and P["q"][j + 1] == P["q"][i] and P["inu"][j + 1]:
                j += 1
            out.append((i, j + 1))
            i = j + 1
        return out

    def walk(P, i):
        o, h, l, c = P["o"][i], P["h"][i], P["l"][i], P["c"][i]
        return [o, l, h, c] if c >= o else [o, h, l, c]

    def grid_pure(P, a, b):
        N, step = 10, 0.01
        P0 = P["o"][a]
        unit = 0.1 / P0
        lev = {k: P0 * (1.0 + step) ** k for k in range(-N - 1, N + 2)}
        cash, held, g = 1.0, 0, 0
        eq = []
        for i in range(a, b):
            w = walk(P, i)
            for s in range(3):
                if w[s + 1] < w[s]:
                    while g > -N and w[s + 1] <= lev[g - 1]:
                        cash -= unit * lev[g - 1] * 1.0002
                        held += 1
                        g -= 1
                elif w[s + 1] > w[s]:
                    while g < N and w[s + 1] >= lev[g + 1]:
                        cash += unit * lev[g + 1] * 0.9998
                        held -= 1
                        g += 1
            cash -= held * unit * P["c"][i] * P["fh"][i]
            if i == b - 1:
                cash += held * unit * P["c"][i] - abs(held) * unit * P["c"][i] * 0.001
                held = 0
            eq.append(cash + held * unit * P["c"][i])
        return eq

    def dca_pure(P, a, b):
        base = 1.0 / 63.0
        cash = 1.0
        coins = paid = 0.0
        used, lastp, target = 0, None, None
        live, new = False, True
        eq = []
        for i in range(a, b):
            if new:
                px = P["o"][i]
                coins, paid, used, lastp = base / px, base, 0, px
                cash -= base * 1.001
                target = px * 1.015
                live, new = True, False
            if live:
                w = walk(P, i)
                for s in range(3):
                    if w[s + 1] < w[s]:
                        while used < 5 and w[s + 1] <= lastp * 0.98:
                            px = lastp * 0.98
                            amt = base * 2 ** (used + 1)
                            coins += amt / px
                            paid += amt
                            cash -= amt * 1.0002
                            used += 1
                            lastp = px
                            target = paid / coins * 1.015
                    elif w[s + 1] > w[s] and w[s + 1] >= target:
                        cash += coins * max(target, w[s]) * 0.9998
                        coins = paid = 0.0
                        live = False
                        if i + 1 < b:
                            new = True
                        break
            if coins:
                cash -= coins * P["c"][i] * P["fh"][i]
            if i == b - 1 and coins:
                cash += coins * P["c"][i] * 0.999
                coins = paid = 0.0
            eq.append(cash + coins * P["c"][i])
        return eq

    def bots_pure(fn):
        acc = {}
        for P in SEGS:
            for a, b in blocks(P):
                eq = fn(P, a, b)
                prev = 1.0
                for k in range(len(eq)):
                    i = a + k
                    if k == len(eq) - 1 or P["day"][i + 1] != P["day"][i]:
                        s = acc.setdefault(P["day"][i], [0.0, 0])
                        s[0] += eq[k] - prev
                        s[1] += 1
                        prev = eq[k]
        return {d: v[0] / v[1] for d, v in acc.items()}

    for sid, fn in (("E1", grid_pure), ("E2", dca_pure)):
        a = bots_pure(fn)
        b = {d: v for d, v in MAIN[sid] if d in a}
        same = len(a) == len(b) and all(abs(a[d] - b[d]) < 1e-12 for d in a) and all(v == 0.0 for d, v in MAIN[sid] if d not in a)
        say("规则重算 %s" % sid, same, "另写的循环算出 %d 天的组合收益，和程序逐天比较" % len(a))

    def fav(d, x, y):
        return max(x, y) if d > 0 else min(x, y)

    def trail_pure(P, e, d, A):
        o, h, l, c, atr = P["o"], P["h"], P["l"], P["c"], P["atr"]
        E = o[e]
        st = E - d * 3 * A
        end = min(e + 479, P["n"] - 1)
        for i in range(e, end + 1):
            if i > e and (o[i] <= st if d > 0 else o[i] >= st):
                return [(1.0, i, o[i], "stop")]
            if (l[i] <= st) if d > 0 else (h[i] >= st):
                return [(1.0, i, st, "stop")]
            st = fav(d, st, c[i] - d * 3 * atr[i])
        return [(1.0, end, c[end], "time" if end == e + 479 else "end")]

    def be_pure(P, e, d, A, use):
        o, h, l, c = P["o"], P["h"], P["l"], P["c"]
        E = o[e]
        st, tg = E - d * A, E + d * 2 * A
        armed = None
        end = min(e + 47, P["n"] - 1)
        for i in range(e, end + 1):
            if armed is not None and i >= armed:
                st = E
            if i > e:
                if (o[i] <= st) if d > 0 else (o[i] >= st):
                    return [(1.0, i, o[i], "stop")]
                if (o[i] >= tg) if d > 0 else (o[i] <= tg):
                    return [(1.0, i, o[i], "target")]
            if (l[i] <= st) if d > 0 else (h[i] >= st):
                return [(1.0, i, st, "stop")]
            if (h[i] >= tg) if d > 0 else (l[i] <= tg):
                return [(1.0, i, tg, "target")]
            if use and armed is None and d * (c[i] - E) >= A:
                armed = i + 1
        return [(1.0, end, c[end], "time" if end == e + 47 else "end")]

    def partial_pure(P, e, d, A, use):
        o, h, l, c = P["o"], P["h"], P["l"], P["c"]
        E = o[e]
        st, t1, t2 = E - d * A, E + d * A, E + d * 2 * A
        left, got1, armed = 1.0, not use, None
        out = []
        end = min(e + 47, P["n"] - 1)
        beyond = lambda x, lvl: (x >= lvl) if d > 0 else (x <= lvl)
        for i in range(e, end + 1):
            if armed is not None and i >= armed:
                st = E
                armed = None
            if i > e:
                if (o[i] <= st) if d > 0 else (o[i] >= st):
                    out.append((left, i, o[i], "stop"))
                    return out
                if not got1 and beyond(o[i], t1):
                    out.append((0.5, i, o[i], "target1"))
                    left -= 0.5
                    got1, armed = True, i + 1
                if beyond(o[i], t2):
                    out.append((left, i, o[i], "target"))
                    return out
            if (l[i] <= st) if d > 0 else (h[i] >= st):
                out.append((left, i, st, "stop"))
                return out
            if not got1 and beyond(h[i] if d > 0 else l[i], t1):
                out.append((0.5, i, t1, "target1"))
                left -= 0.5
                got1, armed = True, i + 1
            if beyond(h[i] if d > 0 else l[i], t2):
                out.append((left, i, t2, "target"))
                return out
        out.append((left, end, c[end], "time" if end == e + 47 else "end"))
        return out

    def pyr_pure(P, e, d, A, use):
        o, h, l, c = P["o"], P["h"], P["l"], P["c"]
        E = o[e]
        buys = [(e, E)]
        st = nxt = E - d * 2 * A
        end = min(e + 95, P["n"] - 1)
        for i in range(e, end + 1):
            st = nxt
            if i > e and ((o[i] <= st) if d > 0 else (o[i] >= st)):
                return buys, i, o[i], "stop"
            if (l[i] <= st) if d > 0 else (h[i] >= st):
                return buys, i, st, "stop"
            while use and len(buys) < 4:
                lvl = E + d * len(buys) * A
                if not ((h[i] >= lvl) if d > 0 else (l[i] <= lvl)):
                    break
                px = fav(d, lvl, o[i]) if i > e else lvl
                buys.append((i, px))
                nxt = fav(d, nxt, px - d * 2 * A)
        return buys, end, c[end], "time" if end == e + 95 else "end"

    def r_parts(P, e, d, D, parts):
        E = P["o"][e]
        gross = sum(f * d * (px - E) for f, x, px, k in parts) / D
        fee = 0.001 * E + sum(f * (0.0002 if k in ("target", "target1") else 0.001) * E for f, x, px, k in parts)
        fund = 0.0
        for f, x, px, k in parts:
            fund += f * d * sum(P["fh"][e:x + 1]) * E
        return gross, gross - (fee + fund) / D

    def r_pyr(P, e, d, D, buys, x, X_):
        E = P["o"][e]
        gross = sum(d * (X_ - px) for i, px in buys) / D
        fee = sum(0.002 * E for i, px in buys)
        fund = sum(d * sum(P["fh"][i:x + 1]) * E for i, px in buys)
        return gross, gross - (fee + fund) / D

    ENT = {}
    for sid in ("E3", "E4", "E5", "E6"):
        lst = []
        for S in X.SERIES:
            es, ds = Z.entries(S, X.SEED[sid])
            lst.append((S.sym, int(S.t[0]), es.tolist(), ds.tolist()))
        ENT[sid] = {(sym, t0): (es, ds) for sym, t0, es, ds in lst}

    def per_entry(sid, use):
        out = []
        for P in SEGS:
            es, ds = ENT[sid].get((P["sym"], P["t"][0]), ([], []))
            for e, d in zip(es, ds):
                A = P["atr"][e - 1]
                if sid == "E3":
                    parts, D = trail_pure(P, e, d, A), 3 * A
                    g, nt = r_parts(P, e, d, D, parts)
                    x = max(p[1] for p in parts)
                elif sid == "E4":
                    parts, D = be_pure(P, e, d, A, use), A
                    g, nt = r_parts(P, e, d, D, parts)
                    x = max(p[1] for p in parts)
                elif sid == "E5":
                    parts, D = partial_pure(P, e, d, A, use), A
                    g, nt = r_parts(P, e, d, D, parts)
                    x = max(p[1] for p in parts)
                else:
                    buys, x, X_, k = pyr_pure(P, e, d, A, use)
                    g, nt = r_pyr(P, e, d, 2 * A, buys, x, X_)
                out.append((P["sym"], P["t"][e], P["t"][x], d, g, nt))
        return sorted(out, key=lambda r: (r[1], r[0]))

    def compare(a, b):
        b = sorted([tuple(r) for r in b], key=lambda r: (r[1], r[0]))
        return len(a) == len(b) and all(x[:4] == y[:4] and abs(x[4] - y[4]) < 1e-9 and abs(x[5] - y[5]) < 1e-9 for x, y in zip(a, b))

    for sid in ("E3", "E4", "E5", "E6"):
        a = per_entry(sid, True)
        same = compare(a, MAIN[sid])
        msg = "另写的循环 %d 笔，程序 %d 笔" % (len(a), len(MAIN[sid]))
        if sid != "E3":
            a2 = per_entry(sid, False)
            same = same and compare(a2, MAIN[sid + "b"])
            msg += "（加上这个做法、不加，两个版本都比）"
        say("规则重算 %s" % sid, same, msg + "，逐笔比较进出时间、方向、毛 R、净 R")

# ---------- 4、5. 安慰剂 ----------
if 4 in WANT or 5 in WANT:
    def placebo_trail(reps=20, K=5):
        spec = X.BY_ID["E3"]
        ts = []
        for r in range(reps):
            fake = [Z.shuffled(S, 1000 + r) for S in X.SERIES]
            a = X.run_entries(spec, series=fake)
            cs = [X.run_entries(spec, series=[Z.shuffled(S, 2000 + 10 * r + j) for S in X.SERIES]).R_gross.values for j in range(K)]
            ts.append(X.pair_stats(a.R_gross.values - np.mean(cs, axis=0), a.t_e.values)["t"])
        return np.array(ts)

    def placebo_bot(kind, reps=10, K=5):
        ts, tq = [], []
        for r in range(reps):
            a = X.run_bot(kind, series=[Z.shuffled(S, 3000 + r) for S in X.SERIES])
            cs = [X.run_bot(kind, series=[Z.shuffled(S, 4000 + 10 * r + j) for S in X.SERIES]) for j in range(K)]
            ed = a - pd.concat(cs, axis=1).mean(axis=1)
            ts.append(X.day_stats(ed)["t"])
            qs = ed.groupby(ed.index.to_period("Q")).sum()
            tq.append(qs.mean() / (qs.std(ddof=1) / np.sqrt(len(qs))))
        return np.array(ts), np.array(tq)

    if 4 in WANT:
        ts = placebo_trail()
        say("安慰剂（E3 移动止损，20 次）", abs(ts.mean()) < 0.5 and 0.5 < ts.std() < 1.6,
            "超出打乱的部分的 t：平均 %.2f，标准差 %.2f，|t| ≥ 2 的占 %.0f%%" % (ts.mean(), ts.std(), 100 * (np.abs(ts) >= 2).mean()))
    for name, kind in ((("E1 网格，10 次", "grid"), ("E2 马丁格尔，10 次", "dca")) if 5 in WANT else ()):
        ts, tq = placebo_bot(kind)
        # 机器人的日收益里，打乱和真实的季度末价格相同，日度的波动在季度里会互相抵消，所以日度的 t 偏保守（标准差远小于 1）。
        # 这里只要求它不会把“显著”放大：平均接近 0、标准差不超过 1.6。
        say("安慰剂（%s）" % name, abs(ts.mean()) < 0.7 and ts.std() < 1.6,
            "超出打乱的部分的日度 t：平均 %.2f，标准差 %.2f（偏保守）；按季度加总的 t：平均 %.2f，标准差 %.2f" % (ts.mean(), ts.std(), tq.mean(), tq.std()))

print("全部通过" if ok_all else "有没通过的项")
sys.exit(0 if ok_all else 1)
