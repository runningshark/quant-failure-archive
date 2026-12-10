# -*- coding: utf-8 -*-
"""第五十一轮 · 期权的其他结构：每周卖 5% 虚值看涨（备兑）、卖 5% 虚值看跌、风险逆转（卖看跌买看涨）。Deribit 的真实成交价。用法：py r51.py [count]"""
import json, math, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("OPT_DATA", os.path.join(HERE, "data", "deribit"))
SPLIT, HURDLE = pd.Timestamp("2024-01-01"), 3.7
FEE_OPEN, FEE_SETTLE = 0.0003, 0.00015
WINDOWS = {"am": (8.5, 12.5), "pm": (12.5, 16.5)}
MAX_OFF = 0.03
DB = {}


def data(cur):
    if cur not in DB:
        t = pd.read_csv(os.path.join(DATA, "trades_%s.csv.gz" % cur)); t["friday"] = pd.to_datetime(t.friday)
        t["hour"] = (t.time_ms / 1000.0 - (t.friday - pd.Timestamp(0)).dt.total_seconds()) / 3600.0
        t["usd"] = t.price * t.index_price
        d = pd.read_csv(os.path.join(DATA, "delivery_%s.csv" % cur), index_col=0, parse_dates=True)["price"]
        DB[cur] = (t, d)
    return DB[cur]


def vwap(g, col):
    return float((g[col] * g.amount).sum() / g.amount.sum())


def near(g, target):
    ks = np.array(sorted(g.strike.unique()), float)
    if not len(ks): return None
    k = float(ks[np.argmin(np.abs(ks - target))])
    return k if abs(k / target - 1.0) <= MAX_OFF else None


def weeks(cur, kind, off=0.05, window="am", sell_mult=1.0, buy_mult=1.0, fee_mult=1.0):
    """每个周五一行。kind：call = 卖看涨（行权价离现价 +off）；put = 卖看跌（−off）；rr = 卖看跌（−off）同时买看涨（+off）。
    卖出的腿用窗口内“主动卖出”成交的加权均价（卖给买一），买入的腿用“主动买入”成交的加权均价（从卖一买）。收益按美元、名义金额等于进场时的现价。"""
    T, deliv = data(cur); lo, hi = WINDOWS[window]
    T = T[(T.hour >= lo) & (T.hour < hi)]; rows = []
    for f, g in T.groupby("friday"):
        exp = f + pd.Timedelta(days=7)
        if exp not in deliv.index: continue
        idx = float(g.index_price.median()); st = float(deliv[exp])
        sell, buy = g[g.direction == "sell"], g[g.direction == "buy"]
        legs = []                                   # (成交, 方向 +1 买 / −1 卖, 类型, 行权价)
        if kind in ("call",):
            k = near(sell[sell.type == "C"], idx * (1 + off))
            if k is None: continue
            legs.append((sell[(sell.type == "C") & (sell.strike == k)], -1, "C", k))
        if kind in ("put", "rr"):
            k = near(sell[sell.type == "P"], idx * (1 - off))
            if k is None: continue
            legs.append((sell[(sell.type == "P") & (sell.strike == k)], -1, "P", k))
        if kind == "rr":
            k = near(buy[buy.type == "C"], idx * (1 + off))
            if k is None: continue
            legs.append((buy[(buy.type == "C") & (buy.strike == k)], 1, "C", k))
        used = pd.concat([x[0] for x in legs]); s0 = vwap(used, "index_price")
        r = 0.0
        for gl, side, typ, k in legs:
            prem = vwap(gl, "usd") * (sell_mult if side < 0 else buy_mult)
            pay = max(st - k, 0.0) if typ == "C" else max(k - st, 0.0)
            r += side * (pay - prem) / s0 - (FEE_OPEN + FEE_SETTLE) * fee_mult
        rows.append(dict(friday=f, expiry=exp, s0=s0, st=st, move=st / s0 - 1.0, r=r, n_trades=len(used), strikes="/".join("%g" % x[3] for x in legs)))
    return pd.DataFrame(rows).set_index("expiry")


def series(cur, kind, **kw):
    w = weeks(cur, kind, **kw); w = w[w.friday >= "2019-07-01"]
    full = pd.date_range(w.index[0], w.index[-1], freq="7D")
    _, deliv = data(cur)
    und = deliv.reindex(full) / deliv.reindex(full - pd.Timedelta(days=7)).values - 1.0
    return w.r.reindex(full).fillna(0.0), und, w


def nw_alpha(y, x, lags=4):
    d = pd.concat([y, x], axis=1).dropna()
    if len(d) < 20: return float("nan"), float("nan"), float("nan")
    yv, A = d.iloc[:, 0].values, np.column_stack([np.ones(len(d)), d.iloc[:, 1].values])
    b = np.linalg.lstsq(A, yv, rcond=None)[0]; u = yv - A @ b; Au = A * u[:, None]; Sm = Au.T @ Au
    for k in range(1, lags + 1):
        Gm = Au[k:].T @ Au[:-k]; Sm += (1.0 - k / (lags + 1.0)) * (Gm + Gm.T)
    Ai = np.linalg.inv(A.T @ A)
    return float(b[0]), float(b[1]), float(b[0] / math.sqrt((Ai @ Sm @ Ai)[0, 0]))


