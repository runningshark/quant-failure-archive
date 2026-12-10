# h1_position_mgmt_failureprove

**仓位和执行：登记的 6 个候选全部失败**。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 72 到 77 条。

这 6 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。前几轮测的是“在哪里开单”，这一轮测“开了单以后怎么管”：网格、马丁格尔、随机进场加移动止损（Van Tharp），以及保本止损、分批止盈、浮盈加仓。数据和第十轮到第十二轮相同。

| # | 编号 | 做法 | 组 | 结论 | 主要数字 | t | 和对照比 | t | 档案 |
|---|---|---|---|---|---|---|---|---|---|
| 72 | E1 | 网格（合约中性网格） | A | 确认失败（单边行情里大亏） | 年化 −74.7% | −2.60 | 超出打乱 −16.6% | −0.59 | [详情](reports/72_E1_grid_neutral.md) |
| 73 | E2 | 马丁格尔（摊平加仓） | A | 确认失败（赚的是上涨，不是摊平） | 年化 +15.0% | 1.09 | 超出打乱 −3.8% | −0.29 | [详情](reports/73_E2_martingale_dca.md) |
| 74 | E3 | 随机进场加移动止损（Van Tharp） | A | 确认失败（有一点趋势，付不起成本） | 每笔 −0.042R | −2.93 | 超出打乱 +0.048R | 3.42 | [详情](reports/74_E3_random_entry_trailing_stop.md) |
| 75 | E4 | 保本止损 | B | 确认失败（没有改进） | 改进 −0.004R | −1.20 | 不扣成本 −0.001R | −0.32 | [详情](reports/75_E4_breakeven_stop.md) |
| 76 | E5 | 分批止盈 | B | 确认失败（胜率变高，赚的一样） | 改进 −0.001R | −0.13 | 不扣成本 −0.004R | −0.80 | [详情](reports/76_E5_partial_take_profit.md) |
| 77 | E6 | 浮盈加仓 | B | 确认失败（多赚的被成本吃光） | 改进 −0.001R | −0.02 | 不扣成本 +0.147R | 3.18 | [详情](reports/77_E6_pyramiding.md) |

A 组和“同一批 K 线打乱顺序”的结果比；B 组用同一批随机进场，比“加上这个做法”和“不加”的差别。R：初始止损的距离。

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第十三轮.md](事先登记_第十三轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 复现：`py verify.py`（需要 pandas、numpy，约 1 分钟）；单条用 `py verify.py E1`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`
- 代码：`sim.py`（打乱 K 线顺序、网格、马丁格尔、随机进场和各种出场）、`specs.py`（变体、压力测试、判定）、`pa_engine.py`（读数据、ATR、统计）、`tools/make_reports.py`
- 数据：`data/h1/`，48 个合约的 1 小时 K 线；`download_data.py` 可以从 Binance Vision 重新下载

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/h1_position_mgmt_failureprove && cd repos/h1_position_mgmt_failureprove
pip install pandas numpy
py verify.py
```

## 数据的来源和许可

K 线来自币安官方数据站 [Binance Vision](https://data.binance.vision)。按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供：署名、非商业、相同方式共享。所以 `data/` 里的数据，以及这个仓库里由它算出来的结果和报告，同样按 CC BY-NC-SA 4.0 提供，署名 Binance Vision；细节见 [data/README.md](data/README.md)。这个仓库和币安没有关系，也没有得到币安的赞助或认可。

不构成任何投资建议。
