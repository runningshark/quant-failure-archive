"""第三十九轮 · 从币本位永续的强平快照里找“爆仓瀑布”。只用到当时为止的数据。"""
import os, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
SIZE = {"BTCUSD_PERP": 100.0, "ETHUSD_PERP": 10.0}      # 每张合约的美元面值
LOOK, PCT, GAP = 720, 0.99, 24                           # 过去 720 小时的 99% 分位；24 小时内只算第一次
def hourly(sym):
    d = pd.read_csv(os.path.join(HERE, "data", f"liq_{sym}.csv.gz")); t = pd.to_datetime(d.time.astype("int64"), unit="ms")
    usd = d.accumulated_fill_quantity.astype(float) * SIZE[sym]; hr = t.dt.floor("h")
    idx = pd.date_range(hr.min(), hr.max(), freq="h")
    lng = usd[d.side == "SELL"].groupby(hr[d.side == "SELL"]).sum().reindex(idx, fill_value=0.0)      # 卖单 = 多头被强平
    sht = usd[d.side == "BUY"].groupby(hr[d.side == "BUY"]).sum().reindex(idx, fill_value=0.0)        # 买单 = 空头被强平
    return pd.DataFrame({"long_liq": lng, "short_liq": sht})
def cascades(x):
    """x：每小时的强平金额。某小时金额 > 0 且 ≥ 之前 720 小时（不含这一小时）的 99% 分位，且前 24 小时没有别的事件，算一次。返回事件所在的小时（开盘时间）。"""
    thr = x.shift(1).rolling(LOOK, min_periods=LOOK).quantile(PCT); hit = (x > 0) & (x >= thr) & thr.notna()
    out, last = [], None
    for t in x.index[hit.to_numpy()]:
        if last is None or (t - last) > pd.Timedelta(hours=GAP): out.append(t)
        last = t
    return pd.DatetimeIndex(out)
if __name__ == "__main__":
    for s in SIZE:
        h = hourly(s); print(s, h.index[0], h.index[-1], "小时数", len(h), "有强平的小时占", round(float(((h.long_liq + h.short_liq) > 0).mean()), 3), "多头强平合计（亿美元）", round(h.long_liq.sum() / 1e8, 2), "空头", round(h.short_liq.sum() / 1e8, 2))
        for col in ("long_liq", "short_liq"):
            ev = cascades(h[col]); print("  ", col, "事件", len(ev), "| 2024-03-01 以前", int((ev < "2024-03-01").sum()), "以后", int((ev >= "2024-03-01").sum()), "| 事件那一小时金额中位数（万美元）", round(float(h[col][ev].median() / 1e4), 1))
