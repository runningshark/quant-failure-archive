# -*- coding: utf-8 -*-
"""第六十四轮 · 定投加安全单的机器人（3Commas 式的 DCA 机器人），BTC、ETH 永续，1 小时线。用法：py r64.py [count]
规则：空仓时在下一根开盘买 1 份（底仓）。之后价格比底仓价每低 dev，就再买一份安全单，一共 n_so 份，份数依次是 1、vs、vs²…（底仓价下方 dev、2·dev、… 处的限价单，开盘就低于的按开盘价）。
持仓的平均成本上方 tp 处挂止盈，碰到就全部卖出（开盘就高于的按开盘价；同一根里有安全单成交的不算止盈），下一根开盘重新开始。不设止损。本金 = 全部买满要用的钱，收益按本金算。"""
import json, os, sys
import numpy as np, pandas as pd
import common as G, pa_engine as E
HERE = os.path.dirname(os.path.abspath(__file__))
HURDLE, SPLIT = 3.75, pd.Timestamp("2024-01-01")
FEE = 0.0010        # 每次成交单边（和日线择时各轮相同）
_S = {}


def series(sym):
    if not _S:
        for S in E.load():
            if S.sym in ("BTCUSDT", "ETHUSDT"): _S[S.sym] = S
    return _S[sym]


def bot(sym, dev=0.02, n_so=5, vs=2.0, tp=0.015, fee=FEE, late=0):
    """返回 (每天的净收益（按本金），每天收盘时的仓位占本金的比例，交易列表)。late=1：每笔成交价按下一根的开盘价算（晚一根）不适用于限价单，这里只把“重新开始”晚一根。"""
    S = series(sym); sizes = [1.0] + [vs ** i for i in range(n_so)]; cap = float(sum(sizes))
    units = cost = 0.0; k = 0; base = np.nan; wait = 1 + late
    cash = 0.0                                    # 已实现盈亏（按“份”的本金）
    eq = np.zeros(S.n); expo = np.zeros(S.n); deals = []; t0 = None
    for t in range(S.n):
        o, h, l, c = S.o[t], S.h[t], S.l[t], S.c[t]
        if units == 0.0:
            wait -= 1
            if wait <= 0 and S.inu[t]:
                base = o; units = sizes[0] / o; cost = sizes[0]; cash -= sizes[0] * fee; k = 1; t0 = t
        if units > 0.0:
            filled = False                         # 这一根有没有安全单成交
            while k < len(sizes) and l <= base * (1 - dev * k):
                px = min(o, base * (1 - dev * k)); units += sizes[k] / px; cost += sizes[k]; cash -= sizes[k] * fee; k += 1; filled = True
            avg = cost / units; tgt = avg * (1 + tp)
            cash -= units * c * S.fh[t]            # 多头付资金费
            if h >= tgt and not filled:            # 同一根里既有安全单成交、又碰到新的止盈价的，先后顺序看不出来，保守起见这一根不算止盈
                px = max(o, tgt)
                cash += units * px - cost - units * px * fee
                deals.append(dict(start=int(S.t[t0]), end=int(S.t[t]), bars=t - t0 + 1, fills=k, ret=(units * px - cost) / cap))
                units = cost = 0.0; k = 0; wait = 1 + late
        eq[t] = (cash + (units * c - cost)) / cap; expo[t] = units * c / cap
    idx = pd.to_datetime(S.t, unit="ms")
    e = pd.Series(eq, index=idx).resample("D").last().ffill(); x = pd.Series(expo, index=idx).resample("D").last().ffill()
    und = pd.Series(S.c, index=idx).resample("D").last().ffill().pct_change()
    return e.diff().fillna(e.iloc[0]), x, und, pd.DataFrame(deals)


SPECS = [dict(no=245, id="B1", name="BTC：定投加安全单的机器人（偏离 2% 加仓、份数翻倍、最多 5 次、止盈 1.5%）", sym="BTCUSDT"),
         dict(no=246, id="B2", name="ETH：定投加安全单的机器人（同上）", sym="ETHUSDT")]
