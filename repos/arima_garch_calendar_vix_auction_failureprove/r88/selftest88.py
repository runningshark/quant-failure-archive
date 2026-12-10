# -*- coding: utf-8 -*-
"""第八十八轮自检。用法：py selftest88.py"""
import warnings; warnings.filterwarnings("ignore")
import json, os, numpy as np, pandas as pd
import r88 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
px = R.price("BTC"); y = (np.log(px).diff() * 100).fillna(0.0).values; i = R.refit_days(px)[100]
# 1 ARIMA：自己写的递推预测和 statsmodels 用同样参数给出的一步预测一致
from statsmodels.tsa.arima.model import ARIMA
w = y[i - 729: i + 1]; r = ARIMA(w, order=(1, 0, 1), trend="c").fit(); _, out, o = R._arima_block((y, i, 730, [(1, 1)], 7))
ok(abs(out[0] - float(r.forecast(1)[0])) < 0.05 * max(1e-9, abs(float(r.forecast(1)[0]))) + 1e-3, "1 ARMA(1,1) 递推的一步预测 %.5f 和 statsmodels %.5f 一致（差 < 5%%，递推的残差从 0 开始）" % (out[0], float(r.forecast(1)[0])))
# 2 SARIMA：公式预测和 statsmodels 一致
from statsmodels.tsa.statespace.sarimax import SARIMAX
rs = SARIMAX(w, order=(1, 0, 0), seasonal_order=(1, 0, 0, 7), trend="c").fit(disp=False); _, so = R._sarima_block((y, i, 730, 7)); ok(abs(so[0] - float(rs.forecast(1)[0])) < 1e-6, "2 SARIMA 公式预测 %.6f 和 statsmodels %.6f 一致" % (so[0], float(rs.forecast(1)[0])))
# 3 GARCH：递推的第一天和 arch 的一步方差预测一致
from arch import arch_model
g = arch_model(y[max(0, i - 999): i + 1], mean="Constant", vol="GARCH", p=1, q=1, dist="normal").fit(disp="off"); v = R.garch_vol(px)
ok(abs(v.iloc[i] - np.sqrt(float(g.forecast(horizon=1).variance.values[-1, 0]) * 365) / 100) < 1e-9, "3 GARCH 递推的年化波动和 arch 的预测一致（%.4f）" % v.iloc[i])
# 4 波动率目标的 10 个百分点区间：用循环另写
raw = (0.5 / v).clip(upper=1.0); cur = None; mine = []
for x in raw.values:
    if np.isnan(x): mine.append(np.nan); continue
    if cur is None or abs(x - cur) > 0.10: cur = x
    mine.append(cur)
p = R.vol_target_pos(v); ok(np.allclose(np.array(mine, float), p.values, equal_nan=True), "4 仓位区间用循环另写一致")
# 5 K 均值：每次拟合三类第二天平均收益都为正，所以一直持有（说明 319 等于一直持有 BTC）
k = R.kmeans_pos(px); z = k[k.index >= R.START].dropna(); ok(z.min() == 1.0, "5 K 均值的仓位在交易区间里一直是 1（%d 天）：三类在训练样本里第二天的平均收益都为正" % len(z))
# 6 截断：ARIMA 预测只用拟合那天以前的数据
f_full, _ = R.arima_forecast(px[px.index <= "2021-12-31"], orders=[(1, 1)]); f2, _ = R.arima_forecast(px, orders=[(1, 1)]); m = f_full.dropna().index
ok(np.allclose(f_full[m].values, f2[m].values), "6 价格截到 2021 年底，之前的 ARIMA 预测不变（%d 天）" % len(m))
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
