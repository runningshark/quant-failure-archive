# onchain_flows_holders_failureprove

**更多链上指标：交易所流入流出激增、持币地址数**。这是 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 139、140、141 条，来自第四十轮事先登记的研究。

## 结果：全部失败

| # | 测了什么 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|
| 139 | 择时 · 交易所流入激增就离场（BTC） | **确认失败**（激增之后反而涨得多） | 择时超额 −3.0%，t -0.30；训练段 t -0.73，验证段 t 0.75；平移检验 p 0.55；流入激增后 7 天 BTC 平均 **+3.0%**，平时 +1.9%；1 块钱变成 451，一直持有 16,253 | [139_N1_exchange_inflow_spike.md](reports/139_N1_exchange_inflow_spike.md) |
| 140 | 择时 · 交易所流出激增就进场（BTC） | **确认失败**（不显著） | 择时超额 +3.7%，t 0.37；训练段 t 0.30，验证段 t 0.20；平移检验 p 0.26；流出激增后 7 天平均 +4.6%（平时 +1.9%），但只有 16% 的时间在场 | [140_N2_exchange_outflow_spike.md](reports/140_N2_exchange_outflow_spike.md) |
| 141 | 择时 · 持币地址数增长就持有（BTC） | **确认失败**（没有择时能力） | 择时超额 −4.5%，t -0.72；训练段 t -0.12，验证段 t -0.98；平移检验 p 0.67；89% 的时间地址数都在增长，离场的那些时候反而错过上涨 | [141_N3_holder_address_growth.md](reports/141_N3_holder_address_growth.md) |

## 文件

- 测之前写下的规则和通过标准：[事先登记_第四十轮.md](事先登记_第四十轮.md)，哈希在 [登记哈希.txt](登记哈希.txt)。
- 代码：`run40.py`、`selftest40.py`、`common.py`（统计工具）、`verify.py`（复现）。
- 数据：见 [data/README.md](data/README.md)。
- 结果：`results/expected.json`（归档时的全部数字）、运行记录和自检记录。

## 复现

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/onchain_flows_holders_failureprove && cd repos/onchain_flows_holders_failureprove
pip install pandas numpy
py verify.py        # 用仓库里的数据重跑一遍，和归档的数字逐个比
py selftest40.py    # 自检
```

这些都是回测统计，不构成任何投资建议。
