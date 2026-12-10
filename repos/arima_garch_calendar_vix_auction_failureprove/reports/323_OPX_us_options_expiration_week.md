# 323 · 期权到期周：只在每月第三个星期五所在的那一周持有（OPX）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。来自第八十九轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

择时超额 −2.4%/年（t = −2.48）；训练段 / 验证段 t −1.34 / −2.05；平移检验 p = 0.503。

## 原始声称

- 出处：期权到期周效应。

## 复核方法

- 被检验的规则：期权到期周：只在每月第三个星期五所在的那一周持有。
- 数据和做法：Ken French 日度市场收益（1926 起）、美联储历年议息日期（`dl89.py` 下载，不随仓库转发）。持有市场或拿国债，换仓每边 0.10%。择时超额 = 每天净超额收益对市场超额收益回归的截距（年化 252 天），Newey-West 10 阶；平移检验。**美股，不是加密货币。**
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第八十九轮》](../r89/事先登记_第八十九轮.md)，SHA-256 在 [r89/登记哈希.txt](../r89/登记哈希.txt)。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 择时超额 | **−2.4%/年**（t = −2.48） |
| 训练段 / 验证段 | −1.5%（t −1.34）/ −3.2%（t −2.05） |
| 平移检验 p | 0.503 |
| 成本翻倍 | −4.8%（t −4.92） |
| 在场时间 | 23.4% |
| 邻近变体 | 到期周的周一到周四 −1.5%（t −1.68）；到期日和之前 4 个交易日 −2.5%（t −2.57）；晚一天 −4.9%（t −4.46） |

## 失败原因

1. 到期周的日子和其余日子差不多（+8% 对 +8%），换仓的成本让它为负。
2. 按登记的标准：不满足“择时超额 t ≥ 3.8”；不满足“训练段、验证段 t 都 ≥ 2”；不满足“平移检验 p ≤ 0.001”；不满足“成本翻倍后 t ≥ 2”；不满足“邻近变体全部为正”。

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
