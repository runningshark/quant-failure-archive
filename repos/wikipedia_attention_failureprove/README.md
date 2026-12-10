# wikipedia_attention_failureprove

**注意力：维基百科“Bitcoin”词条的浏览量**。这是 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 142、143 条，来自第四十一轮事先登记的研究。

## 结果：全部失败

| # | 测了什么 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|
| 142 | 择时 · 维基百科“Bitcoin”浏览量回升就持有 | **确认失败**（没有信号） | 择时超额 −1.5%，t -0.14；训练段 t -0.28，验证段 t 0.08；平移检验 p 0.47；1 块钱变成 13，一直持有 324 | [142_W1_attention_rising.md](reports/142_W1_attention_rising.md) |
| 143 | 择时 · 维基百科“Bitcoin”浏览量暴增就离场 | **确认失败**（离场多半卖早了） | 择时超额 −6.2%，t -1.15；训练段 t -0.97，验证段 t -0.63；平移检验 p 0.93；11 次离场里 8 次期间 BTC 是涨的，2017 年两次分别错过 +43%、+57% | [143_W2_attention_spike_exit.md](reports/143_W2_attention_spike_exit.md) |

## 文件

- 测之前写下的规则和通过标准：[事先登记_第四十一轮.md](事先登记_第四十一轮.md)，哈希在 [登记哈希.txt](登记哈希.txt)。
- 代码：`run41.py`、`selftest41.py`、`common.py`（统计工具）、`verify.py`（复现）。
- 数据：见 [data/README.md](data/README.md)。
- 结果：`results/expected.json`（归档时的全部数字）、运行记录和自检记录。

## 复现

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/wikipedia_attention_failureprove && cd repos/wikipedia_attention_failureprove
pip install pandas numpy
py verify.py        # 用仓库里的数据重跑一遍，和归档的数字逐个比
py selftest41.py    # 自检
```

这些都是回测统计，不构成任何投资建议。
