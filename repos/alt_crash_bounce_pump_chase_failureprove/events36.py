"""第三十六轮 · 找事件。A：1 小时收盘价 ≤ 24 小时前收盘价的一半（“24 小时腰斩”）；B：1 小时收盘价 ≥ 24 小时前收盘价的 1.5 倍（“24 小时涨五成”）。"""
import os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
START, END = pd.Timestamp("2020-01-01 00:00"), pd.Timestamp("2026-10-24 23:00")
GAP = pd.Timedelta(days=30); HIST = pd.Timedelta(days=30)
PRE, POST = pd.Timedelta(days=30), pd.Timedelta(hours=96)      # 指标预热 30 天；开仓窗口 24 小时 + 最长持有 72 小时
MAX_MISS_H1 = 6
def _ms(t):
    t = t.astype("int64").to_numpy()
    return pd.to_datetime(np.where(t > 10**14, t // 1000, t), unit="ms")
def load(sym):
    d = pd.read_csv(os.path.join(HERE, "data", "h1", sym + ".csv"))
    d.index = _ms(d.open_time); d = d[~d.index.duplicated()].sort_index()
    return d[["open", "high", "low", "close", "volume"]].astype(float)
def load_funding(sym):
    d = pd.read_csv(os.path.join(HERE, "data", "funding", sym + ".csv"))
    if not len(d): return pd.Series(dtype=float)
    s = pd.Series(d.last_funding_rate.astype(float).to_numpy(), index=_ms(d.calc_time))
    return s[~s.index.duplicated()].sort_index()
def listing(sym):
    d = pd.read_csv(os.path.join(HERE, "data", "d1", sym + ".csv"), usecols=["open_time"])
    return _ms(d.open_time.iloc[:1])[0]
def hourly(d):
    return d.reindex(pd.date_range(d.index[0], d.index[-1], freq="h"))
def triggers(h, group):
    c = h.close; prev = c.shift(24)
    cond = (c <= 0.5 * prev) if group == "A" else (c >= 1.5 * prev)
    return c.index[(cond & prev.notna()).to_numpy()]
def find_events(group):
    rows, drop = [], {"上市不满 30 天": 0, "前 30 天已有触发": 0, "1 小时 K 线缺口太多": 0, "数据提前结束": 0}
    for f in sorted(os.listdir(os.path.join(HERE, "data", "h1"))):
        sym = f[:-4]; d = load(sym)
        if len(d) < 50: continue
        h = hourly(d); tr = triggers(h, group); lst = listing(sym)
        for t0 in tr:
            if not (START <= t0 <= END): continue
            if ((tr < t0) & (tr > t0 - GAP)).any(): drop["前 30 天已有触发"] += 1; continue
            if t0 - lst < HIST: drop["上市不满 30 天"] += 1; continue
            if d.index[-1] < t0 + POST: drop["数据提前结束"] += 1; continue
            w = h.loc[t0 - PRE: t0 + POST]
            if w.close.isna().sum() > MAX_MISS_H1 or w.index[0] > t0 - PRE: drop["1 小时 K 线缺口太多"] += 1; continue
            rows.append({"symbol": sym, "t0": t0, "close0": h.close[t0], "close_24h_ago": h.close[t0 - pd.Timedelta(hours=24)]})
    ev = pd.DataFrame(rows).sort_values(["t0", "symbol"]).reset_index(drop=True)
    return ev, drop
if __name__ == "__main__":
    for g in "AB":
        ev, drop = find_events(g)
        ev.to_csv(os.path.join(HERE, "data", f"events_{g}.csv"), index=False)
        print(g, "事件", len(ev), "合约", ev.symbol.nunique(), "| 去掉的触发：", drop)
        print("  按年：", ev.groupby(ev.t0.dt.year).size().to_dict(), "| 训练段（2025 年及以前）", int((ev.t0 < "2026-01-01").sum()), "验证段", int((ev.t0 >= "2026-01-01").sum()),
              "| 周数", ev.t0.dt.to_period("W").nunique(), "单周最多", ev.t0.dt.to_period("W").value_counts().max())
