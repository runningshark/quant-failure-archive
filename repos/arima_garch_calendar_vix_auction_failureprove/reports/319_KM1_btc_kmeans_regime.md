# 319 · K 均值（20 天收益和波动，3 类）：BTC 所在的那一类历史上第二天平均为正就持有（KM1）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。来自第八十八轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

择时超额 +0.4%/年（t = 1.00）；训练段 / 验证段 t 1.00 / −1.00；平移检验 p = 1.000。

## 原始声称

- 出处：K 均值聚类划分市场状态。

## 复核方法

- 被检验的规则：K 均值（20 天收益和波动，3 类）：BTC 所在的那一类历史上第二天平均为正就持有。
- 数据和做法：Coin Metrics 社区数据的 BTC、ETH 每日价格，2018-01 到 2026-05（仓库里附了一份）。每 7 天只用之前的数据重新拟合，之后 7 天每天收盘预测下一天。每次进出 0.10%。择时超额 = 每天净收益对标的当天涨跌回归的截距（年化 365 天），Newey-West 10 阶；平移检验。训练段到 2021 年底。
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第八十八轮》](../r88/事先登记_第八十八轮.md)，SHA-256 在 [r88/登记哈希.txt](../r88/登记哈希.txt)。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 择时超额 | **+0.4%/年**（t = 1.00） |
| 训练段 / 验证段 | +0.8%（t 1.00）/ −0.6%（t −1.00） |
| 平移检验 p | 1.000 |
| 成本翻倍 | +0.4%（t 1.00） |
| 在场时间 | 100.0% |
| 邻近变体 | 2 类 +0.4%（t 1.00）；4 类 −12.9%（t −1.19）；晚一天 +0.4%（t 1.00） |

## 失败原因

1. 3 类在训练样本里第二天的平均收益都为正（BTC 一直在涨），所以规则从头到尾都持有，等于一直持有 BTC。
2. 4 类的变体出现了一个负的类，择时超额 −12.9%（t −1.19）。
3. 按登记的标准：不满足“择时超额 t ≥ 3.8”；不满足“训练段、验证段 t 都 ≥ 2”；不满足“平移检验 p ≤ 0.001”；不满足“成本翻倍后 t ≥ 2”；不满足“邻近变体全部为正”。

## 剩下的东西

没有。

## 复现命令

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/arima_garch_calendar_vix_auction_failureprove && cd repos/arima_garch_calendar_vix_auction_failureprove
pip install numpy pandas statsmodels scipy scikit-learn arch openpyxl
py verify.py
```

## 已知缺陷 / 未验证部分

- ARIMA 的拟合有时不收敛，照样用给出的参数。
- K 均值的参数名和函数参数冲突，第一次运行报错，改名后重跑，规则没有变。
- 跑完全部要半小时左右（ARIMA 要拟合几千次）。
- 累计登记了 336 个检验（编号到 341），t 的门槛 3.8。

不构成任何投资建议。
