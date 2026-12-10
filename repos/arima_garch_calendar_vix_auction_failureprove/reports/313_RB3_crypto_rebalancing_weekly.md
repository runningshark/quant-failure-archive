# 313 · 同 312，但多头每周调一次（少付成本）（RB3）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。来自第八十七轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

择时超额 −1.2%/年（t = −0.89）；训练段 / 验证段 t −1.01 / −0.06。

## 原始声称

- 出处：同上，多头每周调一次。

## 复核方法

- 被检验的规则：同 312，但多头每周调一次（少付成本）。
- 数据和做法：Coin Metrics 社区数据（CC BY-NC 4.0）的每日价格和市值，2018-01 到 2026-05（仓库里附了一份）。每天收盘按目标头寸交易，同一个币的多空合并，换手每边 0.10%。超额 = 每天净收益对币池等权收益回归的截距。训练段 = 论文的样本期（2018–2021），验证段 2022 年起。
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第八十七轮》](../r87/事先登记_第八十七轮.md)，SHA-256 在 [r87/登记哈希.txt](../r87/登记哈希.txt)。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 择时超额 | **−1.2%/年**（t = −0.89） |
| 训练段 / 验证段 | −2.5%（t −1.01）/ −0.1%（t −0.06） |
| 成本翻倍 | −1.8%（t −1.32） |
| 邻近变体 | 前 30 −3.4%（t −1.97）；每季度换币池 +0.3%（t 0.13） |

## 失败原因

1. 每周调一次，成本少了，但不扣成本也是负的（t −0.46）。
2. 按登记的标准：不满足“超额 t ≥ 3.8”；不满足“训练段、验证段 t 都 ≥ 2”；不满足“成本翻倍后 t ≥ 2”；不满足“变体全部为正”。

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

- Coin Metrics 的资产清单有幸存者偏差。
- 做空用永续合约时的资金费没有算。
- 累计登记了 336 个检验（编号到 341），t 的门槛 3.8。

不构成任何投资建议。
