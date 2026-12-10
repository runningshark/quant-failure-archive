# -*- coding: utf-8 -*-
"""
第十五轮的事后诊断（都是看了结果之后才算的，不参与判定）。用法：py tools/diagnostics.py
1. OF1、ML1、ML2 的分数和下一周涨跌的排名相关（IC）：每周一个数，看训练段、验证段的平均和 t。
2. OF1 是不是只是短期动量的另一种读法：同样的币、同样多空 3 个，按 7 天涨幅排名的组合；两者每天收益的相关、OF1 对它回归后剩下的超额。
3. OF2 门槛 3 个标准差（变体里最好的一个）分年；OF3 只做多。
4. M3 去掉 2020 年；按年。
5. S1 空仓的那些日子 BTC 涨了多少；反过来（贪婪时持有）的规则只是描述，不检验。
6. D1 做多山寨、做空山寨分开；用价格（第十四轮 H4 的写法）和用市占率的信号重合多少。
"""
import json
import math
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import sim as Z      # noqa: E402
import specs as S    # noqa: E402

OUT = os.path.join(ROOT, "results")
out = {}
lines = []


def say(s):
    print(s, flush=True)
    lines.append(s)


X = S.daily()
weeks = Z.ml_dataset(X)
wi = {w["i"]: w for w in weeks}


def spearman(a, b):
    ra = Z.rank_scaled(dict(enumerate(a)))
    rb = Z.rank_scaled(dict(enumerate(b)))
    x = np.array([ra[k] for k in range(len(a))])
    y = np.array([rb[k] for k in range(len(b))])
    if x.std() == 0 or y.std() == 0:
        return float("nan")
    return float(np.corrcoef(x, y)[0, 1])


def ic_series(tab):
    rows = []
    for i, sc in sorted(tab.items()):
        w = wi.get(i)
        if w is None:
            continue
        ys = {s: w["y"][r] for r, s in enumerate(w["coins"]) if np.isfinite(w["y"][r])}
        common = [s for s in sorted(sc) if s in ys]
        if len(common) < 4:
            continue
        rows.append((X.days[i], spearman([sc[s] for s in common], [ys[s] for s in common])))
    return pd.Series([v for _, v in rows], index=[d for d, _ in rows])


def tstat(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))) if len(x) > 2 else float("nan")


say("1. 分数和下一周涨跌的排名相关（每周一个数；t 是普通的 t，周和周之间不重叠）")
for sid in ("OF1", "ML1", "ML2"):
    tab, _ = S.table(S.BY_ID[sid])
    ic = ic_series(tab)
    tr, te = ic[ic.index < Z.SPLIT], ic[ic.index >= Z.SPLIT]
    out[sid + "_ic"] = dict(all=float(ic.mean()), t=tstat(ic), train=float(tr.mean()), t_train=tstat(tr), test=float(te.mean()), t_test=tstat(te), weeks=len(ic))
    say("   %s：全部 %.3f（t %.2f，%d 周）；训练段 %.3f（t %.2f）；验证段 %.3f（t %.2f）" % (sid, ic.mean(), tstat(ic), len(ic), tr.mean(), tstat(tr), te.mean(), tstat(te)))

say("2. OF1 和 7 天动量")
tk, _ = S.table(S.BY_ID["OF1"])
mom = {}
for i in tk:
    w = wi[i]
    mom[i] = {s: w["raw"][s]["r7"] for s in w["coins"] if np.isfinite(w["raw"][s]["r7"])}
same = []
for i in tk:
    a, b = tk[i], mom[i]
    if len(a) >= 6 and len(b) >= 6:
        oa = sorted(a, key=lambda s: (a[s], s))
        ob = sorted(b, key=lambda s: (b[s], s))
        same.append((len(set(oa[-3:]) & set(ob[-3:])) + len(set(oa[:3]) & set(ob[:3]))) / 6.0)
n1, _, _ = Z.run_portfolio(X, tk, lo=S.port_lo(tk))
n2, _, _ = Z.run_portfolio(X, mom, lo=S.port_lo(tk))
a, b, t = Z.ols_alpha(n1.values, n2.values)
out["OF1_vs_mom"] = dict(overlap=float(np.mean(same)), corr=float(np.corrcoef(n1, n2)[0, 1]), mom_annual=float(n2.mean() * 365), mom_t=Z.nw_t(n2.values),
                         alpha=float(a * 365), beta=float(b), t=float(t))
say("   每周选中的 6 个币里平均有 %.0f%% 和按 7 天涨幅选的相同；两个组合每天收益的相关 %.2f；动量组合年化 %+.1f%%（t %.2f）；"
    "OF1 对它回归后的超额年化 %+.1f%%（贝塔 %.2f，t %.2f）" % (100 * np.mean(same), out["OF1_vs_mom"]["corr"], 100 * n2.mean() * 365, Z.nw_t(n2.values),
                                                    100 * a * 365, b, t))

