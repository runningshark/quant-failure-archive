# 337 · OPX 加趋势过滤：市场收盘在 200 日均线上方时才按规则持有（OPX_F）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。来自第九十一轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

择时超额 −0.5%/年（t = −0.82）；训练段 / 验证段 t −0.76 / −0.56；平移检验 p = 0.068。

## 原始声称

- 出处：同上，原规则第 323 条。

## 复核方法

- 被检验的规则：OPX 加趋势过滤：市场收盘在 200 日均线上方时才按规则持有。
- 数据和做法：同第八十九轮的数据和统计量。原规则要持有的日子，只有在前一天收盘美国股市高于 200 日均线时才持有。**美股。**
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第九十一轮》](../r91/事先登记_第九十一轮.md)，SHA-256 在 [r91/登记哈希.txt](../r91/登记哈希.txt)。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 择时超额 | **−0.5%/年**（t = −0.82） |
| 训练段 / 验证段 | −0.7%（t −0.76）/ −0.5%（t −0.56） |
| 平移检验 p | 0.068 |
| 成本翻倍 | −2.4%（t −3.61） |
| 在场时间 | 17.5% |
| 邻近变体 | 150 日均线 −0.8%（t −1.17）；250 日均线 −0.6%（t −0.89）；晚一天 −2.8%（t −3.06） |

## 失败原因

1. 不加过滤 t −2.48，加了过滤 −0.82：少亏一点，仍为负。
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

- 加过滤以后的规则和第 320–325 条高度相关，不是独立的证据。
- 同一轮的第 334、335、339–341 条是“待观察”，不公开。
- 累计登记了 336 个检验（编号到 341），t 的门槛 3.8。

不构成任何投资建议。
