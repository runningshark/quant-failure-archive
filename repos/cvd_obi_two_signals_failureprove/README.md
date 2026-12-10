# cvd_obi_two_signals_failureprove

**“指标不用堆，只有 CVD 和订单簿失衡两个信号有用，两个一致才进场”：写成规则回测，2 条都失败。** 属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive)。

| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|
| 257 | O1 | CVD 方向和订单簿失衡一致就顺着做，拿 15 分钟 | 确认失败（不扣成本就比随机进场差） | 每笔净收益 −0.127%（t = −22.06）；不扣成本 −0.017%；和随机时刻进场比 −0.014%（t = −2.70） | [详情](reports/257_O1_cvd_obi_agree_follow.md) |
| 258 | O2 | CVD 背离、订单簿失衡同方向就反着做，拿 15 分钟 | 确认失败（和随机进场没有分别） | 每笔净收益 −0.119%（t = −5.05）；不扣成本 −0.009%；和随机时刻进场比 −0.005%（t = −0.24） | [详情](reports/258_O2_cvd_divergence_obi.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第六十九轮.md](事先登记_第六十九轮.md)，SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 代码：`sig69.py`（信号、交易）、`r69.py`（统计、判定）、`prep68.py`（下载、整理数据，和合集第 256 条用的是同一份）

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/cvd_obi_two_signals_failureprove && cd repos/cvd_obi_two_signals_failureprove
pip install numpy pandas sortedcontainers orjson
py prep68.py        # 下载并整理 24 天的 Bybit 逐笔成交和盘口，约 5 GB
py verify.py
```

## 数据

Bybit 公开的逐笔成交（public.bybit.com/trading）和盘口历史（quote-saver.bycsi.com）。原始数据不转发，`prep68.py` 重新下载。这个仓库和 Bybit 没有关系。

不构成任何投资建议。
