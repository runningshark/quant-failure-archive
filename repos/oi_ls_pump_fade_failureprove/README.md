# oi_ls_pump_fade_failureprove

**山寨币暴涨之后：持仓量骤降、多空人数比能不能抓到顶**。这是 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 125 条，来自第二十五轮事先登记的研究。它是第 124 条（[pump_fade_tradingview_failureprove](../pump_fade_tradingview_failureprove/)）的续篇。

## 为什么测这个

TradingView 上热门的爆仓类脚本，只是按杠杆倍数从前高前低算出估算的爆仓价位线，没有买卖信号。爆仓真正留下的痕迹是持仓量突然变少。

## 测了什么

- 事件：第 124 条那批币安 U 本位永续的"24 小时翻倍"里，有持仓量、多空比数据的 235 次（2022–2026）。
- 信号：用币安 Vision 的持仓量、多空人数比、大户持仓多空比（每 5 分钟一次）做 6 个信号，加上"一涨就空"对照：
  - 持仓量一小时掉 10% 或 5%；
  - 持仓量从高点回落 20%；
  - 空头扎堆；
  - 空头认输；
  - 大户偏空。
- 交易：按信号开空，持有 24 或 72 小时，一共 14 条规则。成本、资金费、1 倍爆仓都和第 124 条相同。

## 结果：确认失败

t 最高的一条是"持仓量从触发后的高点回落 20% 再空，持有 24 小时"：

- 每次暴涨平均 +3.0%，t = 1.74；
- Reality Check 的 p = 0.24。

用 2025 年以前选出来的规则（持仓量一小时掉 10%），到 2026 年平均是 −1.4%。

空头扎堆（多空人数比 < 0.5）的时候做空最差：每笔平均 −16.8%。

| # | 结论 | 档案 |
|---|---|---|
| 125 | 确认失败（最好的一条和运气分不出来） | [125_oi_ls_pump_fade.md](reports/125_oi_ls_pump_fade.md) |

## 文件

- 测之前写下的规则清单和通过标准：[事先登记_第二十五轮.md](事先登记_第二十五轮.md)。哈希在 [登记哈希.txt](登记哈希.txt)。
- 这一轮的代码：
  - `run25.py`：信号、开仓、Reality Check、判定；
  - `metrics25.py`：读持仓量和多空比，合成 1 小时；
  - `dl_metrics25.py`：下载 metrics；
  - `selftest25.py`：自检。
- 第 124 条的代码原样放在这里，因为价格、资金费和交易规则都用它们：`events24.py`、`run24.py`、`signals24.py`、`dl_stage1.py`、`dl_stage2.py`。
- 数据：`data/` 里是事件清单，来源和许可见 [data/README.md](data/README.md)。原始文件约 800 MB，由下载脚本重新下载。
- 结果：
  - `results/trades25.csv`：每个事件、每条规则一行；
  - `results/expected.json`：归档时的统计；
  - `results/trades24.csv`：第 124 条的逐笔结果，自检时核对"一涨就空"用。

## 复现

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/oi_ls_pump_fade_failureprove && cd repos/oi_ls_pump_fade_failureprove
pip install pandas numpy
py verify.py                       # 用逐笔结果重算统计和判定
py dl_stage1.py && py dl_stage2.py && py dl_metrics25.py data/events24.csv && py verify.py --full   # 全部重算
```

这些都是回测统计，不构成任何投资建议。
