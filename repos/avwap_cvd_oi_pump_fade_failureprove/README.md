# avwap_cvd_oi_pump_fade_failureprove

**山寨币暴涨之后做空：锚定 VWAP、CVD 背离、一分钟 Footprint 近似、持仓量四象限，都没有通过。** 这是 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 163、164 条，来自第四十七、四十八轮事先登记的研究，是第 124–131 条（同一批“24 小时翻倍”事件）的续篇。

| # | 测了什么 | 事件 | 规则 | 最好的一条 | t | Reality Check p | 结论 | 档案 |
|---|---|---|---|---|---|---|---|---|
| 163 | 锚定 VWAP（3 条）、CVD（3 条）、一分钟 Footprint 近似（2 条） | 268 | 18 | F2 买方失衡却收阴（Footprint 近似） · 持有 72 小时：每次 +1.14% | 1.84 | 0.291 | 确认失败 | [详情](reports/163_avwap_cvd_footprint_pump_fade.md) |
| 164 | 持仓量四象限（5 条） | 235 | 12 | Q4 价跌仓降（4 小时） · 持有 72 小时：每次 +3.40% | 1.23 | 0.474 | 确认失败 | [详情](reports/164_oi_quadrants_pump_fade.md) |

**限制**：Footprint 那两条用的是一分钟 K 线里的主动买卖量，不是逐笔成交，只是近似；每个方向在 TradingView 上有很多写法，这里各写了几条明确的规则，不是某一个脚本的移植。

## 文件

- 测之前写下的规则和通过标准：[事先登记_第四十七到四十九轮.md](事先登记_第四十七到四十九轮.md)（和第四十九轮共用一份登记；这个仓库是其中第 2、3、4、7、8 节的第四十七、四十八轮部分）。哈希在 [登记哈希.txt](登记哈希.txt)。
- 这两轮的代码：`signals47.py`（信号）、`run47.py`（开仓、Reality Check、判定）、`selftest47.py`（自检）、`dl_m1.py`（下载一分钟 K 线）。
- 第 124、125 条的代码原样放在这里，因为事件、价格、资金费、持仓量和交易规则都用它们：`events24.py`、`run24.py`、`signals24.py`、`metrics25.py`、`dl_stage1.py`、`dl_stage2.py`、`dl_metrics25.py`。
- 数据：`data/` 里是事件清单，来源和许可见 [data/README.md](data/README.md)。原始文件约 900 MB，由下载脚本重新下载。
- 结果：`results/trades47.csv`、`results/trades48.csv`（每个事件、每条规则一行），`results/expected47.json`、`results/expected48.json`（归档时的统计），`results/diag47.json`（登记里说要另外报告的几项），`results/trades24.csv`、`results/trades25.csv`（自检核对“触发就空”用）。

## 复现

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/avwap_cvd_oi_pump_fade_failureprove && cd repos/avwap_cvd_oi_pump_fade_failureprove
pip install pandas numpy
py verify.py                       # 用逐笔结果重算两轮的统计和判定
py dl_stage1.py && py dl_stage2.py && py dl_metrics25.py data/events24.csv && py dl_m1.py && py verify.py --full   # 全部重算
```

这些都是回测统计，不构成任何投资建议。

## 更正（2026-11-29）

事先登记第 17 行和第 163 条的档案里说 Footprint IQ Pro 这类脚本是闭源的，这是错的：Footprint IQ Pro [TradingIQ] 是开源、免费的。登记文件已经记了哈希，不改；更正写在[第 163 条的档案](reports/163_avwap_cvd_footprint_pump_fade.md)里。按它公开的说明重写的版本见合集第 239、240 条。
