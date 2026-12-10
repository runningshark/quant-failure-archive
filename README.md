# MQL5 代码库全量翻查 · 第二阶段第 1 批：49 条失败的检验

编号 798–846（第一百二十七轮）。来源：MQL5 中文站代码库 MT4/MT5 的 EA 分类里「要自定义指标」的 EA，按下载量排的前 100 个。算收益之前写好事先登记（`r127/登记.md`，SHA-256 在 `登记哈希.txt`），登记后的改动记在 `登记后改动.md`。

## 怎么做的

第一阶段（规则型 EA，编号 410–797，仓库 mql5_codebase_*_failureprove）做完后，第二阶段测要自定义指标的 EA。4 个子助手各 25 个，按同一份说明（`r127/GUIDE.md`，末尾「第二阶段补充」）把 EA 和它用到的指标一起从源码翻成 Python（`r127/out_*/funcs_*.py`，规则 `rules_*.md`，每个 EA 测或不测的原因 `triage_*.json`）。Kositsin 的 SmoothAlgorithms.mqh 逐行移植成 `r127/smooth.py`（自检 `test_smooth.py`），Exp_ 系列的下单约定见 `TRADEALGO.md`。子助手只读源码文本，不读行情数据、不看结果，只在合成随机数据上自检。指标源码不在下载文件里的、要成交量的不测。

统一做法（`r127/eng.py`）：币安 U 本位永续 BTC、ETH、SOL、BNB、XRP、DOGE 1 分钟线 2020-01 到 2026-11；已收盘 K 线信号下一根开盘进；外汇点数换成 ATR 倍数；服务器时间 GMT+2；1 分钟判止损止盈；市价每边 0.07%，挂单 0.02%；周聚类 t，门槛 3.89；同币同方向同持有时长的随机进场做对照。

## 结果

见 `r127/结果.md`。登记 50 个：49 个有交易，扣费后都不显著为正；1 个（MT5 318）没有交易。

## 自己核对

```
pip install numpy pandas numba requests
python verify.py
```
