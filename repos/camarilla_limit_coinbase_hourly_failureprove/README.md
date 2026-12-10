# camarilla_limit_coinbase_hourly_failureprove

**顺着上一批留下的两条线索再查一步：登记的 5 个检验里 4 个失败**（Camarilla 枢轴点改成挂限价单进场 2 条；Coinbase 溢价换成小时数据、晚一小时再照做 2 条）。属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive)。

另外 1 条（每小时看一次的 Coinbase 溢价）结果是“待观察”，按合集的规矩不公开，编号 237 留给它。

| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|
| 234 | Q1 | Camarilla H3 / L3 挂限价单反着做（BTC、ETH） | 确认失败（扣成本后亏，和随手挂单没有可靠的分别） | 扣成本后每笔 −0.087R（t = −4.41）；和随手挂单比 +0.032R（t = 1.68） | [详情](reports/234_Q1_camarilla_h3_l3_limit_fade.md) |
| 235 | Q2 | Camarilla H4 / L4 突破后在 H4 / L4 挂限价单等回踩（BTC、ETH） | 确认失败（不扣成本比随手挂单好一点，刚够付成本） | 扣成本后每笔 +0.005R（t = 0.13）；和随手挂单比 +0.124R（t = 3.18） | [详情](reports/235_Q2_camarilla_h4_l4_limit_retest.md) |
| 236 | R1 | BTC：23 点的 Coinbase 溢价高于自己 30 天平均，0 点起持有一天（晚一小时照做） | 确认失败（晚一小时照做以后不显著，训练段是负的） | 择时超额每年 +13.6%（t = 1.26），训练段 −1.8%、验证段 +27.2%，平移检验 p = 0.023 | [详情](reports/236_R1_coinbase_premium_btc_23h_snapshot.md) |
| 238 | R3 | ETH：23 点的 Coinbase 溢价高于自己 30 天平均，0 点起持有一天（晚一小时照做） | 确认失败（晚一小时照做以后不显著，训练段是负的） | 择时超额每年 +18.0%（t = 1.22），训练段 −18.7%、验证段 +49.4%，平移检验 p = 0.025 | [详情](reports/238_R3_coinbase_premium_eth_23h_snapshot.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第六十到六十一轮.md](事先登记_第六十到六十一轮.md)，SHA-256 在 [登记哈希.txt](登记哈希.txt)
- 代码：`specs60.py`、`signals59.py`、`base43.py`、`pa_engine.py`（Camarilla 挂限价单）；`r61.py`（Coinbase 溢价）；`common.py`（统计）
- 数据：见 [data/README.md](data/README.md)。Coinbase 的小时线不放在仓库里
- 复现：`py verify.py`

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/camarilla_limit_coinbase_hourly_failureprove && cd repos/camarilla_limit_coinbase_hourly_failureprove
pip install pandas numpy
py verify.py
```

## 数据和许可

K 线来自币安官方数据站 [Binance Vision](https://data.binance.vision)，按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供：署名、非商业、相同方式共享。这个仓库和币安、Coinbase 都没有关系，也没有得到它们的赞助或认可。

不构成任何投资建议。
