# nasdaq_cot_kimchi_maker_failureprove

**用 BTC 的信号做纳指、21–23 点挂单进场、CME 机构持仓（CFTC）、泡菜溢价：第七十一到七十三轮写成 10 条规则回测，全部失败。** 属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive)。

第七十一轮另一条（BTC 的趋势决定持有纳指还是现金，编号 269）是“待观察”，按合集的规矩不公开。

| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|
| 270 | NQ2 | BTC 跌破 30 天布林下轨（1 小时线，2 个标准差）就把纳指换成现金 | 确认失败（没有择时超额） | 择时超额 −1.4%/年（t = −0.57）；训练段 / 验证段 t −1.89 / −0.26；平移检验 p = 0.51 | [详情](reports/270_NQ2_btc_bollinger_exit_nasdaq.md) |
| 271 | MK1 | BTC 永续 21–23 点做多，在 21 点开盘价挂买单进场，23 点市价出 | 确认失败（挂单也付不起成本） | 每笔净收益 −0.016%（t = −0.94），2,404 笔；不扣成本 +0.064%；成本一进一出 0.08% | [详情](reports/271_MK1_btc_21_23_maker_entry.md) |
| 272 | MK2 | ETH 永续 21–23 点做多，在 21 点开盘价挂买单进场，23 点市价出 | 确认失败（挂单也付不起成本） | 每笔净收益 +0.002%（t = 0.09），2,410 笔；不扣成本 +0.082%；成本一进一出 0.08% | [详情](reports/272_MK2_eth_21_23_maker_entry.md) |
| 273 | CT1 | CME 比特币期货里资产管理人的净多占比高于之前 26 周的中位数，就持有 BTC | 确认失败（没有择时超额） | 择时超额 +0.6%/年（t = 0.06）；训练段 / 验证段 t 1.10 / −1.11；平移检验 p = 0.43 | [详情](reports/273_CT1_cot_asset_mgr_net_long.md) |
| 274 | CT2 | CME 比特币期货里杠杆基金净空得比之前 26 周的中位数多，就持有 BTC | 确认失败（不显著，验证段很弱） | 择时超额 +20.5%/年（t = 1.86）；训练段 / 验证段 t 1.82 / 0.55；平移检验 p = 0.06 | [详情](reports/274_CT2_cot_lev_funds_net_short.md) |
| 275 | CT3 | CME 比特币期货里散户（不用申报的小户）净多占比低于之前 26 周的中位数，就持有 BTC | 确认失败（方向相反） | 择时超额 −11.5%/年（t = −1.08）；训练段 / 验证段 t −1.29 / −0.03；平移检验 p = 0.81 | [详情](reports/275_CT3_cot_small_traders_contrarian.md) |
| 276 | CT4 | CME 比特币期货里资产管理人的净多张数比 4 周前多，就持有 BTC | 确认失败（方向相反） | 择时超额 −17.9%/年（t = −1.62）；训练段 / 验证段 t −1.08 / −1.34；平移检验 p = 0.89 | [详情](reports/276_CT4_cot_asset_mgr_4w_change.md) |
| 277 | KP1_BTC | 泡菜溢价（7 天平均）低于之前一年的中位数就持有 BTC（反着韩国散户） | 确认失败（方向相反） | 择时超额 −8.4%/年（t = −0.72）；训练段 / 验证段 t −0.27 / −0.75；平移检验 p = 0.74 | [详情](reports/277_KP1_kimchi_premium_btc_contrarian.md) |
| 278 | KP2_BTC | 泡菜溢价（7 天平均）到了之前一年的 90% 分位就卖 BTC，回到中位数以下再买 | 确认失败（卖早了） | 择时超额 −11.2%/年（t = −1.06）；训练段 / 验证段 t −0.70 / −0.79；平移检验 p = 0.89 | [详情](reports/278_KP2_kimchi_premium_btc_froth_exit.md) |
| 279 | KP1_ETH | 泡菜溢价（7 天平均）低于之前一年的中位数就持有 ETH | 确认失败（方向相反） | 择时超额 −7.7%/年（t = −0.51）；训练段 / 验证段 t 0.19 / −0.65；平移检验 p = 0.71 | [详情](reports/279_KP1_ETH_kimchi_premium_eth_contrarian.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；档案：[reports/](reports/)
- 每一轮的登记、代码、数据在 `r71/`、`r72/`、`r73/`

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/nasdaq_cot_kimchi_maker_failureprove && cd repos/nasdaq_cot_kimchi_maker_failureprove
pip install numpy pandas statsmodels
py r71/dl71.py && py r73/dl73.py
py verify.py
```

不构成任何投资建议。
