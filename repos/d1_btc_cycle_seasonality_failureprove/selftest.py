# -*- coding: utf-8 -*-
"""
第十六轮自检。用法：py selftest.py            全部（约 2 分钟）
                    py selftest.py 1 3        只跑指定的几项（1 到 5）
1. 未来函数：把数据截短到 2018-06-30、2022-06-30，截止日以前每一天的仓位必须和用全部数据算的完全一样。
2. 规则重算：不用 numpy、pandas，直接读 CSV；均线用分数（fractions.Fraction）精确地算，比较门槛时没有任何舍入；
   月份的区间用另一种写法；3 条规则和全部变体、压力测试的每一个仓位必须一致。
3. 统计重算：择时超额和它的 t 用第九轮的矩阵写法、也用 statsmodels（有的话）核对；平移检验用另一种写法（numpy 的向量运算）全部重算，p 必须一致。
4. 规则核对：仓位只有 0 和 1；P1、P3 每一次换仓都满足登记的条件、两次换仓之间条件不会提前触发；S1 的每一个满仓日都在登记的区间里。
5. 安慰剂：和价格无关的随机仓位（换仓次数和这几条规则差不多、只有几次到几十次），看择时超额的 t 和平移检验的 p 的分布
   ——检验这两个统计量在“几年才换一次仓”的规则上是不是会把运气算成显著。
"""
import bisect
import csv
import datetime
import math
import os
import pickle
import subprocess
import sys
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = "specs16" if os.path.exists(os.path.join(HERE, "specs16.py")) else "specs"
SIMM = "sim16" if os.path.exists(os.path.join(HERE, "sim16.py")) else "sim"


def all_positions(X):
    out = {}
    for sp in X.SPECS:
        out[sp["id"]] = X.positions(sp).tolist()
        out[sp["id"] + "/late"] = X.positions(sp, late=1).tolist()
        for lab, kw in X.variants(sp):
            out[sp["id"] + "/" + lab] = X.positions(sp, **kw).tolist()
    return out


if len(sys.argv) > 2 and sys.argv[1] == "dump":
    X = __import__(MOD)
    B = X.btc()
    pickle.dump(dict(days=[str(d.date()) for d in X.Z.period_days(B)], pos=all_positions(X)), open(sys.argv[2], "wb"))
    sys.exit(0)

import numpy as np          # noqa: E402
import pandas as pd         # noqa: E402

X = __import__(MOD)
Z = __import__(SIMM)
WANT = set(int(a) for a in sys.argv[1:] if a.isdigit()) or {1, 2, 3, 4, 5}
ok_all = True


def say(name, ok, detail):
    global ok_all
    ok_all &= bool(ok)
    print("%s  %s：%s" % ("通过" if ok else "没通过", name, detail), flush=True)


B = X.btc()
DAYS = [str(d.date()) for d in Z.period_days(B)]
MAIN = all_positions(X)

# ---------- 1. 未来函数 ----------
if 1 in WANT:
    for cut in ("2018-06-30", "2022-06-30"):
        tmp = os.path.join(HERE, "_cut.pkl")
        subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), "dump", tmp], check=True, env=dict(os.environ, R10_END=cut))
        z = pickle.load(open(tmp, "rb"))
        os.remove(tmp)
        n = sum(1 for d in DAYS if d < cut)        # 截止日当天的仓位要看下一天，不比
        bad = [k for k in MAIN if MAIN[k][:n] != z["pos"][k][:n]]
        say("未来函数（数据截到 %s）" % cut, not bad and z["days"][:n] == DAYS[:n],
            "%d 组仓位（3 条规则、晚一天、12 个变体）在截止日以前的 %d 天里，不一致的 %s" % (len(MAIN), n, bad or "没有"))

