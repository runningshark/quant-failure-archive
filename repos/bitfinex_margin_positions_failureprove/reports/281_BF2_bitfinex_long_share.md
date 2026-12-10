# 281 · Bitfinex 多头占多空合计的比例高于之前一年的中位数，就持有 BTC（BF2）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。来自第七十四轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

择时超额 −1.9%/年（t = −0.18）；训练段 / 验证段 t 0.03 / −0.41；平移检验 p = 0.47。

## 原始声称

- 出处：同上，看多头占多空合计的比例。

## 复核方法

- 被检验的规则：Bitfinex 多头占多空合计的比例高于之前一年的中位数，就持有 BTC。
- 数据：Bitfinex 公开接口 stats1 `pos.size`（tBTCUSD 保证金多头、空头总仓位，每天 00:00 UTC），2016-11 到 2026-10；币安 BTCUSDT 现货日线。只做 BTC 现货，每次进出 0.10%，2018-01 到 2026-10。
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第七十四轮》](../事先登记_第七十四轮.md)，SHA-256 在 [登记哈希.txt](../登记哈希.txt)。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 择时超额 | **−1.9%/年**（t = −0.18） |
| 训练段 / 验证段 | +0.5%（t 0.03）/ −4.6%（t −0.41） |
| 平移检验 p | 0.472（2866 种平移） |
| 成本翻倍 | −4.4%（t −0.41） |
| 在场时间 / 换仓 | 70% / 218 次 |
| 1 块钱变成（规则 / 持有） | 2.70 / 5.64 |
| 邻近变体 | 和之前 180 天比 +5.9%（t 0.57）；和之前 730 天比 −9.6%（t −1.03）；晚一天 −0.2%（t −0.02） |

## 失败原因

1. 多头比例高的日子和低的日子 BTC 年化几乎一样（+40% 对 +41%）。
2. 变体有正有负。
3. 按登记的标准：不满足“择时超额 t ≥ 3.80”；不满足“训练段、验证段 t 都 ≥ 2”；不满足“平移检验 p ≤ 0.001”；不满足“成本翻倍后 t ≥ 2”；不满足“邻近变体全部为正”。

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
