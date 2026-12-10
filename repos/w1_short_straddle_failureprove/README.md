# w1_short_straddle_failureprove

**每周卖出平值跨式（卖波动率）的 4 个候选，全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 31 到 34 条。

这 4 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。

| # | 编号 | 策略 | 结论 | 年化净收益 | 夏普 | t | 样本外 t | 最大回撤 | 最差一周 | 档案 |
|---|---|---|---|---|---|---|---|---|---|---|
| 31 | V1 | BTC 每周卖出平值跨式（不对冲） | 确认失败（权利金刚好抵掉赔付） | +1.9% | 0.04 | 0.12 | 0.21 | −77.3% | −38.8% | [详情](reports/31_V1_btc_short_straddle.md) |
| 32 | V2 | ETH 每周卖出平值跨式（不对冲） | 确认失败（权利金抵不掉赔付） | −3.8% | −0.08 | −0.24 | −0.22 | −86.9% | −30.8% | [详情](reports/32_V2_eth_short_straddle.md) |
| 33 | V3 | BTC 每周卖出平值跨式（每天对冲） | 确认失败（对冲后仍不显著） | +6.8% | 0.33 | 0.98 | 0.97 | −38.5% | −17.8% | [详情](reports/33_V3_btc_short_straddle_hedged.md) |
| 34 | V4 | ETH 每周卖出平值跨式（每天对冲） | 确认失败（对冲后仍为负） | −5.0% | −0.22 | −0.59 | −0.96 | −62.0% | −26.1% | [详情](reports/34_V4_eth_short_straddle_hedged.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第四轮.md](事先登记_第四轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy）；单条用 `py verify.py V1`
- 代码：`specs.py`（选价、收益、对冲、判定）、`selftest.py`（自检）、`download_data.py`（从 Deribit 的公开接口重新下载）、`tools/make_reports.py`
- 数据：`data/selected.csv.gz` 是每周选出的行权价、成交均价、到期交割价和对冲价；逐笔成交不随仓库分发，运行 `download_data.py` 可以重新下载

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/w1_short_straddle_failureprove && cd repos/w1_short_straddle_failureprove
pip install pandas numpy
py verify.py
```

不构成任何投资建议。
