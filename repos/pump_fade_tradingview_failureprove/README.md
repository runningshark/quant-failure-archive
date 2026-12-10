# pump_fade_tradingview_failureprove

**山寨币暴涨之后做空：TradingView 热门见顶脚本**。这是 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 124 条，来自第二十四轮事先登记的研究。

## 测了什么

- 事件：币安 U 本位永续合约 2020-01 到 2026-10 的"24 小时翻倍"，也就是 1 小时收盘价 ≥ 24 小时前的 2 倍。
  - 上市不满 30 天的不算；30 天内重复的只算第一次。
  - 已经下架的合约也算在内。
  - 一共 268 次，涉及 209 个合约。
- 信号一共 10 个：
  - TradingView 社区脚本库里收藏最多的 4 个"见顶 / 爆仓反转 / 衰竭"开源脚本：Liquidation Reversal Signals [AlgoAlpha]、%R Trend Exhaustion [upslidedown]、Boom Hunter [veryfid]、Exhaustion Signal [ChartingCycles]，用默认参数按原算法重写；
  - 加上 RSI(14)、SuperTrend(10, 3) 和"一涨就空"三个对照。
- 交易：按信号开空，持有 24 或 72 小时，一共 20 条规则。
  - 算了手续费（开、平各 0.10%）和资金费。
  - 空单按 1 倍杠杆算，涨到开仓价 2 倍就算爆仓。
- 校正：用 Reality Check 校正"试了 20 条"。

## 结果：确认失败

t 最高的一条是"Boom Hunter 下跌探测，持有 24 小时"：

- 每次暴涨平均 +1.37%，t = 1.08；
- Reality Check 的 p = 0.66；
- 20 条里有 15 条平均是亏的。

一涨就空，持有 24 小时平均亏 5.6%，268 次里有 34 次 1 倍空单被爆仓。等信号再空能少亏，但扣完成本和资金费之后，没有一条显著赚钱。

| # | 结论 | 档案 |
|---|---|---|
| 124 | 确认失败（最好的一条和运气分不出来） | [124_pump_fade_tradingview.md](reports/124_pump_fade_tradingview.md) |

## 文件

- 测之前写下的规则清单和通过标准：[事先登记_第二十四轮.md](事先登记_第二十四轮.md)。它和代码的 SHA-256 在 [登记哈希.txt](登记哈希.txt)。
- 代码：
  - `events24.py`：找事件；
  - `signals24.py`：10 个信号；
  - `run24.py`：开仓、收益、Reality Check、判定；
  - `selftest24.py`：自检，需要先下载数据；
  - `zoo21.py`：自检里和第 118–119 条的 RSI 写法对照用。
- PORTAL 样板：`portal_case24.py`、`tools/portal_chart24.py`。PORTALUSDT 2026-11-27 那次暴涨，是这一轮的样板，不计入检验。
  - 它的数据来自币安公开行情接口，不放在仓库里。
  - 结果的几个数字在 `results/portal_case24.json`。
- 数据：
  - `dl_stage1.py`、`dl_stage2.py` 从币安 Vision 下载原始 K 线和资金费，约 800 MB，不放在仓库里；
  - `data/` 里是事件清单等派生文件，来源和许可见 [data/README.md](data/README.md)。
- 结果：
  - `results/trades24.csv`：每个事件、每条规则一行；
  - `results/expected.json`：归档时的统计；
  - `results/run_all24.log`、`results/selftest24.log`：运行记录。

## 复现

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/pump_fade_tradingview_failureprove && cd repos/pump_fade_tradingview_failureprove
pip install pandas numpy
py verify.py                       # 用逐笔结果重算统计和判定，几秒钟
py dl_stage1.py && py dl_stage2.py && py verify.py --full    # 从原始 K 线全部重算
```

这些脚本的作者是 TradingView 上各自的发布者。这里只是按公开的算法重写、做统计检验，没有收录原代码。这个仓库和 TradingView、这些作者都没有关系。

这些都是回测统计，不构成任何投资建议。
