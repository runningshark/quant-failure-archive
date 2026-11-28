"""第二十四轮 · 找事件：1 小时收盘价 ≥ 24 小时前收盘价的 2 倍（“24 小时翻倍”）。"""
import os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
START, END = pd.Timestamp("2020-01-01 00:00"), pd.Timestamp("2026-10-24 23:00")
GAP = pd.Timedelta(days=30)          # 前 30 天里不能有别的触发
HIST = pd.Timedelta(days=30)         # 上市满 30 天
PRE, POST = pd.Timedelta(days=30), pd.Timedelta(hours=144)   # 指标预热 30 天；开仓窗口 72 小时 + 最长持有 72 小时
MAX_MISS_H1, MAX_MISS_M15 = 6, 24

def _ms(t):
    t = t.astype("int64").to_numpy()
    return pd.to_datetime(np.where(t > 10**14, t // 1000, t), unit="ms")

def load(kind, sym):
    d = pd.read_csv(os.path.join(HERE, "data", kind, sym + ".csv"))
    d.index = _ms(d.open_time)
    d = d[~d.index.duplicated()].sort_index()
    return d[["open", "high", "low", "close", "volume", "qvol", "taker_buy_vol"]].astype(float)

def load_funding(sym):
    p = os.path.join(HERE, "data", "funding", sym + ".csv")
    d = pd.read_csv(p)
    if not len(d): return pd.Series(dtype=float)
    s = pd.Series(d.last_funding_rate.astype(float).to_numpy(), index=_ms(d.calc_time))
    return s[~s.index.duplicated()].sort_index()

def listing(sym):
    d = pd.read_csv(os.path.join(HERE, "data", "d1", sym + ".csv"), usecols=["open_time"])
    return _ms(d.open_time.iloc[:1])[0]

def hourly(d):
    return d.reindex(pd.date_range(d.index[0], d.index[-1], freq="h"))

def triggers(h):
    c = h.close
    prev = c.shift(24)
    return c.index[((c >= 2 * prev) & prev.notna()).to_numpy()]

def find_events():
    rows, drop = [], {"上市不满 30 天": 0, "前 30 天已有触发": 0, "1 小时 K 线缺口太多": 0, "15 分钟 K 线缺口太多": 0, "数据提前结束": 0}
    for f in sorted(os.listdir(os.path.join(HERE, "data", "h1"))):
        sym = f[:-4]
        d = load("h1", sym)
        if len(d) < 50: continue
        h = hourly(d)
        tr = triggers(h)
        lst = listing(sym)
        m15 = None
        for t0 in tr:
            if not (START <= t0 <= END): continue
            if ((tr < t0) & (tr > t0 - GAP)).any():
                drop["前 30 天已有触发"] += 1; continue
            if t0 - lst < HIST:
                drop["上市不满 30 天"] += 1; continue
            if d.index[-1] < t0 + POST:
                drop["数据提前结束"] += 1; continue
            w = h.loc[t0 - PRE: t0 + POST]
            if w.close.isna().sum() > MAX_MISS_H1 or w.index[0] > t0 - PRE:
                drop["1 小时 K 线缺口太多"] += 1; continue
            if m15 is None: m15 = load("m15", sym)
            q = m15.loc[t0 - PRE: t0 + POST + pd.Timedelta(minutes=45)]
            if len(q) < 4 * len(w) - MAX_MISS_M15:
                drop["15 分钟 K 线缺口太多"] += 1; continue
            rows.append({"symbol": sym, "t0": t0, "close0": h.close[t0], "close_24h_ago": h.close[t0 - pd.Timedelta(hours=24)]})
    ev = pd.DataFrame(rows).sort_values(["t0", "symbol"]).reset_index(drop=True)
    return ev, drop

if __name__ == "__main__":
    ev, drop = find_events()
    ev.to_csv(os.path.join(HERE, "data", "events.csv"), index=False)
    print("事件", len(ev), "合约", ev.symbol.nunique())
    print("去掉的触发：", drop)
    print("按年：", ev.groupby(ev.t0.dt.year).size().to_dict())
    print("训练段（2023 年底以前）", int((ev.t0 < "2024-01-01").sum()), "验证段", int((ev.t0 >= "2024-01-01").sum()))
    print("周数", ev.t0.dt.to_period("W").nunique(), "单周最多", ev.t0.dt.to_period("W").value_counts().max())
