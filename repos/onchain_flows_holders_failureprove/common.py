"""第 37–42 轮共用的统计工具（和前几轮同一套写法）。"""
import math
import numpy as np, pandas as pd
def nw_t(x, lags=10):
    """均值的 t 值，标准误用 Newey-West 修正自相关。"""
    x = np.asarray(x, dtype=float); x = x[np.isfinite(x)]; n = len(x)
    if n < 20 or x.std() == 0: return float("nan")
    m = x.mean(); e = x - m; s = (e @ e) / n
    for k in range(1, min(lags, n - 1) + 1): s += 2.0 * (1.0 - k / (lags + 1.0)) * (e[k:] @ e[:-k]) / n
    return m / math.sqrt(s / n) if s > 0 else float("nan")
def ols_alpha(y, x, lags=10):
    """y = alpha + beta·x，返回 (alpha, beta, alpha 的 t)，标准误用 Newey-West。"""
    d = pd.concat([pd.Series(np.asarray(y, float)), pd.Series(np.asarray(x, float))], axis=1).dropna(); yv, xv = d.iloc[:, 0].values, d.iloc[:, 1].values
    X = np.column_stack([np.ones(len(xv)), xv]); b = np.linalg.lstsq(X, yv, rcond=None)[0]; u = yv - X @ b; Xu = X * u[:, None]; S = Xu.T @ Xu
    for k in range(1, lags + 1):
        G = Xu[k:].T @ Xu[:-k]; S += (1.0 - k / (lags + 1.0)) * (G + G.T)
    Xi = np.linalg.inv(X.T @ X); V = Xi @ S @ Xi
    return float(b[0]), float(b[1]), float(b[0] / math.sqrt(V[0, 0]))
def perf(r, ann=365):
    r = pd.Series(r).dropna(); eq = (1.0 + r).cumprod(); sd = r.std() * math.sqrt(ann); mu = r.mean() * ann
    return dict(n=int(len(r)), ret=float(mu), vol=float(sd), sharpe=float(mu / sd) if sd > 0 else float("nan"), t=float(nw_t(r.values)), mdd=float((eq / eq.cummax() - 1.0).min()), total=float(eq.iloc[-1] - 1.0))
def net_returns(pos, ret, cost):
    """pos[t]：第 t 天收盘时决定的仓位。第 t 天的涨跌由前一天决定的仓位吃到；换仓时付成本。"""
    held = pos.shift(1).fillna(0.0)
    return held * ret - cost * (pos - held).abs()
def shift_test(pos, ret, cost, gap=180):
    """平移检验：把仓位序列相对价格首尾相接地平移 gap 到 N−gap 天，每次算择时超额；p = 不低于真实值的比例。"""
    p, r = pos.values.astype(float), ret.values.astype(float); n = len(p)
    def alpha(q):
        held = np.concatenate([[0.0], q[:-1]]); net = held * r - cost * np.abs(q - held)
        return net.mean() - np.cov(net, r, bias=True)[0, 1] / r.var() * r.mean()
    real = alpha(p); al = np.array([alpha(np.roll(p, k)) for k in range(gap, n - gap + 1)])
    return float(((al >= real).sum() + 1.0) / (len(al) + 1.0)), int(len(al))
def verdict(t_all, t_tr, t_te, m_tr, m_te, t_cost2, hurdle, extra_pass=True):
    """通过：全样本 t ≥ hurdle，训练段、验证段 t 都 ≥ 2，成本翻倍 t ≥ 2（另加 extra_pass）。待观察：全样本 t ≥ 2 且两段平均都为正。其余失败。"""
    if t_all >= hurdle and t_tr >= 2 and t_te >= 2 and t_cost2 >= 2 and extra_pass: return "通过"
    if t_all >= 2 and m_tr > 0 and m_te > 0: return "待观察"
    return "失败"
