# 279 · 泡菜溢价（7 天平均）低于之前一年的中位数就持有 ETH（KP1_ETH）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。来自第七十三轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

择时超额 −7.7%/年（t = −0.51）；训练段 / 验证段 t 0.19 / −0.65；平移检验 p = 0.71。

## 原始声称

- 出处：同 KP1，ETH。

## 复核方法

- 被检验的规则：泡菜溢价（7 天平均）低于之前一年的中位数就持有 ETH。
- 数据和做法：Upbit 的 KRW 日线（00:00 UTC 收盘）、币安 USDT 现货日线、FRED 的韩元汇率（用前一天以前最近的一个）。溢价 = Upbit 价 ÷（币安价 × 汇率）− 1。满仓或空仓，每次进出 0.10%。2018-10 到 2026-10。
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第七十三轮》](../r73/事先登记_第七十三轮.md)，SHA-256 在 [r73/登记哈希.txt](../r73/登记哈希.txt)。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 择时超额 | **−7.7%/年**（t = −0.51） |
| 训练段 / 验证段 | +5.6%（t 0.19）/ −10.1%（t −0.65） |
| 平移检验 p | 0.706（2591 种平移） |
| 成本翻倍 | −9.4%（t −0.61） |
| 在场时间 / 换仓 | 58% / 131 次 |
| 1 块钱变成（规则 / 持有） | 1.70 / 10.22 |
| 最大回撤（规则 / 持有） | −78% / −79% |
| 邻近变体 | 不平均（当天的溢价） −8.7%（t −0.61）；30 天平均 −15.9%（t −1.07）；和之前 180 天比 +5.9%（t 0.41） |

## 失败原因

1. 溢价低的日子 ETH 年化 +42%，溢价高的日子 +90%：“溢价高 = 过热”的方向是反的，溢价高的时候多半还在涨。
2. 1 块钱变成 1.70，一直持有是 10.2。
3. 按登记的标准：不满足“择时超额 t ≥ 3.75”；不满足“训练段、验证段 t 都 ≥ 2”；不满足“平移检验 p ≤ 0.001”；不满足“成本翻倍后 t ≥ 2”；不满足“邻近变体全部为正”。

## 剩下的东西

没有。

## 复现命令

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/nasdaq_cot_kimchi_maker_failureprove && cd repos/nasdaq_cot_kimchi_maker_failureprove
pip install numpy pandas statsmodels
py r71/dl71.py && py r73/dl73.py   # 重新下载不能转发的数据
py verify.py
```

## 已知缺陷 / 未验证部分

- 汇率是纽约中午的定价，和 00:00 UTC 差十来个小时。
- Upbit 和 FRED 的原始数据不随仓库转发，`r73/dl73.py` 重新下载。
- 累计登记了 279 个检验，t 的门槛 3.75。

不构成任何投资建议。
