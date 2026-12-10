# trend_session_dip_limit_failureprove

**BTC 的经典趋势规则（12 个月动量、200 日均线，2012 年起）、21–23 点挂单换到山寨币、跌一点就挂单接：第七十七到七十九轮的 4 条，全部失败。** 属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive)。

第七十七轮另一条（Faber 10 个月均线，编号 287）是“待观察”，按合集的规矩不公开。

| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|
| 286 | TS1 | 12 个月动量：月末收盘比 12 个月前高就持有 BTC 一个月 | 确认失败（没有择时超额） | 择时超额 +7.1%/年（t = 0.82）；训练段 / 验证段 t 0.11 / 1.24；平移检验 p = 0.34 | [详情](reports/286_TS1_btc_12m_tsmom.md) |
| 288 | TS3 | 200 日均线：每天收盘高于 200 日均线就持有 BTC | 确认失败（不显著，验证段很弱） | 择时超额 +16.2%/年（t = 1.63）；训练段 / 验证段 t 1.39 / 0.89；平移检验 p = 0.15 | [详情](reports/288_TS3_btc_200d_sma.md) |
| 289 | AS1 | 21–23 点（UTC）在开盘价挂买单、23 点市价出，41 个山寨币永续每天等权 | 确认失败（付不起成本） | 每天组合净收益 −0.006%（t = −0.22）；不扣成本 +0.074%；比对照多 +0.069%（t = 2.61） | [详情](reports/289_AS1_alts_21_23_maker.md) |
| 290 | DL1 | 0 点到 19 点开始的每个整点，在开盘价下方 0.20% 挂买单，2 小时后市价卖（43 个永续，每天等权） | 确认失败（反弹是真的，但远小于成本） | 每天组合净收益 −0.053%（t = −8.00）；不扣成本 +0.027%；比对照多 +0.018%（t = 8.57） | [详情](reports/290_DL1_dip_limit_2h_43_perps.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；档案：[reports/](reports/)；每一轮的登记和代码在 `r77/`、`r78/`、`r79/`

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/trend_session_dip_limit_failureprove && cd repos/trend_session_dip_limit_failureprove
pip install numpy pandas statsmodels
py verify.py
```

不构成任何投资建议。
