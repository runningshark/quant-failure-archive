# MQL5 代码库全量翻查 · 第 6 批：53 条失败的检验

编号 672–724（第一百二十四轮）。来源：MQL5 中文站代码库 MT4/MT5 的 EA 分类。算收益之前写好事先登记（`r124/登记.md`，SHA-256 在 `登记哈希.txt`），登记后的改动记在 `登记后改动.md`。

## 怎么做的

排队清单里接着第 5 批（611–671，仓库 mql5_codebase_batch5_failureprove）往下数 100 个 EA，分给 4 个子助手各 25 个，按同一份说明（`r124/GUIDE.md`）读源码翻成 Python 函数（`r124/out_*/funcs_*.py`，规则 `rules_*.md`，每个 EA 测或不测的原因 `triage_*.json`）。子助手只读源码文本，不读行情数据、不看结果，只在合成随机数据上自检。我核对后登记，再在真实数据上跑。

统一做法（`r124/eng.py`）：币安 U 本位永续 BTC、ETH、SOL、BNB、XRP、DOGE 1 分钟线 2020-01 到 2026-11；已收盘 K 线信号下一根开盘进；外汇点数换成 ATR 倍数；服务器时间 GMT+2；1 分钟判止损止盈；市价每边 0.07%，挂单 0.02%；周聚类 t，门槛 3.89；同币同方向同持有时长的随机进场做对照。

## 结果

见 `r124/结果.md`。53 个扣费后都不显著为正。

## 自己核对

```
pip install numpy pandas numba requests
python verify.py
```

逐笔交易文件太大，分成了几片：`cat r124/trades124.csv.gz.part* > r124/trades124.csv.gz` 合回去。

16741（RobotPowerM5 MT5 版）逐笔有 688 万笔，没放进逐笔文件；结果表里有它的汇总，用 verify.py 可以重跑出来。