say("3. OF2 门槛 3 个标准差分年；OF3 只做多")
tr = S.run(S.BY_ID["OF2"], thr=3.0)
yy = pd.to_datetime(tr.t_e, unit="ms").dt.year
out["OF2_z3_yearly"] = {int(y): dict(n=int(len(g)), mean=float(g.R_net.mean())) for y, g in tr.groupby(yy)}
say("   OF2 门槛 3：" + " ".join("%d 年 %d 笔 %+.2f%%" % (y, v["n"], 100 * v["mean"]) for y, v in out["OF2_z3_yearly"].items())
    + "；做多 %d 笔 %+.2f%%，做空 %d 笔 %+.2f%%" % ((tr.d > 0).sum(), 100 * tr[tr.d > 0].R_net.mean(), (tr.d < 0).sum(), 100 * tr[tr.d < 0].R_net.mean()))
tr = S.run(S.BY_ID["OF3"])
lg = tr[tr.d > 0]
ctrl, cnt = S.controls(S.BY_ID["OF3"], lg.reset_index(drop=True))
ed = lg.R_gross.values - ctrl
yy = pd.to_datetime(lg.t_e, unit="ms").dt.year.values
out["OF3_long"] = dict(n=int(len(lg)), mean=float(lg.R_net.mean()), edge=float(np.nanmean(ed)),
                       yearly={int(y): float(lg.R_net.values[yy == y].mean()) for y in sorted(set(yy))})
say("   OF3 只做多：%d 笔，每笔净 %+.2f%%，超出随手进场 %+.2f%%；分年 " % (len(lg), 100 * lg.R_net.mean(), 100 * np.nanmean(ed))
    + " ".join("%d %+.2f%%" % (y, 100 * v) for y, v in out["OF3_long"]["yearly"].items()))

say("4. M3")
tr = S.run(S.BY_ID["M3"])
y = pd.to_datetime(tr.t_e, unit="ms").dt.year
ex = tr[y != 2020]
out["M3_ex2020"] = dict(n=int(len(ex)), mean=float(ex.R_net.mean()), t=tstat(ex.R_net.values), win=float((ex.R_net > 0).mean()))
say("   去掉 2020 年：%d 笔，每笔净 %+.2f%%（每笔的 t %.2f），胜率 %.0f%%；2020 年 7 笔每笔 %+.2f%%" % (
    len(ex), 100 * ex.R_net.mean(), tstat(ex.R_net.values), 100 * (ex.R_net > 0).mean(), 100 * tr[y == 2020].R_net.mean()))

say("5. S1")
B = S.spot()
if not Z.has_fng(B):
    say("   没有 data/fng_daily.csv（恐惧贪婪指数不随仓库公开），跳过")
else:
    B = S.spot()
    lo, hi, _ = S.period(S.BY_ID["S1"])
    days = B.days[(B.days >= lo) & (B.days <= hi)]
    pos = S.timing_pos(S.BY_ID["S1"], days)
    ret = B.ret.reindex(days).values
    held = np.concatenate([[0.0], pos[:-1]])
    seg = []
    cur = None
    for d, p in zip(days, pos):
        if cur is None or p != cur[2]:
            if cur is not None:
                seg.append(cur)
            cur = [d, d, p]
        else:
            cur[1] = d
    seg.append(cur)
    outs = [(a, b) for a, b, p in seg if p == 0.0]
    desc = []
    for a, b in outs:
        if a == days[0]:
            continue
        pa, pb = float(B.close.loc[a]), float(B.close.loc[b])
        desc.append("%s 到 %s 空仓（%s → %s，%+.0f%%）" % (a.date(), b.date(), round(pa), round(pb), 100 * (pb / pa - 1)))
    out["S1_out"] = desc
    say("   空仓的几段：" + "；".join(desc))

say("6. D1")
tr = S.run(S.BY_ID["D1"])
out["D1_side"] = dict(long_alts=dict(n=int((tr.d > 0).sum()), mean=float(tr[tr.d > 0].R_net.mean())), long_btc=dict(n=int((tr.d < 0).sum()), mean=float(tr[tr.d < 0].R_net.mean())))
D = Z.load_dom(X)
agree, tot = 0, 0
for t in range(31, X.n):
    if X.days[t] < Z.START or X.days[t] > Z.CM_LAST + pd.Timedelta(days=1):
        continue
    if not (np.isfinite(D[t - 1]) and np.isfinite(D[t - 31])):
        continue
    ch = D[t - 1] - D[t - 31]
    d = 1 if ch <= -0.02 else (-1 if ch >= 0.02 else 0)
    if d == 0:
        continue
    alts = Z.basket_on(X, t)
    jb = X.col["BTCUSDT"]
    ra = [X.P[t, X.col[s]] / X.P[t - 30, X.col[s]] - 1.0 for s in alts if np.isfinite(X.P[t - 30, X.col[s]])]
    if not ra:
        continue
    spread = float(np.mean(ra)) - (X.P[t, jb] / X.P[t - 30, jb] - 1.0)
    tot += 1
    agree += int((spread > 0) == (d > 0))
