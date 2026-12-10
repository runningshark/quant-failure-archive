# vix_funding_lowvol_nasdaq_failureprove

**VIX 风险开关、资金费择时、币的低波动 / 反彩票 / 低贝塔、纳指的月末效应和 Faber 均线：第八十到八十四轮的 11 条，全部失败。** 属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive)。

同几轮里的第 292（VIX 退潮）、296（ETH/BTC 比价轮动）、304（纳指 200 日均线）条是“待观察”，按合集的规矩不公开。

| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|
| 291 | VX1 | VIX 低于它之前一年的中位数就持有 BTC | 确认失败（验证段为负） | 择时超额 +20.2%/年（t = 1.72）；训练段 / 验证段 t 2.44 / −0.69；平移检验 p = 0.036 | [详情](reports/291_VX1_vix_below_median_btc.md) |
| 293 | VX3 | VIX 低于 3 个月 VIX（恐慌的期限结构正常）就持有 BTC | 确认失败（没有择时超额） | 择时超额 +2.3%/年（t = 0.35）；训练段 / 验证段 t 0.01 / 0.47；平移检验 p = 0.252 | [详情](reports/293_VX3_vix_term_structure_btc.md) |
| 294 | FD1 | BTC 资金费 7 天年化到了之前一年的 80% 分位（多头拥挤）就卖 BTC，回到中位数以下再买 | 确认失败（方向相反） | 择时超额 −13.8%/年（t = −1.22）；训练段 / 验证段 t −0.78 / −1.03；平移检验 p = 0.938 | [详情](reports/294_FD1_btc_funding_crowded_exit.md) |
| 295 | FD2 | BTC 资金费 7 天年化为正就持有 BTC | 确认失败（显著为负） | 择时超额 −16.9%/年（t = −2.46）；训练段 / 验证段 t −1.74 / −2.21；平移检验 p = 0.987 | [详情](reports/295_FD2_btc_funding_positive_hold.md) |
| 297 | NF1 | ETH 资金费 7 天年化 ≤ 0（空头拥挤）就持有 ETH，否则空仓 | 确认失败（验证段为负） | 择时超额 +11.9%/年（t = 1.32）；训练段 / 验证段 t 1.45 / −0.12；平移检验 p = 0.114 | [详情](reports/297_NF1_eth_negative_funding.md) |
| 298 | NF2 | 41 个山寨币各自资金费 7 天年化 ≤ 0 就持有这个币，等权组合 | 确认失败（不显著） | 择时超额 +6.4%/年（t = 0.93）；训练段 / 验证段 t 0.66 / 0.52；平移检验 p = 0.293 | [详情](reports/298_NF2_alts_negative_funding.md) |
| 299 | LV1 | 每周从市值前 50 的币里挑 30 天波动率最低的 10 个，等权只做多 | 确认失败（没有超额） | 对币池的超额 +4.0%/年（t = 0.53）；训练段 / 验证段 t −0.29 / 1.06；比随机选 10 个多 +7.8%（t 1.00） | [详情](reports/299_LV1_crypto_low_volatility.md) |
| 300 | LV2 | 每周挑 30 天最大单日涨幅最小的 10 个（反彩票），等权只做多 | 确认失败（为负） | 对币池的超额 −5.7%/年（t = −0.73）；训练段 / 验证段 t −0.92 / −0.18；比随机选 10 个多 −1.9%（t −0.23） | [详情](reports/300_LV2_crypto_anti_lottery.md) |
| 301 | LV3 | 每周挑 90 天对 BTC 的贝塔最低的 10 个，等权只做多 | 确认失败（没有超额） | 对币池的超额 −0.1%/年（t = −0.02）；训练段 / 验证段 t −0.57 / 0.32；比随机选 10 个多 +3.7%（t 0.40） | [详情](reports/301_LV3_crypto_low_beta.md) |
| 302 | TM1 | 月末效应：只持有每个月最后 1 个交易日和下个月头 3 个交易日的纳指，其余时间拿现金 | 确认失败（付不起成本） | 择时超额 +1.2%/年（t = 1.06）；训练段 / 验证段 t 1.70 / 0.11；平移检验 p = 0.001 | [详情](reports/302_TM1_nasdaq_turn_of_month.md) |
| 303 | TM2 | Faber 10 个月均线：月末收盘高于 10 个月平均就持有纳指一个月 | 确认失败（不显著） | 择时超额 +2.7%/年（t = 1.85）；训练段 / 验证段 t 0.80 / 1.67；平移检验 p = 0.040 | [详情](reports/303_TM2_nasdaq_faber_10m.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；档案：[reports/](reports/)；每一轮的登记和代码在 `r80/` 到 `r84/`

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/vix_funding_lowvol_nasdaq_failureprove && cd repos/vix_funding_lowvol_nasdaq_failureprove
pip install numpy pandas statsmodels scipy
py verify.py
```

不构成任何投资建议。
