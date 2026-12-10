# signal_pump20_short_failureprove

**见顶信号出现后，再拉高 20% 才做空**。这是 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 131 条，来自第三十五轮事先登记的研究。它是第 124、126–130 条的续篇。

## 测了什么

- **样本**：268 次"24 小时翻倍"，和第 124 条相同。
- **信号**：65 个。第 124、126–130 条的 39 条规则，加上"触发就空"，再加上第 31–33 轮的 25 个信号。第 31–33 轮还没有结论，规则名字和代码暂不公开，只用编号。
- **入场**：信号后 24 小时内，价格拉到信号价的 1.2 倍时挂单开空；没拉到就不开单。
- **出场**：不到 30 分钟、不到 30 分钟 + 止盈 5%、拿 24 小时、24 小时 + 止盈 10%，共 260 个组合。

## 结果：确认失败

- t 最高的组合 t = 4.63，Reality Check 的 p = 0.0010。门槛是 0.000194。
- 训练段选出的组合，2026 年每次暴涨平均 −1.30%，t −1.20。
- 和信号一出就空相比：
  - 30 分钟以内基本打平；
  - 拿 24 小时，1 倍爆仓率从 5.6% 升到 9.1%。

| # | 结论 | 档案 |
|---|---|---|
| 131 | 确认失败（训练段选出的组合 2026 年是亏的） | [131_signal_pump20_short.md](reports/131_signal_pump20_short.md) |

## 文件

- **事先登记**：[事先登记_第三十五轮.md](事先登记_第三十五轮.md)，哈希在 [登记哈希.txt](登记哈希.txt)。
- **这一轮的代码**：
  - `core35.py`：入场和出场；
  - `run35.py`：统计和判定；
  - `data35.py`：读 K 线和资金费；
  - `selftest35.py`、`verify.py`。
- **第 124 条的代码**，原样放在这里：`events24.py`、`run24.py`、`signals24.py`、`dl_stage1.py`、`dl_stage2.py`。
- **输入**：
  - `results/signals35_public.csv`：第 124、126–130 条的信号，取自那几个仓库的逐笔结果；
  - `results/anon_returns35.csv`：第 31–33 轮信号的逐事件收益；
  - `results/signal_order.json`。
- **结果**：`results/trades35_public.csv`、`results/expected.json`、`results/output.txt`。
- **数据**：见 [data/README.md](data/README.md)。

## 复现

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/signal_pump20_short_failureprove && cd repos/signal_pump20_short_failureprove
pip install pandas numpy
py verify.py
```

`py verify.py --full` 会从原始 K 线重算已公开信号的逐笔结果，要先运行 `py dl_stage1.py`、`py dl_stage2.py`。

信号来自 TradingView 上各自发布者的脚本。这里只是按公开的算法重写、做统计检验，没有收录原代码。这个仓库和 TradingView、这些作者都没有关系。

这些都是回测统计，不构成任何投资建议。
