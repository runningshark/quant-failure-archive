"""第二十五轮 · 读 metrics（5 分钟快照）并合成 1 小时：每根 1 小时 K 线用这根 K 线里最后一个 5 分钟快照（HH:55）。"""
import os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
COLS = {"sum_open_interest": "oi", "count_long_short_ratio": "ls_acct", "sum_toptrader_long_short_ratio": "ls_top_pos", "count_toptrader_long_short_ratio": "ls_top_acct"}
def load(sym, t0, pre_days=2, post_days=7):
    fs = []
    for k in range(-pre_days, post_days + 1):
        p = os.path.join(HERE, "data", "metrics", sym, f"{(t0 + pd.Timedelta(days=k)).date()}.csv")
        if os.path.exists(p): fs.append(pd.read_csv(p))
    if not fs: return None
    d = pd.concat(fs); d.index = pd.to_datetime(d.create_time)
    d = d[~d.index.duplicated()].sort_index()
    return d[list(COLS)].rename(columns=COLS).astype(float)
def hourly(m, index):
    """index：1 小时 K 线的开盘时刻。取 [开盘, 开盘 + 55 分钟] 里最后一个快照；没有就是空。"""
    s = m[m.index.minute % 5 == 0]
    key = s.index.floor("h")
    last = s.groupby(key).tail(1)
    last = last[last.index - last.index.floor("h") <= pd.Timedelta(minutes=55)]
    last.index = last.index.floor("h")
    return last.reindex(index)
def coverage(sym, t0):
    m = load(sym, t0)
    if m is None: return 0.0
    idx = pd.date_range(t0 - pd.Timedelta(hours=24), t0 + pd.Timedelta(hours=144), freq="h")
    h = hourly(m, idx)
    return float(h.oi.notna().mean())