out["D1_price_agree"] = agree / tot if tot else float("nan")
say("   做多山寨（市占率下降时）%d 笔每笔净 %+.2f%%；做多 BTC（市占率上升时）%d 笔每笔净 %+.2f%%；信号日里币池的山寨篮子 30 天比 BTC 涨得多、和市占率下降同时出现的占 %.0f%%" % (
    out["D1_side"]["long_alts"]["n"], 100 * out["D1_side"]["long_alts"]["mean"], out["D1_side"]["long_btc"]["n"], 100 * out["D1_side"]["long_btc"]["mean"],
    100 * out["D1_price_agree"]))

json.dump(S.clean(out), open(os.path.join(OUT, "diagnostics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(os.path.join(OUT, "diagnostics.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

say("7. 为什么排名相关显著、多空组合却不显著：每周按分数选的多空 3 个币，下一周的涨跌（等额、不扣成本、不算资金费）")
for sid in ("OF1", "ML1", "ML2"):
    tab, _ = S.table(S.BY_ID[sid])
    sp, spc, top, bot = [], [], [], []
    for i, sc in sorted(tab.items()):
        w = wi.get(i)
        if w is None or len(sc) < 6 or i + 7 >= X.n:
            continue
        fwd = {}
        for s in sc:
            j = X.col[s]
            if np.isfinite(X.P[i + 7, j]):
                fwd[s] = X.P[i + 7, j] / X.P[i, j] - 1.0
        o = sorted(sc, key=lambda s: (sc[s], s))
        lg, sh = [s for s in o[-3:] if s in fwd], [s for s in o[:3] if s in fwd]
        if not lg or not sh:
            continue
        a, b = np.mean([fwd[s] for s in lg]), np.mean([fwd[s] for s in sh])
        sp.append(a - b)
        ca, cb = np.mean([min(0.5, max(-0.5, fwd[s])) for s in lg]), np.mean([min(0.5, max(-0.5, fwd[s])) for s in sh])
        spc.append(ca - cb)
        top.append(a)
        bot.append(b)
    sp, spc = np.array(sp), np.array(spc)
    big = np.sort(np.abs(sp))[::-1]
    share10 = float(np.sort(sp)[-10:].sum() / sp.sum()) if sp.sum() != 0 else float("nan")
    out[sid + "_spread"] = dict(weeks=len(sp), mean=float(sp.mean()), t=tstat(sp), median=float(np.median(sp)), pos=float((sp > 0).mean()),
                                clip_mean=float(spc.mean()), clip_t=tstat(spc), sd=float(sp.std()), worst=float(sp.min()), best=float(sp.max()))
    say("   %s：%d 周，多减空每周平均 %+.2f%%（t %.2f），中位数 %+.2f%%，为正的周 %.0f%%，标准差 %.1f%%，最差 %+.0f%%、最好 %+.0f%%；"
        "每个币的周涨跌截在 ±50%% 以内再算：%+.2f%%（t %.2f）" % (sid, len(sp), 100 * sp.mean(), tstat(sp), 100 * np.median(sp), 100 * (sp > 0).mean(),
                                                         100 * sp.std(), 100 * sp.min(), 100 * sp.max(), 100 * spc.mean(), tstat(spc)))

json.dump(S.clean(out), open(os.path.join(OUT, "diagnostics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(os.path.join(OUT, "diagnostics.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

say("8. 单个特征的排名相关（方向按岭回归系数的平均符号）和随机分数的排名相关")
coef = json.load(open(os.path.join(OUT, "expected.json"), encoding="utf-8"))["ML1"]["coef_mean"]
lab = [w for w in weeks if np.isfinite(w["y"]).sum() >= 4]
first = min(S.table(S.BY_ID["ML1"])[0])
feat_ic = {}
for c, nm in enumerate(Z.FEATS):
    sg = 1.0 if coef[nm] >= 0 else -1.0
    v = []
    for w in lab:
        if w["i"] < first:
            continue
        m = np.isfinite(w["y"])
        v.append(spearman((sg * w["X"][m, c]).tolist(), w["y"][m].tolist()))
    v = np.array(v)
    feat_ic[nm] = dict(sign=sg, ic=float(np.nanmean(v)), t=tstat(v))
out["feature_ic"] = feat_ic
say("   " + " ".join("%s(%s) %.3f/t %.1f" % (k, "+" if v["sign"] > 0 else "−", v["ic"], v["t"]) for k, v in feat_ic.items()))
rt = []
for rep in range(200):
    rng = np.random.default_rng(Z._key("icplacebo", rep))
    v = []
    for w in lab:
        if w["i"] < first:
            continue
        m = np.isfinite(w["y"])
        v.append(spearman(rng.permutation(int(m.sum())).astype(float).tolist(), w["y"][m].tolist()))
    rt.append(tstat(np.array(v)))
rt = np.array(rt)
out["ic_placebo"] = dict(mean=float(rt.mean()), sd=float(rt.std()), share_abs_ge2=float((np.abs(rt) >= 2).mean()), max=float(rt.max()))
say("   随机分数 200 次：t 平均 %+.2f，标准差 %.2f，|t| ≥ 2 的占 %.0f%%，最大 %.2f" % (rt.mean(), rt.std(), 100 * (np.abs(rt) >= 2).mean(), rt.max()))

json.dump(S.clean(out), open(os.path.join(OUT, "diagnostics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(os.path.join(OUT, "diagnostics.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
