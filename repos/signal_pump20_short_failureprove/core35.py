"""第三十五轮核心：信号后 24 小时内拉高到 1.2×P 才开空，四种出场。"""
import numpy as np, pandas as pd
COST = 0.001
PUMP, WAIT = 1.2, pd.Timedelta(hours=24)
Q = pd.Timedelta(minutes=15)
def trade(m15, t_sig, P, funding=lambda t_in, t_out, pe: 0.0, cost=COST):
    """m15：15 分钟 K 线（索引=开盘时间）。返回 dict(entry_time, E, X1..X4 收益与类型) 或 None。"""
    q = m15.loc[t_sig: t_sig + WAIT - Q]
    hit = np.flatnonzero(q.high.to_numpy() >= PUMP * P)
    if not len(hit): return None
    k = q.index[hit[0]]; E = PUMP * P
    b = m15.loc[k: k + 96 * Q]                       # 第 k 根到第 k+96 根
    if len(b) < 2: return None
    hi, lo, cl = b.high.to_numpy(), b.low.to_numpy(), b.close.to_numpy()
    t_in = k + Q
    def close_at(i):                                 # 第 i 根收盘平（缺 K 线时用到那时为止最后一根）
        j = min(i, len(b) - 1); return cl[j], b.index[j] + Q
    def run(last, tp):
        # 第 0 根：最高价算爆仓；收盘价判断止盈（最低价不用）
        if hi[0] >= 2 * E: return "爆仓", -1 - cost
        if tp is not None and cl[0] <= E * (1 - tp): return "止盈", tp - 2 * cost + funding(t_in, b.index[0] + Q, E)
        for i in range(1, min(last, len(b) - 1) + 1):
            if hi[i] >= 2 * E: return "爆仓", -1 - cost
            if tp is not None and lo[i] <= E * (1 - tp): return "止盈", tp - 2 * cost + funding(t_in, b.index[i] + Q, E)
        px, t_out = close_at(last)
        return "到点", (E - px) / E - 2 * cost + funding(t_in, t_out, E)
    out = dict(entry_time=k, E=E)
    for name, last, tp in (("X1", 1, None), ("X2", 1, 0.05), ("X3", 96, None), ("X4", 96, 0.10)):
        out[name + "_kind"], out[name] = run(last, tp)
    return out
