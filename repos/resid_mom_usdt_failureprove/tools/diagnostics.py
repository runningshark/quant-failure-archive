# -*- coding: utf-8 -*-
"""
第十七轮事后的诊断（看完结果才想到的，不算检验，不改判定）。用法：  py tools/diagnostics.py      （先跑 py verify.py，约 1 分钟）
结果写到 results/diagnostics.json 和 results/diagnostics.txt。
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import numpy as np
import pandas as pd

import sim as Z      # noqa: E402
import specs as S    # noqa: E402

X = S.daily()
OUT = {}
LINES = []


def say(s=""):
    print(s, flush=True)
    LINES.append(s)


pc = lambda v: "n/a" if v != v else "%+.2f%%" % (100 * v)


def legs(tab, nside=3):
    """多头一边、空头一边各自减去当周币池等权平均的日收益（不扣成本、不含资金费），看哪一边在赚钱。"""
    reb = {}
    for i in sorted(tab):
        sc = tab[i]
        if len(sc) >= 2 * nside:
            o = sorted(sc, key=lambda s: (sc[s], s))
            reb[i] = (o[-nside:], o[:nside], sorted(sc))
    L, Sh = np.zeros(X.n), np.zeros(X.n)
    cur = None
    for t in range(1, X.n):
        if cur is not None:
            lg, sh, al = cur
            r = lambda ss: [float(X.R[t, X.col[s]]) for s in ss if np.isfinite(X.R[t, X.col[s]])]
            a = r(al)
            if a:
                m = math.fsum(a) / len(a)
                rl, rs = r(lg), r(sh)
                L[t] = (math.fsum(rl) / len(rl) - m) if rl else 0.0
                Sh[t] = (m - math.fsum(rs) / len(rs)) if rs else 0.0
        if t in reb:
            cur = reb[t]
    keep = (X.days >= Z.START) & (X.days <= Z.LAST_DAY)
    return pd.Series(L[keep], index=X.days[keep]), pd.Series(Sh[keep], index=X.days[keep])


say("== X1、X2、X3：多头一边、空头一边（各自相对当周币池等权平均，不扣成本） ==")
for sid in ("X1", "X2", "X3"):
    tab, _ = S.table(S.BY_ID[sid])
    l, s = legs(tab)
    OUT[sid + "_legs"] = dict(long=float(l.mean() * 365), long_t=Z.nw_t(l.values), short=float(s.mean() * 365), short_t=Z.nw_t(s.values))
    say("%s 多头一边 年化 %s（t %.2f），空头一边 %s（t %.2f）" % (sid, pc(l.mean() * 365), Z.nw_t(l.values), pc(s.mean() * 365), Z.nw_t(s.values)))

# X1 和普通 28 天动量、90 天动量的排名有多像
r28, r90 = [], []
tab1, _ = S.table(S.BY_ID["X1"])
for i, sc in tab1.items():
    if len(sc) < 6:
        continue
    ss = sorted(sc)
    a = pd.Series([sc[s] for s in ss])
    for k, lst in ((28, r28), (90, r90)):
        b = pd.Series([X.P[i, X.col[s]] / X.P[i - k, X.col[s]] - 1.0 if np.isfinite(X.P[i - k, X.col[s]]) else np.nan for s in ss])
        ok = b.notna()
        if ok.sum() >= 6:
            lst.append(a[ok].rank().corr(b[ok].rank()))
OUT["X1_rankcorr"] = dict(r28=float(np.mean(r28)), r90=float(np.mean(r90)))
say("X1 的分数和过去 28 天涨幅的排名相关（每周算一次再平均）%.2f，和过去 90 天的 %.2f" % (np.mean(r28), np.mean(r90)))

# X1 多头、空头两边的币各自的资金费（调仓后那一周每天的平均，年化）
fl, fs_ = [], []
for i, sc in sorted(tab1.items()):
    if len(sc) < 6:
        continue
    o = sorted(sc, key=lambda s: (sc[s], s))
    for t in range(i + 1, min(i + 8, X.n)):
        fl.append(float(np.mean([X.F[t, X.col[s]] for s in o[-3:]])))
        fs_.append(float(np.mean([X.F[t, X.col[s]] for s in o[:3]])))
OUT["X1_leg_funding"] = dict(long=float(np.mean(fl) * 365), short=float(np.mean(fs_) * 365))
say("X1 做多的 3 个币资金费平均年化 %s，做空的 3 个 %s（正数是多头付给空头）" % (pc(np.mean(fl) * 365), pc(np.mean(fs_) * 365)))
det = pd.read_csv(os.path.join(ROOT, "results", "detail_X1.csv.gz"), parse_dates=["day"]).set_index("day")
e = det.net - det.ctrl_net
wk = e.groupby(pd.Grouper(freq="W-SUN", label="right", closed="left")).sum()
wk = wk[wk.index >= Z.START]
top = wk.abs().sort_values(ascending=False)
OUT["X1_weeks"] = dict(mean=float(wk.mean()), median=float(wk.median()), share_top10=float(wk[top.index[:10]].sum() / wk.sum()))
say("X1 超出随手选币的部分按周：平均 %s，中位数 %s；绝对值最大的 10 周合计占全部的 %.0f%%" % (pc(wk.mean()), pc(wk.median()), 100 * wk[top.index[:10]].sum() / wk.sum()))

say("\n== E1：按增发的幅度分组（每笔扣成本后 / 超出随手进场） ==")
tr = pd.read_csv(os.path.join(ROOT, "results", "detail_E1.csv.gz"))
tr["g"] = [Z.usdt_growth(X, int(t)) for t in tr.sig]
OUT["E1_bucket"] = {}
for lo, hi in ((0.005, 0.01), (0.01, 0.02), (0.02, 1.0)):
    g = tr[(tr.g >= lo) & (tr.g < hi)]
    ed = (g.R_gross - g.ctrl)
    OUT["E1_bucket"]["%g-%g" % (lo, hi)] = dict(n=int(len(g)), net=float(g.R_net.mean()), edge=float(ed.mean()))
    say("增发 %.1f%%–%s：%d 笔，每笔净 %s，超出 %s" % (100 * lo, "%.0f%%" % (100 * hi) if hi < 1 else "以上", len(g), pc(g.R_net.mean()), pc(ed.mean())))
# 同期一直拿着 BTC 的 7 天收益
j = X.col["BTCUSDT"]
allr = [X.P[t + 7, j] / X.P[t, j] - 1.0 for t in range(X.n - 7) if Z.START <= X.days[t] <= Z.CM_LAST + pd.Timedelta(days=1) and np.isfinite(X.P[t, j]) and np.isfinite(X.P[t + 7, j])]
OUT["E1_btc7"] = float(np.mean(allr))
say("同一段时间里任意一天买 BTC 拿 7 天的平均涨幅 %s（E1 每笔扣成本前 %s）" % (pc(np.mean(allr)), pc(tr.R_gross.mean())))

say("\n== E2：不分现货、合约，一天涨 5% 以上就做多拿 3 天（事后，没有登记） ==")
rows = []
for jj, s in enumerate(X.syms):
    busy = -1
    for t in range(30, X.n):
        if X.days[t] < Z.START:
            continue
        r = X.R[t, jj]
        if not (np.isfinite(r) and r >= 0.05) or t <= busy or not Z.in_u(X, s, t):
            continue
        q = Z.trade_daily(X, s, 1, t, 3)
        if q is None:
            continue
        rows.append((s, 1, t, t, q[2], q[0], q[1], q[3], 0))
        busy = q[2]
tr2 = Z._frame(X, rows, 3)
c2, _ = Z.controls_daily(X, tr2, 999)
ed2 = tr2.R_gross.values - c2
x = Z.daily(ed2[np.isfinite(ed2)], tr2.t_e.values[np.isfinite(ed2)])
y = Z.daily(tr2.R_net.values, tr2.t_x.values)
OUT["E2_all_long"] = dict(n=int(len(tr2)), net=float(tr2.R_net.mean()), t=Z.nw_t(y.values), edge=float(np.nanmean(ed2)), edge_t=Z.nw_t(x.values))
say("%d 笔，每笔扣成本后 %s（t %.2f），超出随手进场 %s（t %.2f）" % (len(tr2), pc(tr2.R_net.mean()), Z.nw_t(y.values), pc(np.nanmean(ed2)), Z.nw_t(x.values)))
tr = pd.read_csv(os.path.join(ROOT, "results", "detail_E2.csv.gz"))
Sh = Z.spot_share(X)
dv = []
for r in tr.itertuples():
    jj, t = X.col[r.sym], int(r.sig)
    w = Z.finite(Sh[t - 30:t, jj])
    dv.append(Sh[t, jj] - math.fsum(w) / len(w))
tr["dv"] = dv
tr["gl"] = tr.d * tr.R_gross               # 换成“做多”的方向看涨跌
q = pd.qcut(tr.dv, 5, labels=False)
OUT["E2_quintile"] = {int(k): dict(n=int(len(g)), long_ret=float(g.gl.mean())) for k, g in tr.groupby(q)}
say("E2 按“当天现货占比 − 前 30 天平均”分 5 组，做多拿 3 天的平均涨跌（扣成本前，含资金费）：" +
      " ".join("第%d组 %s" % (k + 1, pc(v["long_ret"])) for k, v in OUT["E2_quintile"].items()))
json.dump(S.clean(OUT), open(os.path.join(ROOT, "results", "diagnostics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

say("\n== 周度组合的安慰剂各跑 60 次（自检里 30 次的标准差只有 0.65，看是不是偶然） ==")
OUT["placebo60"] = {}
for sid in ("X1", "X2"):
    sp = S.BY_ID[sid]
    tab, _ = S.table(sp)
    lo = S.port_lo(tab)
    ts = []
    for rep in range(60):
        base = 5000000 + 1000 * rep + S.SEED[sid]
        real = S.run(sp, rand=base)[0]
        cs = pd.concat([S.run(sp, rand=base + 1 + j)[0] for j in range(20)], axis=1).mean(axis=1)
        e = (real - cs)[real.index >= lo]
        ts.append(Z.nw_t(e.values))
    ts = np.array(ts)
    OUT["placebo60"][sid] = dict(mean=float(ts.mean()), sd=float(ts.std()))
    say("%s 把一个随机组合当成“真实的”，60 次：t 平均 %+.2f，标准差 %.2f" % (sid, ts.mean(), ts.std()))
json.dump(S.clean(OUT), open(os.path.join(ROOT, "results", "diagnostics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(os.path.join(ROOT, "results", "diagnostics.txt"), "w", encoding="utf-8").write("\n".join(LINES) + "\n")
