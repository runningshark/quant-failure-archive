# 201 · Coinbase 溢价 7 天平均为正就持有 BTC（CB1）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。这一条来自第五十六轮（Coinbase 溢价），和同一次登记的其他条目共用一个仓库，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

择时超额每年 +15.1%（t = 1.38），平移检验 p = 0.074。

## 原始声称

- 出处：TradingView 上的 Coinbase Premium Index 类脚本和流传的说法：Coinbase 比币安贵，说明美国的买盘强，接下来看涨。
- 声称的收益、回撤、样本外区间：没有给出扣成本以后的完整统计。

## 复核方法

- 被检验的规则：Coinbase 的 BTC-USD 日收盘价 ÷ 币安现货 BTCUSDT 日收盘价 − 1 是溢价。溢价最近 7 天的平均为正，就持有 BTC 现货（每天 UTC 0 点收盘时决定，第二天吃到），否则空仓。
- 成本：每次换仓单边 0.10%。
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第五十六到五十九轮》](../事先登记_第五十六到五十九轮.md)，SHA-256 在 [登记哈希.txt](../登记哈希.txt)。训练段和验证段的分界见登记。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 区间 | 2017-10-02 到 2026-10-31，3,317 天；持有的天数占 62%，一年换仓约 15 次 |
| 择时超额 | 每年 **+15.1%**（t = 1.38）；不扣成本 +16.5%（t = 1.52）；成本翻倍 +13.6%（t = 1.24） |
| 训练段 / 验证段 | 超额 +14.8%（t = 0.79）/ +13.3%（t = 1.20） |
| 平移检验 | p = 0.074（把仓位相对价格挪动 2,959 种，真实的排在这个位置） |
| 和一直持有比 | 规则：夏普 0.95，最大回撤 −65.7%；一直持有：夏普 0.81，最大回撤 −83.2% |
| 变体（只报告） | 只看当天 +12.2%（t 1.12）；14 天平均 +2.8%（t 0.26）；30 天平均 −0.1%（t −0.01）；晚一天 +16.2%（t 1.49） |

## 失败原因

1. 择时超额的 t 是 1.38，平移检验 p = 0.074，都没到门槛。
2. 训练段 t 0.79，验证段 t 1.20，两段都不显著。
3. 平均的天数一拉长就没了：只看当天 +12.2%，7 天 +15.1%，14 天 +2.8%，30 天 −0.1%。
4. 按登记，没有满足的标准：择时超额 t ≥ 3.75；训练段、验证段 t 都 ≥ 2；成本翻倍后 t ≥ 2；平移检验 p < 0.001。

## 剩下的东西

没有。

## 复现命令

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/tv_weekly_valuation_h1_rules_failureprove && cd repos/tv_weekly_valuation_h1_rules_failureprove
pip install pandas numpy
py dl56.py && py verify.py 56
```

## 已知缺陷 / 未验证部分

- Coinbase 的日线不放在仓库里（Coinbase 的行情数据条款不允许转发），`dl56.py` 可以从公开接口重新下载。
- 溢价用日线收盘价算，日内的变化看不到；溢价里混着 USDT 对美元的偏离，没有单独剔除。
- 只做现货的满仓 / 空仓。
- 数据来源和许可见 [data/README.md](../data/README.md)；这个仓库和币安、Coinbase、Coin Metrics 都没有关系。
- 累计登记了 230 个检验（登记里按 233 个算），t 的门槛定在 3.75。

不构成任何投资建议。
