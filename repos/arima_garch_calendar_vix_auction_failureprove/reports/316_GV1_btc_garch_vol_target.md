# 316 · GARCH(1,1) 波动率目标：BTC 仓位 = min(1, 50% ÷ 预测年化波动)（GV1）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。来自第八十八轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

择时超额 +2.2%/年（t = 0.54）；训练段 / 验证段 t 0.20 / 0.86；平移检验 p = 0.263。

## 原始声称

- 出处：GARCH 预测波动率，按波动率目标调仓位。

## 复核方法

- 被检验的规则：GARCH(1,1) 波动率目标：BTC 仓位 = min(1, 50% ÷ 预测年化波动)。
- 数据和做法：Coin Metrics 社区数据的 BTC、ETH 每日价格，2018-01 到 2026-05（仓库里附了一份）。每 7 天只用之前的数据重新拟合，之后 7 天每天收盘预测下一天。每次进出 0.10%。择时超额 = 每天净收益对标的当天涨跌回归的截距（年化 365 天），Newey-West 10 阶；平移检验。训练段到 2021 年底。
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第八十八轮》](../r88/事先登记_第八十八轮.md)，SHA-256 在 [r88/登记哈希.txt](../r88/登记哈希.txt)。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 择时超额 | **+2.2%/年**（t = 0.54） |
| 训练段 / 验证段 | +1.2%（t 0.20）/ +3.0%（t 0.86） |
| 平移检验 p | 0.263 |
| 成本翻倍 | +1.6%（t 0.39） |
| 在场时间 | 77.2% |
| 邻近变体 | 目标 40% +2.6%（t 0.68）；目标 70% +0.8%（t 0.22）；晚一天 +1.7%（t 0.42） |

## 失败原因

1. 最大回撤从 −81% 降到 −64%，夏普 0.66 对 0.64，几乎一样：按波动调仓位主要是少拿仓位，没有额外的收益。
2. 按登记的标准：不满足“择时超额 t ≥ 3.8”；不满足“训练段、验证段 t 都 ≥ 2”；不满足“平移检验 p ≤ 0.001”；不满足“成本翻倍后 t ≥ 2”；满足“邻近变体全部为正”。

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
