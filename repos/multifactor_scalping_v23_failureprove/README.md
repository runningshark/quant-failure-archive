# multifactor_scalping_v23_failureprove

**网上流传的 “Multi-Factor Scalping System v2.3”（VPIN + OFI + CVD + RSI + 盘口失衡的剥头皮信号程序），照原样回测：失败。** 属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive)。

| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|
| 256 | S1 | Multi-Factor Scalping System v2.3：每个信号都照做（Bybit BTC、ETH 永续，24 天） | 确认失败（扣成本后亏，和随机进场没有分别） | 每笔净收益 −0.183%（t = −4.01），和同一天随机时刻进场比 +0.023%（t = 1.04） | [详情](reports/256_S1_multifactor_scalping_v23.md) |

- 档案：[reports/256_S1_multifactor_scalping_v23.md](reports/256_S1_multifactor_scalping_v23.md)
- 测之前写下的规则和通过标准：[事先登记_第六十八轮.md](事先登记_第六十八轮.md)，SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 代码：`engine68.py`（信号逻辑逐行搬过来 + 出场）、`day68.py`、`r68.py`（统计、判定）、`prep68.py`（下载、整理）
- 原程序本身不在这个仓库里。

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/multifactor_scalping_v23_failureprove && cd repos/multifactor_scalping_v23_failureprove
pip install numpy pandas numba sortedcontainers orjson
py prep68.py        # 下载 24 天的逐笔成交和盘口，约 5 GB，整理要一个小时左右
py verify.py
```

## 数据

Bybit 公开的逐笔成交（public.bybit.com/trading）和盘口历史（quote-saver.bycsi.com）。原始数据不转发，`prep68.py` 重新下载。这个仓库和 Bybit 没有关系。

不构成任何投资建议。
