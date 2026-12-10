# 312 · 市值前 50 的币等权每天调仓做多，同一批币月初等权买入、当月不调仓做空 100%，每月换一次币池（RB2）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。来自第八十七轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

择时超额 −0.8%/年（t = −0.49）；训练段 / 验证段 t −0.90 / 0.51。

## 原始声称

- 出处：同上，市值前 50、多空各 100%。

## 复核方法

- 被检验的规则：市值前 50 的币等权每天调仓做多，同一批币月初等权买入、当月不调仓做空 100%，每月换一次币池。
- 数据和做法：Coin Metrics 社区数据（CC BY-NC 4.0）的每日价格和市值，2018-01 到 2026-05（仓库里附了一份）。每天收盘按目标头寸交易，同一个币的多空合并，换手每边 0.10%。超额 = 每天净收益对币池等权收益回归的截距。训练段 = 论文的样本期（2018–2021），验证段 2022 年起。
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第八十七轮》](../r87/事先登记_第八十七轮.md)，SHA-256 在 [r87/登记哈希.txt](../r87/登记哈希.txt)。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 择时超额 | **−0.8%/年**（t = −0.49） |
| 训练段 / 验证段 | −2.6%（t −0.90）/ +0.8%（t 0.51） |
| 成本翻倍 | −1.8%（t −1.15） |
| 邻近变体 | 前 30 −4.9%（t −2.47）；每季度换币池 +0.2%（t 0.08） |

## 失败原因

1. 多空各 100% 以后，不扣成本也只有 t 0.17：再平衡的收益被币的动量抵消了。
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
