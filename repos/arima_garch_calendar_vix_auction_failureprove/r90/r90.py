# -*- coding: utf-8 -*-
"""第九十轮（第 330–333 条）：VIX 期货的期限结构（做空 / 做多前月 VIX 期货）、国债拍卖前后的价格（美国市场）。用法：py r90.py count | py r90.py"""
import json, os, sys
import numpy as np, pandas as pd
from common import ols_alpha, shift_test
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); HURDLE = 3.8


def fred(s):
    x = pd.read_csv(os.path.join(D, s + ".csv"), parse_dates=["observation_date"]).set_index("observation_date")[s]; return pd.to_numeric(x, errors="coerce").dropna()


# ---------------- VIX 期货 ----------------
def vx_panel():
    S = {}
    for f in sorted(os.listdir(os.path.join(D, "vx"))):
        e = pd.Timestamp(f[3:13]); x = pd.read_csv(os.path.join(D, "vx", f)); px = x.Settle.where(x.Settle > 0, x.Close.where(x.Close > 0)); S[e] = pd.Series(px.values, pd.to_datetime(x["Trade Date"]))
    P = pd.DataFrame(S).sort_index(); P = P[~P.index.duplicated()]; return P


def vx_front(min_days=5):
    """每个交易日收盘：选到期还有至少 min_days 个交易日的最近合约。返回（选中的合约、它的价格、它下一个交易日的价格、剩下的交易日数）。"""
    P = vx_panel(); days = P.index; vix = fred("VIXCLS").reindex(days); pos_of = {d: i for i, d in enumerate(days)}; out = []
    exps = sorted(P.columns)
    for i, d in enumerate(days[:-1]):
        c = None
        for e in exps:
            if e <= d: continue
            left = int(np.searchsorted(days.values, np.datetime64(e), side="right")) - 1 - i       # 第 d 天以后、到到期日为止的交易日数
            if left >= min_days and pd.notna(P.at[d, e]) and pd.notna(P.at[days[i + 1], e]): c = (e, left); break
        if c is None: out.append((d, None, np.nan, np.nan, np.nan, vix.get(d, np.nan))); continue
        e, left = c; out.append((d, e, P.at[d, e], P.at[days[i + 1], e], left, vix.get(d, np.nan)))
    return pd.DataFrame(out, columns=["date", "contract", "f0", "f1", "left", "vix"]).set_index("date")


