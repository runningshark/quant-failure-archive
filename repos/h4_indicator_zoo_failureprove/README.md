# h4_indicator_zoo_failureprove

**指标大全换到 4 小时图（BTC）**。这是 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 122 条，来自第二十三轮事先登记的研究。

## 测了什么

前三批测过的日线指标规则，原样用到 BTC 的 4 小时 K 线上，一共 631 条、74 类。三批分别是：

- 第三轮的 450 条，去掉了日历类；
- 第二十一轮的 145 条；
- 第二十二轮 TradingView 社区热门脚本的 36 条。

参数不变，按 K 线根数算。很多人在 TradingView 上就是这么用的：换了时间周期，指标的默认参数不改。

最后用 Reality Check 校正"试了 631 条"。

## 结果：确认失败

- 最好的一条是"250 根涨幅 > 0% 持有"，t 3.16。
- 全靠运气时，最大 t 的 95% 分位是 3.50；p = 0.125。
- 只用训练段（到 2023-12-31）选出的最好规则，验证段 t 只有 0.87。

| # | 结论 | 档案 |
|---|---|---|
| 122 | 确认失败（最好的一条和运气分不出来） | [122_A_btc_4h_indicator_zoo.md](reports/122_A_btc_4h_indicator_zoo.md) |

登记里还有一组 B（ETH 的 4 小时 K 线），它没有放进失败档案，不在这个仓库里。

## 文件

- 测之前写下的规则清单和通过标准：[事先登记_第二十三轮.md](事先登记_第二十三轮.md)。它和规则代码的 SHA-256 在 [登记哈希.txt](登记哈希.txt)。
- 规则：
  - `zoo3.py`、`zoo21.py`、`zoo22.py`：前三批登记时的规则代码，一字没改；
  - `zoo23.py`：把三批串起来。
- `specs.py`：读数据、收益、Reality Check、判定。和研究时用的 specs23.py 只差一处：只算 A 组。
- `verify.py`：复现，约 1 分钟，结果写到 `results/output.txt`，每条规则一行写到 `results/rules_A.csv`。
- `selftest.py`：自检，记录在 `results/selftest.log`。
- 数据：`data/`，来源和许可见 [data/README.md](data/README.md)。`download_data.py` 可以重新下载、合成。

## 复现

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/h4_indicator_zoo_failureprove && cd repos/h4_indicator_zoo_failureprove
pip install pandas numpy
py verify.py
```

这些都是回测统计，不构成任何投资建议。
