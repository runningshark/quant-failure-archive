# size_factor_failureprove

**规模因子：小市值溢价**。这是 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 144 条，来自第四十二轮事先登记的研究。

## 结果：全部失败

| # | 测了什么 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|
| 144 | 周度 · 规模因子：多小市值、空大市值 | **确认失败**（没有小市值溢价，2024 年起是反的） | 年化 **−13.0%**，t -0.72；训练段 +1.8%，验证段 −34.5%（t -1.50）；回撤 −78%；只有 56 个老币 | [144_Z1_size_factor.md](reports/144_Z1_size_factor.md) |

## 文件

- 测之前写下的规则和通过标准：[事先登记_第四十二轮.md](事先登记_第四十二轮.md)，哈希在 [登记哈希.txt](登记哈希.txt)。
- 代码：`run42.py`、`selftest42.py`、`common.py`（统计工具）、`verify.py`（复现）。
- 数据：见 [data/README.md](data/README.md)。
- 结果：`results/expected.json`（归档时的全部数字）、运行记录和自检记录。

## 复现

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/size_factor_failureprove && cd repos/size_factor_failureprove
pip install pandas numpy
py verify.py        # 用仓库里的数据重跑一遍，和归档的数字逐个比
py selftest42.py    # 自检
```

这些都是回测统计，不构成任何投资建议。