def vx_eval(kind, th=0.10, min_days=5, cost=0.0015, late=0, start="2013-03-01", end="2026-09-30", split="2020-01-01", with_variants=True):
    F = vx_front(min_days); F = F[(F.index >= start) & (F.index <= end)].dropna(); roll = (F.f0 - F.vix) / F.left; r = F.f1 / F.f0 - 1           # r：第 d 天收盘拿着选中的合约到下一个交易日的收益
    sig = (-(roll > th).astype(float)) if kind == "VF1" else (roll < -th).astype(float)
    if late: sig = sig.shift(late).fillna(0.0)
    held = sig; prev = held.shift(1).fillna(0.0); rolled = (F.contract != F.contract.shift(1)) & (prev != 0) & (held != 0)
    c = cost * ((held - prev).abs() + 2 * rolled.astype(float))                       # 进出各付一次；换合约时两条腿都付
    net = held * r - c; under = r                                                     # 对照：一直做多前月合约
    def st(n, u):
        a, b, t = ols_alpha(n.values, u.values); return a, b, t
    a, b, t = st(net, under); sp = split; tr, te = net.index < sp, net.index >= sp; a1, _, t1 = st(net[tr], under[tr]); a2, _, t2 = st(net[te], under[te])
    n2 = held * r - 2 * c; ac, _, tc = st(n2, under)
    o = dict(n=int(len(net)), start=str(net.index[0].date()), end=str(net.index[-1].date()), alpha=a * 252, beta=b, t=t, alpha_train=a1 * 252, t_train=t1, alpha_test=a2 * 252, t_test=t2, alpha_cost2=ac * 252, t_cost2=tc,
             mean=float(net.mean() * 252), share_in=float((held != 0).mean()), switches=int((held.diff().fillna(0) != 0).sum()), eq=float((1 + net).prod()), mdd=float(((1 + net).cumprod() / (1 + net).cumprod().cummax() - 1).min()),
             worst_day=float(net.min()), worst_day_date=str(net.idxmin().date()), by_year={int(y): float((1 + g).prod() - 1) for y, g in net.groupby(net.index.year)})
    # 平移检验：信号相对收益平移
    s_, r_ = held.values, r.values; n_ = len(s_); real = a
    def al(q):
        nt = q * r_ - cost * np.abs(q - np.concatenate([[0.0], q[:-1]])); return nt.mean() - np.cov(nt, r_, bias=True)[0, 1] / r_.var() * r_.mean()
    real = al(s_); dist = np.array([al(np.roll(s_, k)) for k in range(180, n_ - 179)]); o["shift_p"] = float(((dist >= real).sum() + 1) / (len(dist) + 1))
    o["variants"] = {}
    if with_variants:
        for lab, kw in {"门槛 0.05": dict(th=0.05), "门槛 0.20": dict(th=0.20), "至少 10 个交易日": dict(min_days=10), "晚一天": dict(late=1)}.items():
            ov = vx_eval(kind, **{**dict(th=th, min_days=min_days, cost=cost, late=late, start=start, end=end, split=split), **kw, "with_variants": False})[0]; o["variants"][lab] = dict(alpha=ov["alpha"], t=ov["t"])
    ch = {"择时超额 t ≥ %.1f" % HURDLE: t >= HURDLE, "训练段、验证段 t 都 ≥ 2": t1 >= 2 and t2 >= 2, "平移检验 p ≤ 0.001": o["shift_p"] <= 0.001, "成本翻倍后 t ≥ 2": tc >= 2, "邻近变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
    o["checks"] = {k: bool(v) for k, v in ch.items()}; o["verdict"] = "通过" if all(ch.values()) else ("待观察" if (t >= 2 and a1 > 0 and a2 > 0) else "失败")
    return o, pd.DataFrame(dict(pos=held, net=net, under=under, roll=roll))


# ---------------- 国债拍卖 ----------------
def bond():
    y = fred("DGS10") / 100; tb = (fred("DTB3") / 100).reindex(y.index).ffill(); y0 = y.shift(1)
    dur = (1 / y0) * (1 - 1 / (1 + y0 / 2) ** 20); ret = y0 / 252 - dur * (y - y0)                      # 10 年期平价债券：利息 + 修正久期 × 收益率变化
    return ret.dropna(), (tb.shift(1) / 252).reindex(ret.dropna().index)


def auctions10():
    r = json.load(open(os.path.join(D, "auctions.json")))
    ten = [x for x in r if x.get("inflation_index_security") != "Yes" and x.get("floating_rate") != "Yes" and (x["security_term"] == "10-Year" or x["security_term"].startswith("9-Year"))]
    return sorted({pd.Timestamp(x["auction_date"]) for x in ten})


def ta_pos(kind, idx, n=5, lo=5):
    """第 d 天收盘的仓位（吃第 d+1 天）。TA1：拍卖日收盘买，持有之后 n 个交易日。TA2：一直持有，只在拍卖前 lo 个交易日（拍卖前第 lo 天收盘卖、拍卖前一天收盘买回）空仓。"""
    pos_of = {d: i for i, d in enumerate(idx)}; A = [int(np.searchsorted(idx.values, np.datetime64(a))) for a in auctions10() if idx[0] <= a <= idx[-1]]   # 只要区间里的拍卖（拍卖日不是交易日就用之后第一个交易日）
    p = np.zeros(len(idx)) if kind == "TA1" else np.ones(len(idx))
    for i in A:
        if kind == "TA1": p[i: i + n] = 1.0            # 第 i..i+n−1 天收盘的仓位 → 吃第 i+1..i+n 天
        elif i - 1 > 0: p[max(0, i - lo - 1): i - 1] = 0.0   # 吃第 i−lo..i−1 天的仓位设为 0
    return pd.Series(p, index=idx)


def ta_eval(kind, cost=0.0005, start="1980-01-01", end="2026-10-22", split="2009-01-01", **kw):
    ret, rf = bond(); ex = ret - rf; ex = ex[(ex.index >= start) & (ex.index <= end)]; p = ta_pos(kind, ex.index, **kw)
    def st(pp, xx, c=cost):
        held = pp.shift(1).fillna(pp.iloc[0]); net = held * xx - c * (pp - held).abs(); a, b, t = ols_alpha(net.values, xx.values); return net, a, b, t
    net, a, b, t = st(p, ex); sp = pd.Timestamp(split); tr, te = ex.index < sp, ex.index >= sp; _, a1, _, t1 = st(p[tr], ex[tr]); _, a2, _, t2 = st(p[te], ex[te]); _, ac, _, tc = st(p, ex, 2 * cost); spv, ns = shift_test(p, ex, cost)
    held = p.shift(1).fillna(0); o = dict(n=int(len(ex)), start=str(ex.index[0].date()), alpha=a * 252, beta=b, t=t, alpha_train=a1 * 252, t_train=t1, alpha_test=a2 * 252, t_test=t2, alpha_cost2=ac * 252, t_cost2=tc, shift_p=spv,
                                         share_in=float(p.mean()), switches=int((p.diff().fillna(0) != 0).sum()), ann_in=float(ex[held > 0].mean() * 252), ann_out=float(ex[held == 0].mean() * 252), auctions=len(auctions10()))
    return o, pd.DataFrame(dict(pos=p, net=net, ex=ex))


def ta_full(kind):
    o, df = ta_eval(kind); V = {"TA1": {"持有 3 天": dict(n=3), "持有 10 天": dict(n=10)}, "TA2": {"拍卖前 3 天空仓": dict(lo=3), "拍卖前 10 天空仓": dict(lo=10)}}[kind]
    o["variants"] = {lab: (lambda z: dict(alpha=z["alpha"], t=z["t"]))(ta_eval(kind, **kw)[0]) for lab, kw in V.items()}
    ret, rf = bond(); ex = (ret - rf); ex = ex[(ex.index >= "1980-01-01") & (ex.index <= "2026-10-22")]; p = ta_pos(kind, ex.index).shift(1)
    from common import ols_alpha as oa
    held = p.shift(1).fillna(0); net = held * ex - 0.0005 * (p - held).abs(); m = p.notna(); a, _, t = oa(net[m].values, ex[m].values); o["variants"]["晚一天"] = dict(alpha=a * 252, t=t)
    ch = {"择时超额 t ≥ %.1f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段 t 都 ≥ 2": o["t_train"] >= 2 and o["t_test"] >= 2, "平移检验 p ≤ 0.001": o["shift_p"] <= 0.001, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2, "邻近变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
    o["checks"] = {k: bool(v) for k, v in ch.items()}; o["verdict"] = "通过" if all(ch.values()) else ("待观察" if (o["t"] >= 2 and o["alpha_train"] > 0 and o["alpha_test"] > 0) else "失败")
    return o, df


NAMES = {"VF1": (330, "VIX 期货升水（每天的滚动收益 > 0.10 点）就做空前月 VIX 期货"), "VF2": (331, "VIX 期货贴水（滚动收益 < −0.10 点）就做多前月 VIX 期货"),
         "TA1": (332, "10 年期国债拍卖日收盘买入 10 年期国债，持有 5 个交易日"), "TA2": (333, "一直持有 10 年期国债，只在 10 年期拍卖前 5 个交易日空仓")}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        F = vx_front(); F = F[(F.index >= "2013-03-01") & (F.index <= "2026-09-30")].dropna(); roll = (F.f0 - F.vix) / F.left
        print("VIX 期货 %s 到 %s，%d 天；滚动收益 > 0.10 的日子 %.0f%%，< −0.10 的日子 %.1f%%" % (F.index[0].date(), F.index[-1].date(), len(F), 100 * (roll > 0.1).mean(), 100 * (roll < -0.1).mean()))
        ret, _ = bond(); r = ret[(ret.index >= "1980-01-01") & (ret.index <= "2026-10-22")]
        for k in ("TA1", "TA2"): p = ta_pos(k, r.index); print(k, "10 年期拍卖 %d 次；%d 个交易日，持有 %.0f%%，换仓 %d 次" % (len(auctions10()), len(p), 100 * p.mean(), (p.diff().fillna(0) != 0).sum()))
        return
    R = {}
    for k in NAMES:
        o, df = vx_eval(k) if k.startswith("VF") else ta_full(k); o["no"], o["name"], o["id"] = NAMES[k][0], NAMES[k][1], k; R[k] = o; df.to_csv(os.path.join(HERE, "results", "detail90_%s.csv" % k))
        print(o["no"], k, o["verdict"], {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a not in ("by_year", "variants", "checks", "name", "id", "no")}, "| 变体", {a: (round(b["alpha"], 4), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results", "results90.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