def st3(r, und):
    out = {}
    for key, m in (("all", r.index == r.index), ("train", r.index < SPLIT), ("test", r.index >= SPLIT)):
        a, b, t = nw_alpha(r[m], und[m]); x = r[m]
        out[key] = dict(n=int(m.sum()), alpha=a * 52, beta=b, t=t, mean=float(x.mean() * 52), worst=float(x.min()), win=float((x > 0).mean()))
    return out


SPECS = [dict(no=n, id=i, name=nm, cur=c, kind=k) for n, i, nm, c, k in (
    (195, "O1", "BTC 每周卖 5% 虚值看涨（备兑的那条腿）", "BTC", "call"), (196, "O2", "ETH 每周卖 5% 虚值看涨（备兑的那条腿）", "ETH", "call"),
    (197, "O3", "BTC 每周卖 5% 虚值看跌", "BTC", "put"), (198, "O4", "ETH 每周卖 5% 虚值看跌", "ETH", "put"),
    (199, "O5", "BTC 每周风险逆转（卖 5% 虚值看跌、买 5% 虚值看涨）", "BTC", "rr"), (200, "O6", "ETH 每周风险逆转（卖 5% 虚值看跌、买 5% 虚值看涨）", "ETH", "rr"))]
VAR = [("行权价离现价 3%", dict(off=0.03)), ("行权价离现价 8%", dict(off=0.08)), ("进场窗口 12:30–16:30", dict(window="pm"))]
STRESS = [("卖出价打 95 折、买入价加 5%", dict(sell_mult=0.95, buy_mult=1.05)), ("费用翻倍", dict(fee_mult=2.0))]


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for sp in SPECS:
            r, und, w = series(sp["cur"], sp["kind"])
            print("第五十一轮", sp["id"], str(r.index[0].date()), "到", str(r.index[-1].date()), len(r), "周，其中找到合适行权价的", len(w), "周；每周用到的成交笔数中位数", int(w.n_trades.median()))
        return
    out = {}
    for sp in SPECS:
        r, und, w = series(sp["cur"], sp["kind"]); s = st3(r, und); a = s["all"]
        o = dict(no=sp["no"], id=sp["id"], name=sp["name"], start=str(r.index[0].date()), end=str(r.index[-1].date()), weeks=int(len(r)), weeks_traded=int(len(w)), stats=s,
                 hold=dict(mean=float(und.mean() * 52), sharpe=float(und.mean() / und.std() * math.sqrt(52))), combo_sharpe=float((und + r).mean() / (und + r).std() * math.sqrt(52)),
                 worst5=[(str(d.date()), float(v)) for d, v in r.nsmallest(5).items()], sum_all=float(r.sum()), sum_worst5=float(r.nsmallest(5).sum()),
                 yearly={int(y): float(r[r.index.year == y].sum()) for y in sorted(set(r.index.year))})
        o["stress"] = {}; o["variants"] = {}
        for lab, kw in STRESS:
            rr, uu, _ = series(sp["cur"], sp["kind"], **kw); x = st3(rr, uu)["all"]; o["stress"][lab] = dict(alpha=x["alpha"], t=x["t"])
        for lab, kw in VAR:
            rr, uu, ww = series(sp["cur"], sp["kind"], **kw); x = st3(rr, uu)["all"]; o["variants"][lab] = dict(alpha=x["alpha"], t=x["t"], weeks=int(len(ww)))
        c = {"对标的涨跌回归后的超额 t ≥ %.1f" % HURDLE: a["t"] >= HURDLE, "训练段、验证段超额都为正且 t ≥ 2": s["train"]["alpha"] > 0 and s["test"]["alpha"] > 0 and s["train"]["t"] >= 2 and s["test"]["t"] >= 2,
             "压力测试后超额仍为正": all(v["alpha"] > 0 for v in o["stress"].values()), "邻近变体超额全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
        o["checks"] = c
        o["verdict"] = "通过" if all(c.values()) else ("待观察" if (a["t"] >= 2 and s["train"]["alpha"] > 0 and s["test"]["alpha"] > 0 and c["压力测试后超额仍为正"]) else "失败")
        out[sp["id"]] = o
        w.assign(id=sp["id"]).to_csv(os.path.join(HERE, "results", "weeks51_%s.csv" % sp["id"]))
        print(f"{sp['no']} {sp['id']} {o['verdict']} | {o['weeks_traded']}/{o['weeks']} 周 | 超额 {a['alpha']:+.1%}/年（t {a['t']:.2f}），贝塔 {a['beta']:+.2f}，平均 {a['mean']:+.1%}/年，胜率 {a['win']:.0%}，最差一周 {a['worst']:+.1%} | 训练 {s['train']['alpha']:+.1%} t {s['train']['t']:.2f} / 验证 {s['test']['alpha']:+.1%} t {s['test']['t']:.2f} | 压力 " + "，".join(f"{v['alpha']:+.1%}" for v in o["stress"].values()) + " | 变体 " + "，".join(f"{k} {v['alpha']:+.1%}（t {v['t']:.2f}）" for k, v in o["variants"].items()))
    json.dump(out, open(os.path.join(HERE, "results", "results51.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
