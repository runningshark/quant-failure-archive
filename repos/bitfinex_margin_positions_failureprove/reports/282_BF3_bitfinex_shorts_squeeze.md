# 282 · Bitfinex 的 BTC 保证金空头仓位创一年新高，之后做多 BTC 30 天（等轧空）（BF3）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。来自第七十四轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

6 个事件，每笔净收益 +2.3%（t = 0.54）；随手挑日子 +6.7%，差 −4.2%。

## 原始声称

- 出处：流传的说法：Bitfinex 的 BTC 空头堆到新高，之后容易被轧空。

## 复核方法

- 被检验的规则：Bitfinex 的 BTC 保证金空头仓位创一年新高，之后做多 BTC 30 天（等轧空）。
- 数据：Bitfinex 公开接口 stats1 `pos.size`（tBTCUSD 保证金多头、空头总仓位，每天 00:00 UTC），2016-11 到 2026-10；币安 BTCUSDT 现货日线。只做 BTC 现货，每次进出 0.10%，2018-01 到 2026-10。
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第七十四轮》](../事先登记_第七十四轮.md)，SHA-256 在 [登记哈希.txt](../登记哈希.txt)。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 每笔净收益 | **+2.3%**（t = 0.54），6 笔，胜率 50% |
| 训练段 / 验证段 | +4.2%（4 笔）/ −1.4%（2 笔） |
| 随手挑日子（不扣成本） | +6.7%；差 −4.2%（t −0.66） |
| 邻近变体 | 拿 14 天 +0.6%（8 笔）；拿 60 天 −3.3%（5 笔）；和之前 180 天比 +9.8%（13 笔） |

## 失败原因

1. 6 个事件里 3 个赚、3 个亏；同一时期随手挑日子拿 30 天平均 +6.7%，比事件还高。
2. 事件：2018-08-21 +0.2%，2018-12-07 +17.2%，2021-05-17 −11.9%，2021-06-25 +12.0%，2022-11-10 −2.7%，2025-02-26 +0.2%。
3. 样本太少，只能说没看到效果。
4. 按登记的标准：不满足“净收益 t ≥ 3.80”；不满足“训练段、验证段都为正且 t ≥ 2”；不满足“比对照多的部分为正且 t ≥ 2”；不满足“成本翻倍后 t ≥ 2”。

## 剩下的东西

没有。

## 复现命令

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/bitfinex_margin_positions_failureprove && cd repos/bitfinex_margin_positions_failureprove
pip install numpy pandas
py dl74.py   # 重新下载 Bitfinex 的仓位（约 1 小时，原始数据不随仓库转发）
py verify.py
```

## 已知缺陷 / 未验证部分

- Bitfinex 的仓位一天只取 00:00 一个点；原始数据不转发，`dl74.py` 重新下载。
- Bitfinex 在 BTC 交易里的份额 2018 年以后下降了很多。
- 这一轮的数据下载了一个多小时，期间第七十五、七十六轮先登记、先跑了，编号 280–282 当时就留给了这一轮。
- 累计登记了 285 个检验，t 的门槛 3.8。

不构成任何投资建议。
