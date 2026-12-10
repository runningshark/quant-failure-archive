# negative_funding_eul_type_failureprove

**极端负资金费率之后，按网上的几种说法做多或做空：登记的 4 条全部失败**（结算前开多收资金费；出现极端负费率后做空等出货；EUL 型——先暴涨再出现极端负费率——做多等逼空、做空等出货）。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive)。

同一次登记里还有 1 条（第 251 条）结果是“待观察”，按合集的规矩不公开。

| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|
| 252 | N2 | 极端负费率：结算前 1 分钟开多收资金费，拿 4 小时 | 确认失败（平均为正但不显著，中位数是亏的） | 每笔净收益 +0.11%（t = 0.47），中位数 −0.37%，胜率 46% | [详情](reports/252_N2_long_before_settlement_4h.md) |
| 253 | N3 | 极端负费率（每段第一次）：结算后开空，拿 24 小时（出货说） | 确认失败（平均是亏的） | 每笔净收益 −2.54%（t = −2.52），中位数 +1.48%，胜率 57% | [详情](reports/253_N3_short_after_settlement_24h.md) |
| 254 | N4 | EUL 型（之前 24 小时涨 ≥ 30% 后第一次极端负费率）：结算前 1 分钟开多，拿 24 小时（逼空说） | 确认失败（平均为正但不显著，中位数是亏的） | 每笔净收益 +6.25%（t = 1.89），中位数 −3.90%，胜率 41% | [详情](reports/254_N4_eul_type_long_24h.md) |
| 255 | N5 | EUL 型：结算后开空，拿 24 小时（出货说） | 确认失败（平均是亏的） | 每笔净收益 −5.47%（t = −1.65），中位数 +4.65%，胜率 61% | [详情](reports/255_N5_eul_type_short_24h.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第六十七轮.md](事先登记_第六十七轮.md)，SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 代码：`ev67.py`（事件、交易）、`r67.py`（规则、统计、判定）、`dl67.py`（下载）
- 数据：见 [data/README.md](data/README.md)

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/negative_funding_eul_type_failureprove && cd repos/negative_funding_eul_type_failureprove
pip install pandas numpy
py dl67.py m1        # 下载事件前后的 1 分钟线，约 670 MB
py verify.py
```

## 数据和许可

数据来自币安官方数据站 [Binance Vision](https://data.binance.vision)，按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供：署名、非商业、相同方式共享。这个仓库和币安没有关系，也没有得到币安的赞助或认可。

不构成任何投资建议。
