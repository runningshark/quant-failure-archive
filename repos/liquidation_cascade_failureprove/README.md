# liquidation_cascade_failureprove

**真实的爆仓数据：爆仓瀑布之后反着做**。这是 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 137、138 条，来自第三十九轮事先登记的研究。

## 结果：全部失败

| # | 测了什么 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|
| 137 | 1 小时 · 多头爆仓瀑布之后做多（BTC，真实强平记录） | **确认失败**（和随手进场一样） | 74 次，每次净 **−0.01%**（t -0.04），和随手进场差 −0.03%；验证段 −0.51%；只有 16 个月数据 | [137_L1_long_after_long_liquidations.md](reports/137_L1_long_after_long_liquidations.md) |
| 138 | 1 小时 · 空头爆仓瀑布之后做空（BTC，真实强平记录） | **确认失败**（做空是亏的） | 76 次，每次净 **−0.37%**（t -1.40）；空头爆完以后价格平均还在涨；只有 16 个月数据 | [138_L2_short_after_short_liquidations.md](reports/138_L2_short_after_short_liquidations.md) |

## 文件

- 测之前写下的规则和通过标准：[事先登记_第三十九轮.md](事先登记_第三十九轮.md)，哈希在 [登记哈希.txt](登记哈希.txt)。
- 代码：`run39.py`、`events39.py`、`selftest39.py`、`common.py`（统计工具）、`verify.py`（复现）。
- 数据：见 [data/README.md](data/README.md)。
- 结果：`results/expected.json`（归档时的全部数字）、运行记录和自检记录。

## 复现

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/liquidation_cascade_failureprove && cd repos/liquidation_cascade_failureprove
pip install pandas numpy
py verify.py        # 用仓库里的数据重跑一遍，和归档的数字逐个比
py selftest39.py    # 自检
```

这些都是回测统计，不构成任何投资建议。
