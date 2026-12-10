# -*- coding: utf-8 -*-
"""第七十四轮（第 280–282 条）：Bitfinex 的 BTC 保证金多空仓位（“Bitfinex 鲸鱼”）。用法：py r74.py count | py r74.py"""
import json, math, os, sys
import numpy as np, pandas as pd
from common import ols_alpha, net_returns, shift_test
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
FEE, HURDLE = 0.001, 3.8; SPLIT = pd.Timestamp("2022-01-01"); START, END = "2018-01-01", "2026-10-30"; DAY = pd.Timedelta(days=1)


def price():
    x = pd.read_csv(os.path.join(D, "spot_BTCUSDT.csv")); x.index = pd.to_datetime(x.open_time, unit="ms"); return x.close.astype(float)


def bfx():
    """第 d 天 00:00 UTC 的仓位，记在第 d−1 天的日线收盘上（那一刻同时知道）。"""
    a = {s: pd.read_csv(os.path.join(D, "bfx_pos_%s.csv" % s)) for s in ("long", "short")}
    out = pd.DataFrame({s: pd.Series(a[s].pos.values, pd.to_datetime(a[s].t, unit="ms") - DAY) for s in a}).astype(float)
    return out.asfreq("D")                       # 缺的日子是 NaN，不补


def pos_bf(kind, n=30, win=365):
    b = bfx()
    if kind == "BF1": s = (b.long / b.long.shift(n) - 1 > 0).astype(float).where(b.long.shift(n).notna() & b.long.notna())
    else:
        r = b.long / (b.long + b.short); med = r.rolling(win, min_periods=int(0.9 * win)).median().shift(1); s = (r > med).astype(float).where(med.notna() & r.notna())
    return s.ffill(limit=3)                      # 偶尔缺一两天，最多沿用 3 天


