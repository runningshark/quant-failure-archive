# 失败总览：第六十到六十一轮

**顺着上一批留下的两条线索再查一步：登记的 5 个检验里 4 个失败**（Camarilla 枢轴点改成挂限价单进场 2 条；Coinbase 溢价换成小时数据、晚一小时再照做 2 条）。另外 1 条（每小时看一次的 Coinbase 溢价）结果是“待观察”，按合集的规矩不公开，编号 237 留给它。

## 这一批的共同结论

1. **在 H3 / L3 挂单反着做：省下了一部分成本，但信号也没了。** 每笔成本从 0.14R 降到 0.10R（七成的单是止损出场，还是市价），和随手挂单比只多 0.032R（t 1.68）。
2. **突破 H4 / L4 以后挂单等回踩：信号还在，刚好够付成本。** 不扣成本每笔比随手挂单多 0.124R（t 3.18），每一年都是正的；成本 0.107R，扣完是 +0.005R。
3. **Coinbase 溢价的日线规则，把看信号的时刻提前一小时以后不显著**（BTC +13.6%，t 1.26；ETH +18.0%，t 1.22），而且训练段（2022 年以前）是负的。但提前 2 小时、4 小时的结果又比 1 小时好，说明单看一个小时的溢价噪声很大。

## 条目

| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|
| 234 | Q1 | Camarilla H3 / L3 挂限价单反着做（BTC、ETH） | 确认失败（扣成本后亏，和随手挂单没有可靠的分别） | 扣成本后每笔 −0.087R（t = −4.41）；和随手挂单比 +0.032R（t = 1.68） | [详情](reports/234_Q1_camarilla_h3_l3_limit_fade.md) |
| 235 | Q2 | Camarilla H4 / L4 突破后在 H4 / L4 挂限价单等回踩（BTC、ETH） | 确认失败（不扣成本比随手挂单好一点，刚够付成本） | 扣成本后每笔 +0.005R（t = 0.13）；和随手挂单比 +0.124R（t = 3.18） | [详情](reports/235_Q2_camarilla_h4_l4_limit_retest.md) |
| 236 | R1 | BTC：23 点的 Coinbase 溢价高于自己 30 天平均，0 点起持有一天（晚一小时照做） | 确认失败（晚一小时照做以后不显著，训练段是负的） | 择时超额每年 +13.6%（t = 1.26），训练段 −1.8%、验证段 +27.2%，平移检验 p = 0.023 | [详情](reports/236_R1_coinbase_premium_btc_23h_snapshot.md) |
| 238 | R3 | ETH：23 点的 Coinbase 溢价高于自己 30 天平均，0 点起持有一天（晚一小时照做） | 确认失败（晚一小时照做以后不显著，训练段是负的） | 择时超额每年 +18.0%（t = 1.22），训练段 −18.7%、验证段 +49.4%，平移检验 p = 0.025 | [详情](reports/238_R3_coinbase_premium_eth_23h_snapshot.md) |

## 自检

`selftest60_61.py`：截短数据后以前的交易、仓位不变；第六十轮每条抽 300 笔按登记的文字重算（枢轴点、成交、止损止盈、出场、净 R）；第六十一轮不用 pandas 另写一遍，逐天一致。输出在 `results/selftest60_61.txt`（公开的版本只留了失败的那几条）。
自检第一次跑时有两处不一致，都是核对脚本自己的问题（一处是“两边都碰到”的条件写得比主程序严，一处是把币安 43 根不在整点的小时线当成了整点的），改的是核对脚本，主程序和结果没有动。

## 复现命令

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/camarilla_limit_coinbase_hourly_failureprove && cd repos/camarilla_limit_coinbase_hourly_failureprove
pip install pandas numpy
py verify.py            # 第 60 轮从数据重算；第 61 轮要先 py dl61.py（下载 Coinbase 小时线）
```

## 已知缺陷

- 数据来源和许可见 [data/README.md](data/README.md)；这个仓库和币安、Coinbase 都没有关系。
- 累计登记了 235 个检验，t 的门槛定在 3.75。
- 两轮都是顺着上一批的事后线索做的。

不构成任何投资建议。
