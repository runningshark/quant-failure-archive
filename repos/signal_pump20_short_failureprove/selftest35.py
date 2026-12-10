import numpy as np, pandas as pd
from core35 import trade
def bars(rows, start="2026-01-01 00:00"):
    idx = pd.date_range(start, periods=len(rows), freq="15min")
    return pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx)
t0 = pd.Timestamp("2026-01-01 00:00")
# 1) 没拉到 1.2P → 不开单
m = bars([[100, 110, 95, 105]] * 120); assert trade(m, t0, 100) is None
# 2) 第 3 根碰到 120 开空；下一根收 114 → X1 = (120-114)/120 - 0.002 = 0.048；X2：下一根最低 113 ≤ 114 → 止盈 5% = 0.048
rows = [[100, 105, 99, 104]] * 3 + [[104, 125, 103, 121], [121, 122, 113, 114]] + [[114, 115, 100, 102]] * 100
r = trade(bars(rows), t0, 100)
assert r["entry_time"] == t0 + pd.Timedelta(minutes=45) and abs(r["E"] - 120) < 1e-9
assert r["X1_kind"] == "到点" and abs(r["X1"] - (6 / 120 - 0.002)) < 1e-12, r["X1"]
assert r["X2_kind"] == "止盈" and abs(r["X2"] - 0.048) < 1e-12
# X3：第 k+96 根收盘 102 → (120-102)/120 - 0.002；X4：第 k+2 根最低 100 ≤ 108 → 止盈 10%
assert r["X3_kind"] == "到点" and abs(r["X3"] - (18 / 120 - 0.002)) < 1e-12
assert r["X4_kind"] == "止盈" and abs(r["X4"] - 0.098) < 1e-12
# 3) 第 k 根最低价很低但发生在开空前：不能算止盈（收盘 121 > 114）
rows = [[100, 105, 99, 104]] * 3 + [[104, 125, 80, 121], [121, 130, 118, 129]] + [[129, 130, 125, 128]] * 100
r = trade(bars(rows), t0, 100); assert r["X2_kind"] == "到点" and r["X4_kind"] == "到点", r
# 4) 第 k 根收盘已 ≤ 0.95E → X2 在第 k 根止盈
rows = [[100, 105, 99, 104]] * 3 + [[104, 126, 103, 112], [112, 200, 111, 199]] + [[199, 200, 190, 195]] * 100
r = trade(bars(rows), t0, 100); assert r["X2_kind"] == "止盈" and r["X1_kind"] == "到点"
# 5) 开空后最高 ≥ 240 → 爆仓（第 k+1 根同时碰到止盈也算爆仓）
rows = [[100, 105, 99, 104]] * 3 + [[104, 125, 103, 121], [121, 245, 100, 200]] + [[200, 210, 190, 200]] * 100
r = trade(bars(rows), t0, 100); assert r["X1_kind"] == r["X2_kind"] == r["X3_kind"] == r["X4_kind"] == "爆仓"
# 6) 第 k 根本身最高就 ≥ 2E → 爆仓
rows = [[100, 105, 99, 104]] * 3 + [[104, 250, 103, 200]] + [[200, 210, 190, 200]] * 100
r = trade(bars(rows), t0, 100); assert r["X1_kind"] == "爆仓"
# 7) 第 96 根之后才拉到 → 窗口外不开单
rows = [[100, 105, 99, 104]] * 96 + [[104, 125, 103, 121]] + [[121, 122, 113, 114]] * 100
assert trade(bars(rows), t0, 100) is None
print("自检 7 项全部通过")
