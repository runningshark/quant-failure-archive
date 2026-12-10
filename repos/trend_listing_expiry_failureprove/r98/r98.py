# -*- coding: utf-8 -*-
"""第九十八轮（第 363–368 条）：用户给的组合思路——均线定方向、N 日新高突破进场、ATR 定止损和仓位，加资金费 / 持仓量风控、成交量确认（BTC、ETH 现货日线）。
用法：py r98.py count | py r98.py"""
import json, os, sys
import numpy as np, pandas as pd
from tharness import evaluate
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); HURDLE = 3.8; END = "2026-10-30"


def ohlc(c):
    x = pd.read_csv(os.path.join(D, "spot_%sUSDT.csv" % c)); x.index = pd.to_datetime(x.open_time, unit="ms"); return x[["open", "high", "low", "close", "volume"]].astype(float)


def atr(x, n=14):
    pc = x.close.shift(1); tr = pd.concat([x.high - x.low, (x.high - pc).abs(), (x.low - pc).abs()], axis=1).max(axis=1); return tr.rolling(n).mean()


def crowded(c, idx, q=0.9, oi_jump=0.20):
    """第 d 天收盘时“过热”：最近 7 天资金费平均 ≥ 之前 365 天里这个平均值的 90% 分位，或持仓量（币的个数）3 天涨了 20% 以上。只用第 d 天收盘以前的数据。"""
    f = pd.read_csv(os.path.join(D, "funding_events_btc_eth.csv")); f = f[f.sym == c + "USDT"]; f.index = pd.to_datetime(f.calc_time, unit="ms")
    f7 = pd.Series([f.rate[(f.index < d + pd.Timedelta(days=1)) & (f.index >= d - pd.Timedelta(days=6))].mean() for d in idx], index=idx)
    hi = pd.Series([f7[(f7.index < d) & (f7.index >= d - pd.Timedelta(days=365))].quantile(q) if (f7.index < d).sum() >= 180 else np.nan for d in idx], index=idx)
    o = pd.read_csv(os.path.join(D, "oi_daily.csv")); o = o[o.sym == c + "USDT"]; o.index = pd.to_datetime(o.date); oi = o.oi.reindex(idx)
    flag = (f7 >= hi) | (oi / oi.shift(3) - 1 > oi_jump); ok = hi.notna() & oi.notna() & oi.shift(3).notna(); return flag.where(ok)


def system(x, ma=200, n_in=20, n_out=10, k=2.0, risk=0.01, vol=False, over=None):
    """每天收盘决定第二天的仓位（占资金的比例，0 到 1）。"""
    sma = x.close.rolling(ma).mean(); hh = x.high.rolling(n_in).max().shift(1); ll = x.low.rolling(n_out).min().shift(1); a = atr(x); vma = x.volume.rolling(20).mean().shift(1)
    pos = []; w = 0.0; stop = np.nan
    for d, c in x.close.items():
        if np.isnan(sma[d]) or np.isnan(a[d]) or np.isnan(hh[d]): pos.append(np.nan); continue
        if w == 0:
            if c > sma[d] and c > hh[d] and (not vol or x.volume[d] > vma[d]): w = min(1.0, risk * c / (k * a[d])); stop = c - k * a[d]
        elif c < stop or c < ll[d] or c < sma[d]: w = 0.0
        ww = w
        if over is not None and w > 0:
            fl = over.get(d, np.nan)
            if np.isnan(fl): pos.append(np.nan); continue
            ww = w * (0.5 if fl else 1.0)
        pos.append(ww)
    return pd.Series(pos, index=x.index)


START = {"S0": "2018-03-15", "S1": None, "S2": "2018-03-15"}; SPLIT0 = pd.Timestamp("2022-01-01"); SPLIT1 = pd.Timestamp("2024-01-01")
# 公开版只保留失败的两条（366、368）；同一轮其余几条不在这里公开
NAMES = {("S1", "ETH"): 366, ("S2", "ETH"): 368}
DESC = {"S0": "基础版：收盘在 200 日均线上方、创 20 日新高就做多；止损 2 倍 ATR，按“打到止损亏 1%”定仓位；跌破 10 日新低或 200 日均线就出场",
        "S1": "基础版加风控：资金费过热或持仓量 3 天涨 20% 以上时仓位减半", "S2": "基础版加成交量确认：突破那天的成交量要大于之前 20 天平均"}


def run(kind, c, **kw):
    x = ohlc(c); over = None
    if kind == "S1":
        cr = crowded(c, x.index); over = cr.to_dict(); s = system(x, over=over, **kw); return s.where(s.index >= cr.first_valid_index()), x.close   # 资金费、持仓量都有数据以后才开始
    return system(x, vol=(kind == "S2"), over=over, **kw), x.close


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for (kind, c), no in NAMES.items():
            p, px = run(kind, c); st = START[kind] or str(p.dropna().index[0].date()); q = p[(p.index >= st) & (p.index <= END)].dropna()
            print(no, kind, c, "%s 起 %d 天；在场 %.0f%% 的天数，在场时平均仓位 %.0f%%；进场 %d 次" % (q.index[0].date(), len(q), 100 * (q > 0).mean(), 100 * q[q > 0].mean(), ((q > 0) & (q.shift(1).fillna(0) == 0)).sum()))
        return
    R = {}
    for (kind, c), no in NAMES.items():
        p, px = run(kind, c); st = START[kind] or str(p.dropna().index[0].date()); sp = SPLIT1 if kind == "S1" else SPLIT0
        var = {"55 日突破、20 日出场": run(kind, c, n_in=55, n_out=20)[0], "150 日均线": run(kind, c, ma=150)[0], "止损 3 倍 ATR": run(kind, c, k=3.0)[0], "晚一天": p.shift(1)}
        o, df = evaluate(p, px, st, END, sp, HURDLE, variants=var); o["no"], o["id"], o["name"] = no, "%s_%s" % (kind, c), DESC[kind] + "（%s）" % c
        R[o["id"]] = o; df.to_csv(os.path.join(HERE, "results", "detail98_%s.csv" % o["id"]))
        print(no, o["id"], o["verdict"], {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a in ("start", "alpha", "t", "t_train", "t_test", "shift_p", "t_cost2", "share_in", "sharpe_rule", "sharpe_hold", "mdd", "mdd_hold", "eq_rule", "eq_hold")}, "| 变体", {a: (round(b["alpha"], 3), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results", "results98.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
