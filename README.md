# MQL5 代码库全量翻查 · 第 1 批：13 条失败的检验

编号 417–429（第一百一十九轮）。来源：MQL5 中文站代码库（MT4 https://www.mql5.com/zh/code/mt4/experts ，MT5 https://www.mql5.com/zh/code/mt5/experts ）。算收益之前写好事先登记（`r119/登记.md`，SHA-256 在 `登记哈希.txt`）。

## 在做什么

把 MT4、MT5 两边的 EA 全部 1,858 个抓下来（`r119/catalog_all.json`，脚本 `r119/tools/scrape_all.py`），按代码特征自动分类（`r119/screen.json`，脚本 `r119/tools/screen.py`），规则型的按下载次数排队，一批批读源码、翻成规则、回测。第 410–416 号是之前测的下载量前 8 名里的 7 个；这是第 1 批。

本批 13 个：RobotPowerM5、OpenTiks、CrossMA、Stoch（日线挂单）、MA Cross、布林带 EA（MT5）、10 pips、EMA、Universum 3.0、SHE kanskigor、MACD signal、TrendCapture、JK BullP。每个的规则见登记。

## 共用设置

币安 U 本位永续 BTC、ETH、SOL、BNB、XRP、DOGE，2020-01 到 2026-11。信号用已收盘 K 线，下一根开盘进场；止损止盈用 1 分钟线判断，同一分钟都碰到算止损。这些 EA 是给外汇写的，点数换成波动倍数：1 点 = ATR14 ÷ 12（1 小时）、÷ 6（30 分钟）、÷ 3.5（5 分钟）。服务器时间按 GMT+2。市价每边 0.07%，挂单 0.02%。t 按周聚类，门槛 3.89；另配同币、同方向、同持有时长的随机进场做对照。公共代码在 `r119/eng.py`。

## 结果

见 `r119/结果.md`。13 个扣费后都不显著为正；费前大多在 0 附近，扣掉手续费就是负的。

## 自己核对

```
pip install numpy pandas numba requests
python verify.py
```
