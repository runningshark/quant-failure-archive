# 331 · VIX 期货贴水（滚动收益 < −0.10 点）就做多前月 VIX 期货（VF2）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。来自第九十轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

择时超额 +13.4%/年（t = 1.03）；训练段 / 验证段 t 1.05 / 0.40；平移检验 p = 0.030。

## 原始声称

- 出处：贴水时做多 VIX 期货（选择性多头 VIX）。

## 复核方法

- 被检验的规则：VIX 期货贴水（滚动收益 < −0.10 点）就做多前月 VIX 期货。
- 数据和做法：CBOE 每个 VIX 期货合约的日线（2013 起）、FRED 的 VIX 和 10 年期国债收益率、美国财政部 Fiscal Data 的国债拍卖记录（`dl90.py` 下载，不随仓库转发）。**美国期货和国债，不是加密货币。**
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第九十轮》](../r90/事先登记_第九十轮.md)，SHA-256 在 [r90/登记哈希.txt](../r90/登记哈希.txt)。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 择时超额 | **+13.4%/年**（t = 1.03） |
| 训练段 / 验证段 | +19.3%（t 1.05）/ +7.4%（t 0.40） |
| 平移检验 p | 0.030 |
| 成本翻倍 | +11.5%（t 0.88） |
| 在场时间 | 7.1% |
| 邻近变体 | 门槛 0.05 +10.4%（t 0.82）；门槛 0.20 +16.6%（t 1.31）；至少 10 个交易日 +4.7%（t 0.44）；晚一天 −9.7%（t −0.82） |

## 失败原因

1. 贴水只占 7% 的日子；1 块钱变成 0.22，最大回撤 −93%。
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

- 编号 328、329 没有用。
- 10 年期国债的收益是由收益率换算的近似值。
- count 时修过一处边界错误（区间以前的拍卖被算进来），没有看过收益。
- 累计登记了 336 个检验（编号到 341），t 的门槛 3.8。

不构成任何投资建议。
