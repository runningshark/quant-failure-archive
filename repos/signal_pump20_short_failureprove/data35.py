"""第 131 条 · 读 K 线和资金费（数据由 dl_stage1.py、dl_stage2.py 下载到 data/）。"""
import numpy as np, pandas as pd
import events24 as E
_cache = {}
def data(sym):
    """返回 (1 小时 K 线（补齐缺的小时，cf = 向前填充的收盘价）, 15 分钟 K 线, 资金费)。"""
    if sym not in _cache:
        h1 = E.hourly(E.load("h1", sym)); h1["cf"] = h1.close.ffill()
        _cache[sym] = (h1, E.load("m15", sym), E.load_funding(sym))
    return _cache[sym]
def funding(fund, h1, t_in, t_out, pe):
    """[t_in, t_out) 之间结算的资金费，对空单的收益（按结算前一小时收盘价折算，和第 124 条一样）。"""
    if not len(fund): return 0.0
    f = fund.loc[t_in - pd.Timedelta(minutes=1): t_out]
    f = f[(f.index.round("min") >= t_in) & (f.index.round("min") < t_out)]
    fp = 0.0
    for ft, rate in f.items():
        c = h1.cf.get(ft.round("min").floor("h") - pd.Timedelta(hours=1), np.nan)
        fp += rate * (c if np.isfinite(c) else pe) / pe
    return fp