VAR = [("偏离 1%", dict(dev=0.01)), ("偏离 4%", dict(dev=0.04)), ("份数不翻倍", dict(vs=1.0)), ("止盈 3%", dict(tp=0.03)), ("最多 8 次", dict(n_so=8))]


def stats(r, und):
    a, b, t = G.ols_alpha(r.iloc[1:], und.iloc[1:]); m = r.index[1:] < SPLIT
    atr, _, ttr = G.ols_alpha(r.iloc[1:][m], und.iloc[1:][m]); ate, _, tte = G.ols_alpha(r.iloc[1:][~m], und.iloc[1:][~m])
    eq = r.cumsum()
    return dict(alpha=a * 365, beta=b, t=t, alpha_train=atr * 365, t_train=ttr, alpha_test=ate * 365, t_test=tte, ret=float(r.mean() * 365), mdd=float((eq - eq.cummax()).min()), worst_day=float(r.min()))


def main():
    out = {}
    for sp in SPECS:
        r, x, und, deals = bot(sp["sym"])
        if len(sys.argv) > 1 and sys.argv[1] == "count":
            print(sp["id"], "完成的轮数", len(deals), "；买满（6 次成交）的", int((deals.fills == 6).sum()), "轮；一轮最长", int(deals.bars.max()), "根；平均仓位占本金", round(float(x.mean()), 3)); continue
        o = stats(r, und); o2 = stats(bot(sp["sym"], fee=2 * FEE)[0], und); o0 = stats(bot(sp["sym"], fee=0.0)[0], und); ol = stats(bot(sp["sym"], late=1)[0], und)
        o.update(no=sp["no"], id=sp["id"], name=sp["name"], t_cost2=o2["t"], alpha_cost2=o2["alpha"], t_cost0=o0["t"], alpha_cost0=o0["alpha"], alpha_late=ol["alpha"], deals=int(len(deals)), full=int((deals.fills == 6).sum()), longest_bars=int(deals.bars.max()),
                 win=float((deals.ret > 0).mean()), avg_expo=float(x.mean()), hold_ret=float(und.mean() * 365), hold_mdd=float(((1 + und.fillna(0)).cumprod() / (1 + und.fillna(0)).cumprod().cummax() - 1).min()), open_loss=float(r.cumsum().iloc[-1] - deals.ret.sum()))
        o["variants"] = {}
        for lab, kw in VAR:
            s2 = stats(bot(sp["sym"], **kw)[0], und); o["variants"][lab] = dict(alpha=s2["alpha"], t=s2["t"], mdd=s2["mdd"], ret=s2["ret"])
        c = {"对标的回归后的超额 t ≥ %.2f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段超额的 t 都 ≥ 2": o["t_train"] >= 2 and o["t_test"] >= 2, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2, "邻近变体的超额全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
        o["checks"] = c
        o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["alpha_train"] > 0 and o["alpha_test"] > 0 and c["邻近变体的超额全部为正"]) else "失败")
        out[sp["id"]] = o
        print(f"{sp['no']} {sp['id']} {o['verdict']} | 按本金年化 {o['ret']:+.1%}，最大回撤 {o['mdd']:+.1%}（一直持有 年化 {o['hold_ret']:+.1%}，回撤 {o['hold_mdd']:+.0%}）| 超额 {o['alpha']:+.1%}（t {o['t']:.2f}，贝塔 {o['beta']:.2f}），训练 {o['alpha_train']:+.1%}（t {o['t_train']:.2f}）/ 验证 {o['alpha_test']:+.1%}（t {o['t_test']:.2f}）| 成本翻倍 t {o['t_cost2']:.2f}，零成本 {o['alpha_cost0']:+.1%} | {o['deals']} 轮，胜率 {o['win']:.0%}，买满 {o['full']} 轮，最长 {o['longest_bars']} 根，平均仓位 {o['avg_expo']:.0%}")
        print("    变体（超额 / t / 回撤）：" + "；".join(f"{k} {v['alpha']:+.1%}（{v['t']:.2f}，{v['mdd']:+.0%}）" for k, v in o["variants"].items()), flush=True)
    if out: json.dump(out, open(os.path.join(HERE, "results", "results64.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
