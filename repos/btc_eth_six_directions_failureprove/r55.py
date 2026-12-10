# -*- coding: utf-8 -*-
"""第五十五轮 · 币本位季度合约的期现套利（买现货当保证金、1 倍做空币本位季度合约，全额抵押）。用法：py r55.py [count]"""
import json, os, sys
import numpy as np, pandas as pd
import common as G
HERE = os.path.dirname(os.path.abspath(__file__))
COST, HURDLE, SPREAD = 0.001, 3.7, 0.05
EXP = ["200925", "201225", "210326", "210625", "210924", "211231", "220325", "220624", "220930", "221230", "230331", "230630", "230929", "231229", "240329", "240628", "240927", "241227",
       "250328", "250627", "250926", "251226", "260327", "260626", "260925"]


def daily(path):
    d = pd.read_csv(os.path.join(HERE, "data", path + ".csv")); d.index = pd.to_datetime(d.open_time, unit="ms")
    return d[~d.index.duplicated()].sort_index()[["open", "high", "low", "close"]].astype(float)


def tbill():
    d = pd.read_csv(os.path.join(HERE, "data", "DTB3.csv")); d.columns = ["date", "rate"]; s = pd.to_numeric(d.rate, errors="coerce"); s.index = pd.to_datetime(d.date)
    return (s.dropna() / 100).sort_index()


def trades(coin, cost=COST):
    """每个季度一笔：上一个合约交割日收盘买 1 个币（价格 S0），同时做空名义金额等于 F0 美元的币本位季度合约（价格 F0）；交割日前一天收盘平掉。
    到期时手里有 F0 ÷ F1 个币，值 S1 × F0 ÷ F1 美元。"""
    spot, tb, rows = daily("spot_" + coin + "USDT"), tbill(), []
    for k, e in enumerate(EXP):
        fut = daily("cm/%sUSD_%s" % (coin, e)); T = pd.Timestamp("20" + e)
        t_in = pd.Timestamp("20" + EXP[k - 1]) if k else fut.index[1]
        if t_in not in fut.index: t_in = fut.index[fut.index >= t_in][0]
        t_out = T - pd.Timedelta(days=1)
        S0, F0, S1, F1 = spot.close[t_in], fut.close[t_in], spot.close[t_out], fut.close[t_out]
        days = (t_out - t_in).days; rf = float(tb.loc[:t_in].iloc[-1])
        ret = S1 * F0 / (F1 * S0) - 1.0 - 4 * cost
        hold = fut.loc[t_in + pd.Timedelta(days=1): t_out]
        coins_min = float(F0 / hold.high.max()) if len(hold) else 1.0            # 持有期间账户里的币最少剩下多少（进场时是 1 个）
        rows.append(dict(coin=coin, expiry=T, t_in=t_in, t_out=t_out, days=days, S0=S0, F0=F0, S1=S1, F1=F1, basis_ann=(F0 / S0 - 1) * 365 / days, rf=rf, ret=ret, rf_period=rf * days / 360,
                         excess=ret - rf * days / 360, coins_min=coins_min, exit_gap=(F1 - S1) / S1))
    return pd.DataFrame(rows)


def tstat(x):
    x = np.asarray(x, float); return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 1 and x.std() > 0 else 0.0


def stats(T, gate):
    def series(extra=0.0):
        on = (T.basis_ann >= T.rf + SPREAD) if gate else pd.Series(True, index=T.index)
        return np.where(on, T.excess - extra, 0.0), on
    x, on = series(); x2, _ = series(4 * COST); tr = (T.expiry < "2024-01-01").to_numpy(); yrs = T.days.sum() / 365
    o = dict(n=int(len(T)), n_on=int(on.sum()), mean_q=float(x.mean()), ann_excess=float(x.sum() / yrs), t=tstat(x), t_train=tstat(x[tr]), t_test=tstat(x[~tr]), mean_train=float(x[tr].mean()), mean_test=float(x[~tr].mean()),
             t_cost2=tstat(x2), min_q=float(x.min()), n_neg=int((x < 0).sum()), ann_ret_gross=float(T.ret[on].sum() / yrs))
    o["verdict"] = G.verdict(o["t"], o["t_train"], o["t_test"], o["mean_train"], o["mean_test"], o["t_cost2"], HURDLE)
    return o


SPECS = [dict(no=193, id="C4", name="ETH 币本位季度合约期现套利，每个季度都做", coin="ETH", gate=False)]       # 同一次登记的 C3、C5（BTC）结果是待观察，不在这个仓库里


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for coin in ("ETH",):
            n = [len(daily("cm/%sUSD_%s" % (coin, e))) for e in EXP]
            print("第五十五轮", coin, len(EXP), "个合约，每个合约的日线根数", min(n), "到", max(n))
        return
    out, allT = {}, []
    TT = {c: trades(c) for c in ("ETH",)}
    for sp in SPECS:
        T = TT[sp["coin"]]; o = stats(T, sp["gate"])
        o.update(no=sp["no"], id=sp["id"], name=sp["name"], basis_ann_mean=float(T.basis_ann.mean()), rf_mean=float(T.rf.mean()), coins_min=float(T.coins_min.min()), exit_gap_max=float(T.exit_gap.abs().max()),
                 by_year={int(y): dict(basis_ann=float(g.basis_ann.mean()), rf=float(g.rf.mean()), excess_sum=float(g.excess.sum())) for y, g in T.groupby(T.expiry.dt.year)})
        out[sp["id"]] = o
        print(f"{sp['no']} {sp['id']} {o['verdict']} | {o['n_on']}/{o['n']} 个季度做了 | 每季超额 {o['mean_q']:+.2%}，年化超额 {o['ann_excess']:+.2%}，t {o['t']:.2f} | 训练 {o['mean_train']:+.2%} t {o['t_train']:.2f} / 验证 {o['mean_test']:+.2%} t {o['t_test']:.2f} | 成本翻倍 t {o['t_cost2']:.2f} | 亏的季度 {o['n_neg']}，最差 {o['min_q']:+.2%} | 进场年化价差平均 {o['basis_ann_mean']:.2%}，国债 {o['rf_mean']:.2%}")
    for c in TT: allT.append(TT[c])
    pd.concat(allT).to_csv(os.path.join(HERE, "results", "trades55.csv"), index=False)
    json.dump(out, open(os.path.join(HERE, "results", "results55.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