# ---------- 2. 规则重算 ----------
if 2 in WANT:
    rows = list(csv.reader(open(os.path.join(HERE, "data", "coinmetrics_btc_price.csv"))))[1:]
    ds = [r[0][:10] for r in rows if r[0][:10] <= "2026-05-23"]
    PF = [Fraction(float(r[1])) for r in rows if r[0][:10] <= "2026-05-23"]
    PX = [float(x) for x in PF]
    N = len(ds)
    i0 = ds.index("2013-01-01")

    def sma_exact(k):
        out = [None] * N
        s = Fraction(0)
        for t in range(N):
            s += PF[t]
            if t >= k:
                s -= PF[t - k]
            if t >= k - 1:
                out[t] = s / k
        return out
    S = {k: sma_exact(k) for k in (200, 730)}

    def state(ex, en, lag=1):
        st, out = 1, []
        for t in range(i0, N):
            q = t - lag
            if st == 1:
                if ex(q):
                    st = 0
            elif en(q):
                st = 1
            out.append(float(st))
        return out
    F = Fraction
    mine = {}
    for lab, hi, lo in (("P1", "2.4", "1.0"), ("P1/2.0 / 1.0", "2.0", "1.0"), ("P1/2.8 / 1.0", "2.8", "1.0"), ("P1/2.4 / 0.8", "2.4", "0.8"), ("P1/2.4 / 1.2", "2.4", "1.2")):
        h, l = F(hi), F(lo)
        mine[lab] = state(lambda q: PF[q] >= h * S[200][q], lambda q: PF[q] <= l * S[200][q])
    mine["P1/late"] = state(lambda q: PF[q] >= F("2.4") * S[200][q], lambda q: PF[q] <= S[200][q], lag=2)
    for lab, hi, lo in (("P3", "5", "1"), ("P3/4 倍 / 1 倍", "4", "1"), ("P3/6 倍 / 1 倍", "6", "1"), ("P3/5 倍 / 0.8 倍", "5", "0.8"), ("P3/5 倍 / 1.2 倍", "5", "1.2")):
        h, l = F(hi), F(lo)
        mine[lab] = state(lambda q: PF[q] >= h * S[730][q], lambda q: PF[q] <= l * S[730][q])
    mine["P3/late"] = state(lambda q: PF[q] >= 5 * S[730][q], lambda q: PF[q] <= S[730][q], lag=2)

    def nxt(d, k=1):
        return datetime.date.fromordinal(datetime.date.fromisoformat(d).toordinal() + k)

    def months(ms, late=0):
        return [1.0 if nxt(d, 1 - late).month in ms else 0.0 for d in ds[i0:]]
    mine["S1"] = months({11, 12, 1, 2, 3, 4})
    mine["S1/late"] = months({11, 12, 1, 2, 3, 4}, 1)
    mine["S1/10 月到 4 月"] = months({10, 11, 12, 1, 2, 3, 4})
    mine["S1/11 月到 5 月"] = months({11, 12, 1, 2, 3, 4, 5})
    mine["S1/12 月到 4 月"] = months({12, 1, 2, 3, 4})
    mine["S1/11 月到 3 月"] = months({11, 12, 1, 2, 3})
    bad = [k for k in MAIN if mine.get(k) != MAIN[k]]
    miss = [k for k in MAIN if k not in mine]
    say("规则重算（均线用分数精确地算）", ds[i0:] == DAYS and not bad and not miss,
        "%d 组仓位、每组 %d 天，不一致的 %s，没有重算的 %s" % (len(MAIN), len(DAYS), bad or "没有", miss or "没有"))

