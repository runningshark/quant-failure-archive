# 320 · 十二月效应：只在 12 月持有美国股市，其余时间拿国债（DEC）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。来自第八十九轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

择时超额 +0.6%/年（t = 1.34）；训练段 / 验证段 t 1.20 / 0.65；平移检验 p = 0.078。

## 原始声称

- 出处：十二月效应。

## 复核方法

- 被检验的规则：十二月效应：只在 12 月持有美国股市，其余时间拿国债。
- 数据和做法：Ken French 日度市场收益（1926 起）、美联储历年议息日期（`dl89.py` 下载，不随仓库转发）。持有市场或拿国债，换仓每边 0.10%。择时超额 = 每天净超额收益对市场超额收益回归的截距（年化 252 天），Newey-West 10 阶；平移检验。**美股，不是加密货币。**
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第八十九轮》](../r89/事先登记_第八十九轮.md)，SHA-256 在 [r89/登记哈希.txt](../r89/登记哈希.txt)。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 择时超额 | **+0.6%/年**（t = 1.34） |
| 训练段 / 验证段 | +0.7%（t 1.20）/ +0.4%（t 0.65） |
| 平移检验 p | 0.078 |
| 成本翻倍 | +0.4%（t 0.89） |
| 在场时间 | 8.4% |
| 邻近变体 | 11–12 月 +1.3%（t 1.97）；晚一天 +0.6%（t 1.55） |

## 失败原因

1. 12 月的日子市场年化 +15%，其余月份 +7%，12 月好一点，但不显著，验证段更弱。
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

- 同一轮的第 321、326 条不公开。
- 合成杠杆 ETF 的组合爆仓以后的数字没有意义，代码没有在爆仓时停下来（登记以后发现，判定不受影响）。
- VB1 的变体参数名冲突，第一次运行报错，改名后重跑，规则没有变。
- 累计登记了 336 个检验（编号到 341），t 的门槛 3.8。

不构成任何投资建议。