def timing(kind, variants=True, **kw):
    px = price(); ret = px.pct_change(); pos = pos_bf(kind, **kw).reindex(px.index); m = (px.index >= START) & (px.index <= END) & pos.notna().values
    p, r = pos[m], ret[m]
    def st(pp, rr, c=FEE):
        net = net_returns(pp, rr, c); a, b, t = ols_alpha(net.values, rr.values); return net, a, b, t
    net, a, beta, t = st(p, r); tr, te = p.index < SPLIT, p.index >= SPLIT; _, a1, _, t1 = st(p[tr], r[tr]); _, a2, _, t2 = st(p[te], r[te]); _, ac, _, tc = st(p, r, 2 * FEE); sp, ns = shift_test(p, r, FEE)
    held = p.shift(1).fillna(0); eq = lambda z: float((1 + z).prod())
    o = dict(n=int(len(p)), start=str(p.index[0].date()), end=str(p.index[-1].date()), alpha=a * 365, t=t, beta=beta, alpha_train=a1 * 365, t_train=t1, alpha_test=a2 * 365, t_test=t2, alpha_cost2=ac * 365, t_cost2=tc, shift_p=sp, n_shift=ns,
             switches=int((p.diff().fillna(0) != 0).sum()), share_in=float(p.mean()), eq_rule=eq(net), eq_hold=eq(r), mdd=float(((1 + net).cumprod() / (1 + net).cumprod().cummax() - 1).min()), mdd_hold=float(((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min()),
             ann_in=float(r[held > 0].mean() * 365), ann_out=float(r[held == 0].mean() * 365), by_year={int(y): [float((1 + g).prod() - 1), float((1 + r[g.index]).prod() - 1)] for y, g in net.groupby(net.index.year)})
    if not variants: return o, pd.DataFrame(dict(pos=p, net=net))
    V = {"和 7 天前比": dict(n=7), "和 90 天前比": dict(n=90)} if kind == "BF1" else {"和之前 180 天比": dict(win=180), "和之前 730 天比": dict(win=730)}
    o["variants"] = {}
    for lab, kk in V.items():
        q = pos_bf(kind, **kk).reindex(px.index); mm = (px.index >= START) & (px.index <= END) & q.notna().values; _, av, _, tv = st(q[mm], ret[mm]); o["variants"][lab] = dict(alpha=av * 365, t=tv)
    q = pos_bf(kind, **kw).reindex(px.index).shift(1); mm = (px.index >= START) & (px.index <= END) & q.notna().values; _, av, _, tv = st(q[mm], ret[mm]); o["variants"]["晚一天"] = dict(alpha=av * 365, t=tv)
    c = {"择时超额 t ≥ %.2f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段 t 都 ≥ 2": o["t_train"] >= 2 and o["t_test"] >= 2, "平移检验 p ≤ 0.001": o["shift_p"] <= 0.001, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2, "邻近变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
    o["checks"] = {k: bool(v) for k, v in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["alpha_train"] > 0 and o["alpha_test"] > 0) else "失败")
    return o, pd.DataFrame(dict(pos=p, net=net))


# ---------- 282 BF3 · 空头仓位创一年新高之后做多 30 天 ----------
def bf3_events(win=365, hold=30):
    b = bfx(); s = b.short; hi = s.rolling(win, min_periods=int(0.9 * win)).max().shift(1); ev = s.index[(s > hi) & hi.notna()]; px = price(); out = []; last = None
    for d in ev:
        if d < pd.Timestamp(START) or d + hold * DAY > pd.Timestamp(END) or (last is not None and d <= last): continue
        if d not in px.index or d + hold * DAY not in px.index: continue
        out.append(dict(t=d, gross=px[d + hold * DAY] / px[d] - 1)); last = d + hold * DAY
    return pd.DataFrame(out)


def run_bf3(k=20, seed=74282):
    ev = bf3_events(); px = price(); rng = np.random.RandomState(seed); ctl = []
    for d in ev.t:
        cand = [x for x in pd.date_range(d - 180 * DAY, d + 180 * DAY) if x in px.index and x + 30 * DAY in px.index and abs((x - d).days) > 30]
        pick = rng.choice(len(cand), k, replace=False); ctl.append(np.mean([px[cand[i] + 30 * DAY] / px[cand[i]] - 1 for i in pick]))
    ctl = np.array(ctl); net = ev.gross - 2 * FEE; d_ = ev.gross.values - ctl; tt = lambda x: float(np.mean(x) / (np.std(x, ddof=1) / math.sqrt(len(x))))
    tr, te = net[ev.t < SPLIT], net[ev.t >= SPLIT]
    o = dict(n=int(len(ev)), mean=float(net.mean()), t=tt(net), gross=float(ev.gross.mean()), win=float((net > 0).mean()), n_train=int(len(tr)), mean_train=float(tr.mean()), t_train=tt(tr) if len(tr) > 2 else float("nan"),
             n_test=int(len(te)), mean_test=float(te.mean()), t_test=tt(te) if len(te) > 2 else float("nan"), mean_cost2=float((ev.gross - 4 * FEE).mean()), t_cost2=tt(ev.gross - 4 * FEE), ctl_gross=float(ctl.mean()), vs_ctl=float(d_.mean()), vs_ctl_t=tt(d_),
             events=[(str(a.date()), round(float(b_), 4)) for a, b_ in zip(ev.t, ev.gross)])
    var = {}
    for lab, kw in [("拿 14 天", dict(hold=14)), ("拿 60 天", dict(hold=60)), ("和之前 180 天比", dict(win=180))]:
        v = bf3_events(**kw); var[lab] = dict(n=int(len(v)), mean=float((v.gross - 2 * FEE).mean()) if len(v) else float("nan"))
    o["variants"] = var
    c = {"净收益 t ≥ %.2f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段都为正且 t ≥ 2": o["mean_train"] > 0 and o["mean_test"] > 0 and o["t_train"] >= 2 and o["t_test"] >= 2, "比对照多的部分为正且 t ≥ 2": o["vs_ctl"] > 0 and o["vs_ctl_t"] >= 2, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2}
    o["checks"] = {k_: bool(v) for k_, v in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["mean_train"] > 0 and o["mean_test"] > 0 and o["vs_ctl"] > 0) else "失败")
    return o, ev.assign(ctl=ctl)


NAMES = {"BF1": (280, "Bitfinex 的 BTC 保证金多头仓位比 30 天前多，就持有 BTC（跟着“Bitfinex 鲸鱼”）"), "BF2": (281, "Bitfinex 多头占多空合计的比例高于之前一年的中位数，就持有 BTC"), "BF3": (282, "Bitfinex 的 BTC 保证金空头仓位创一年新高，之后做多 BTC 30 天（等轧空）")}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        b = bfx(); print("仓位 %s 到 %s，%d 天，缺 %d 天（多）%d 天（空）" % (b.index[0].date(), b.index[-1].date(), len(b), b.long.isna().sum(), b.short.isna().sum()))
        for k in ("BF1", "BF2"):
            p = pos_bf(k).reindex(price().index); p = p[(p.index >= START) & (p.index <= END)].dropna(); print(k, "%s 起 %d 天，换仓 %d 次，持有 %.0f%%" % (p.index[0].date(), len(p), (p.diff().fillna(0) != 0).sum(), 100 * p.mean()))
        e = bf3_events(); print("BF3 事件 %d 个，2022 年以前 %d 个：%s" % (len(e), (e.t < SPLIT).sum(), [str(x.date()) for x in e.t])); return
    R = {}
    for k in ("BF1", "BF2", "BF3"):
        o, df = timing(k) if k != "BF3" else run_bf3(); o["no"], o["name"], o["id"] = NAMES[k][0], NAMES[k][1], k; R[k] = o; df.to_csv(os.path.join(HERE, "results", "detail74_%s.csv" % k))
        print(o["no"], k, o["verdict"], "|", {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a in ("n", "mean", "alpha", "t", "t_train", "t_test", "shift_p", "t_cost2", "switches", "share_in", "vs_ctl", "vs_ctl_t")}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results", "results74.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