# ---------- 3. 统计重算 ----------
if 3 in WANT:
    ret = B.ret[B.i0:]

    def ols_matrix(y, x, lags=10):
        A = np.column_stack([np.ones(len(x)), x])
        b = np.linalg.lstsq(A, y, rcond=None)[0]
        u = y - A @ b
        Xu = A * u[:, None]
        S_ = Xu.T @ Xu
        for k in range(1, lags + 1):
            G = Xu[k:].T @ Xu[:-k]
            S_ += (1.0 - k / (lags + 1.0)) * (G + G.T)
        Xi = np.linalg.inv(A.T @ A)
        V = Xi @ S_ @ Xi
        return b[0], b[1], b[0] / math.sqrt(V[0, 0])
    try:
        import statsmodels.api as sm
    except Exception:
        sm = None
    R = {}
    for sp in X.SPECS:
        pos = np.array(MAIN[sp["id"]])
        net = Z.net_returns(pos, ret)
        a1, b1, t1 = Z.ols_alpha(net, ret)
        a2, b2, t2 = ols_matrix(net, ret)
        ok = abs(a1 - a2) < 1e-12 and abs(t1 - t2) < 1e-6
        ts = float("nan")
        if sm is not None:
            fit = sm.OLS(net, sm.add_constant(ret)).fit(cov_type="HAC", cov_kwds=dict(maxlags=10, use_correction=False))
            ts = float(fit.tvalues[0])
            ok &= abs(ts - t1) < 1e-6
        seasonal = sp["kind"] in X.SEASONAL
        p1, n1 = Z.shift_test(pos, ret, seasonal=seasonal)
        # 另一种写法：所有平移一次排成矩阵，用 numpy 的向量运算算截距
        n = len(pos)
        ks = [k for k in range(180, n - 180 + 1) if not seasonal or abs(k - round(k / 365.25) * 365.25) > 60 or round(k / 365.25) == 0]
        rc = ret - ret.mean()
        al = []
        for c in range(0, len(ks), 400):
            M = np.stack([np.roll(pos, k) for k in ks[c:c + 400]])
            held = np.concatenate([np.zeros((len(M), 1)), M[:, :-1]], axis=1)
            nets = held * ret[None, :] - 0.001 * np.abs(M - held)
            beta = (nets - nets.mean(axis=1, keepdims=True)) @ rc / (rc @ rc)
            al.append(nets.mean(axis=1) - beta * ret.mean())
        al = np.concatenate(al)
        hr = np.concatenate([[0.0], pos[:-1]])
        nr = hr * ret - 0.001 * np.abs(pos - hr)
        real = nr.mean() - ((nr - nr.mean()) @ rc / (rc @ rc)) * ret.mean()
        p2 = (float((al >= real - 1e-15).sum()) + 1.0) / (len(ks) + 1.0)
        p3 = (float((al >= real + 1e-15).sum()) + 1.0) / (len(ks) + 1.0)
        ok &= len(ks) == n1 and p3 <= p1 <= p2 and abs(p2 - p3) < 0.002
        R[sp["id"]] = (t1, t2, ts, p1, p2, ok)
    say("统计重算", all(v[5] for v in R.values()),
        "；".join("%s t %.4f（矩阵 %.4f%s），平移检验 p %.4f（另一种写法 %.4f）" % (k, v[0], v[1], "" if v[2] != v[2] else "，statsmodels %.4f" % v[2], v[3], v[4])
                 for k, v in R.items()))

