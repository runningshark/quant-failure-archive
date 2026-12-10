# 297 · ETH 资金费 7 天年化 ≤ 0（空头拥挤）就持有 ETH，否则空仓（NF1）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。来自第八十二轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

择时超额 +11.9%/年（t = 1.32）；训练段 / 验证段 t 1.45 / −0.12；平移检验 p = 0.114。

## 原始声称

- 出处：第八十一轮看到 BTC 资金费为负的日子年化很高（看了结果才看到的），换到 ETH 上重新检验。

## 复核方法

- 被检验的规则：ETH 资金费 7 天年化 ≤ 0（空头拥挤）就持有 ETH，否则空仓。
- 数据和做法：Binance Vision 的 ETHUSDT 和 41 个山寨币永续的资金费结算、现货日线，2020-03 到 2026-10。规则和统计量同第八十一轮；山寨币是每个币各自判断、在持有的币之间等权，对等权持有全部币回归。
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第八十二轮》](../r82/事先登记_第八十二轮.md)，SHA-256 在 [r82/登记哈希.txt](../r82/登记哈希.txt)。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 超额 | **+11.9%/年**（t = 1.32） |
| 训练段 / 验证段 | +21.0%（t 1.45）/ −1.0%（t −0.12） |
| 平移检验 p | 0.114 |
| 成本翻倍 | +11.1%（t 1.24） |
| 在场时间 / 换仓 | 10% / 52 次 |
| 1 块钱变成（规则 / 一直持有） | 2.86 / 10.38 |
| 邻近变体 | 年化 ≤ −10% −5.6%（t −1.33）；年化 ≤ +5% +16.3%（t 1.08）；晚一天 +3.5%（t 0.47） |

## 失败原因

1. ETH 资金费为负的日子只占 10%，年化 +200%，训练段好看，验证段（2024 年起）−1.0%。
2. 门槛换成 −10%、晚一天，都弱很多或为负。所以 BTC 上看到的现象没有推广到 ETH。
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

- 这一轮的想法来自第 295 条看过的结果，正是为了在没看过的数据上重新检验。
- 累计登记了 301 个检验（编号到 304），t 的门槛 3.8。

不构成任何投资建议。
