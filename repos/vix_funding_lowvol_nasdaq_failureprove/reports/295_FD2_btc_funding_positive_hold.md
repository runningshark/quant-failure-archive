# 295 · BTC 资金费 7 天年化为正就持有 BTC（FD2）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。来自第八十一轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

择时超额 −16.9%/年（t = −2.46）；训练段 / 验证段 t −1.74 / −2.21；平移检验 p = 0.987。

## 原始声称

- 出处：资金费为正说明多头占优，持有。

## 复核方法

- 被检验的规则：BTC 资金费 7 天年化为正就持有 BTC。
- 数据和做法：Binance Vision（CC BY-NC-SA 4.0）的 BTCUSDT 永续每次资金费结算和现货日线，2020-03 到 2026-10。资金费取最近 7 天的平均年化，只用前一天及以前的。满仓或空仓，每次进出 0.10%。统计量同上，训练段到 2023 年底。
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第八十一轮》](../r81/事先登记_第八十一轮.md)，SHA-256 在 [r81/登记哈希.txt](../r81/登记哈希.txt)。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 超额 | **−16.9%/年**（t = −2.46） |
| 训练段 / 验证段 | −18.8%（t −1.74）/ −15.9%（t −2.21） |
| 平移检验 p | 0.987 |
| 成本翻倍 | −17.9%（t −2.58） |
| 在场时间 / 换仓 | 90% / 62 次 |
| 1 块钱变成（规则 / 一直持有） | 2.3 / 9.1 |
| 邻近变体 | 晚一天 −12.0%（t −1.96）；年化 > 10% −2.1%（t −0.18）；年化 > 国债的大约水平 5% −16.2%（t −1.64） |

## 失败原因

1. 资金费为负（不持有）的日子 BTC 年化 +224%，为正的日子只有 +33%：资金费为负常常出现在大跌以后的反弹前。
2. 这个反向的结果是看了以后才知道的，第 297、298 条在 ETH 和山寨币上重新检验，失败了。
3. 按登记的标准：不满足“择时超额 t ≥ 3.8”；不满足“训练段、验证段 t 都 ≥ 2”；不满足“平移检验 p ≤ 0.001”；不满足“成本翻倍后 t ≥ 2”；不满足“邻近变体全部为正”。

## 剩下的东西

没有。

## 复现命令

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/vix_funding_lowvol_nasdaq_failureprove && cd repos/vix_funding_lowvol_nasdaq_failureprove
pip install numpy pandas statsmodels scipy
py verify.py
```

## 已知缺陷 / 未验证部分

- 同一轮的第 296 条（ETH/BTC 比价轮动）是“待观察”，不公开。
- 累计登记了 301 个检验（编号到 304），t 的门槛 3.8。

不构成任何投资建议。