# ---------- 4. 规则核对 ----------
if 4 in WANT:
    bad = []
    P = B.P
    for k, v in MAIN.items():
        if not set(v) <= {0.0, 1.0}:
            bad.append(k)
    m200, m730 = Z.sma(B, 200), Z.sma(B, 730)
    conds = {"P1": (lambda q: P[q] / m200[q] >= 2.4, lambda q: P[q] / m200[q] <= 1.0),
             "P3": (lambda q: P[q] >= 5 * m730[q], lambda q: P[q] <= m730[q])}
    nsw = 0
    for sid, (ex, en) in conds.items():
        pos = [1.0] + MAIN[sid]
        for k in range(1, len(pos)):
            t = B.i0 + k - 1
            q = t - 1
            if pos[k] != pos[k - 1]:
                nsw += 1
                if pos[k] == 0.0 and not ex(q):
                    bad.append("%s %s 出场条件" % (sid, DAYS[k - 1]))
                if pos[k] == 1.0 and not en(q):
                    bad.append("%s %s 回场条件" % (sid, DAYS[k - 1]))
            else:
                if pos[k] == 1.0 and ex(q):
                    bad.append("%s %s 该出场没出场" % (sid, DAYS[k - 1]))
                if pos[k] == 0.0 and en(q):
                    bad.append("%s %s 该回场没回场" % (sid, DAYS[k - 1]))
    for sid, inside in (("S1", lambda d: d.month in (11, 12, 1, 2, 3, 4)),):
        for k, d in enumerate(DAYS):
            nd = datetime.date.fromisoformat(d) + datetime.timedelta(days=1)
            if (MAIN[sid][k] == 1.0) != inside(nd):
                bad.append("%s %s" % (sid, d))
    say("规则核对", not bad, "仓位只有 0 和 1；P1、P3 的 %d 次换仓都满足登记的条件，持有和空仓期间条件都没有提前触发；S1 每一天的仓位都和区间一致。问题：%s" % (nsw, bad[:5] or "没有"))

# ---------- 5. 安慰剂 ----------
if 5 in WANT:
    ret = B.ret[B.i0:]
    n = len(ret)

    def fast_alpha_t(pos):
        net = Z.net_returns(pos, ret)
        return Z.ols_alpha(net, ret)[2]

    def fast_p(pos, ks):
        rc = ret - ret.mean()
        den = rc @ rc

        def al(q):
            h = np.concatenate([[0.0], q[:-1]])
            nr = h * ret - 0.001 * np.abs(q - h)
            return nr.mean() - ((nr - nr.mean()) @ rc / den) * ret.mean()
        real = al(pos)
        a = np.array([al(np.roll(pos, k)) for k in ks])
        return (float((a >= real).sum()) + 1.0) / (len(ks) + 1.0)
    out = {}
    ks_all = list(range(180, n - 180 + 1))
    ks_sub = ks_all[::8]
    for nsw in (4, 8, 26):
        rng = np.random.default_rng(16000 + nsw)
        tt, pp = [], []
        for rep in range(400):
            cuts = np.sort(rng.choice(np.arange(1, n), size=nsw, replace=False))
            q = np.zeros(n)
            st = float(rng.integers(0, 2))
            last = 0
            for c in list(cuts) + [n]:
                q[last:c] = st
                st = 1.0 - st
                last = c
            tt.append(fast_alpha_t(q))
            if rep < 100:
                pp.append(fast_p(q, ks_sub))
        tt, pp = np.array(tt), np.array(pp)
        out[nsw] = dict(mean=float(np.nanmean(tt)), sd=float(np.nanstd(tt)), ge2=float(np.nanmean(np.abs(tt) >= 2)), ge35=float(np.nanmean(tt >= 3.5)),
                        p_mean=float(pp.mean()), p05=float((pp <= 0.05).mean()), p001=float((pp <= 0.001).mean()))
    ok = all(abs(v["mean"]) < 0.5 and v["p_mean"] > 0.3 for v in out.values())
    say("安慰剂（和价格无关、换仓次数少的随机仓位）", ok,
        "；".join("换仓 %d 次（各 400 条）：t 平均 %+.2f、标准差 %.2f，|t| ≥ 2 的占 %.1f%%，t ≥ 3.5 的占 %.1f%%；平移检验（100 条，每隔 8 天取一种平移）p 平均 %.2f，p ≤ 0.05 的占 %.0f%%，p ≤ 0.001 的占 %.0f%%" % (
            k, v["mean"], v["sd"], 100 * v["ge2"], 100 * v["ge35"], v["p_mean"], 100 * v["p05"], 100 * v["p001"]) for k, v in out.items()))
    print("   （t 的标准差明显大于 1 的话，说明“几年才换一次仓”的规则用这个 t 会高估把握；平移检验就是为这个准备的）")

print("全部通过" if ok_all else "有没通过的项", flush=True)
