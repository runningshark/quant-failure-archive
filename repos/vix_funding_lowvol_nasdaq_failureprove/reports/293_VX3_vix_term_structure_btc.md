# 293 · VIX 低于 3 个月 VIX（恐慌的期限结构正常）就持有 BTC（VX3）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。来自第八十轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

择时超额 +2.3%/年（t = 0.35）；训练段 / 验证段 t 0.01 / 0.47；平移检验 p = 0.252。

## 原始声称

- 出处：VIX 低于 3 个月 VIX（期限结构正常）说明市场平静，同上。

## 复核方法

- 被检验的规则：VIX 低于 3 个月 VIX（恐慌的期限结构正常）就持有 BTC。
- 数据和做法：BTC 每日价格（Coin Metrics 社区数据，CC BY-NC 4.0），2013-01 到 2026-05；VIX、3 个月 VIX 来自 FRED（不随仓库转发，`dl80.py` 下载），美股第 d 天的收盘只用在 BTC 的第 d+1 天及以后。满仓或空仓，每次进出 0.10%。择时超额 = 每天净收益对 BTC 当天涨跌回归的截距（年化 365 天），t 用 Newey-West 10 阶；平移检验把仓位相对价格平移 180 到 N−180 天。训练段到 2019 年底。
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第八十轮》](../r80/事先登记_第八十轮.md)，SHA-256 在 [r80/登记哈希.txt](../r80/登记哈希.txt)。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 超额 | **+2.3%/年**（t = 0.35） |
| 训练段 / 验证段 | +0.1%（t 0.01）/ +4.5%（t 0.47） |
| 平移检验 p | 0.252 |
| 成本翻倍 | +1.0%（t 0.15） |
| 在场时间 / 换仓 | 93% / 172 次 |
| 1 块钱变成（规则 / 一直持有） | 2,842.0 / 5,656.46 |
| 邻近变体 | 晚一天 +1.1%（t 0.17）；低于 3 个月 VIX 的 95% +6.8%（t 0.77）；低于 3 个月 VIX 的 105% +2.2%（t 0.42） |

## 失败原因

1. 93% 的日子期限结构是正常的，规则几乎一直持有，择时超额只有 +2.3%。
2. 期限结构倒挂（恐慌）的日子 BTC 年化 +104%，比正常的日子（+93%）还高。
3. 按登记的标准：不满足“择时超额 t ≥ 3.8”；不满足“训练段、验证段 t 都 ≥ 2”；不满足“平移检验 p ≤ 0.001”；不满足“成本翻倍后 t ≥ 2”；满足“邻近变体全部为正”。

## 剩下的东西

没有。

## 复现命令

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/vix_funding_lowvol_nasdaq_failureprove && cd repos/vix_funding_lowvol_nasdaq_failureprove
pip install numpy pandas statsmodels scipy
py verify.py
```

## 已知缺陷 / 未验证部分

- VIX 是美股的恐慌指数，美股周末不交易，周末沿用周五的值。
- 同一轮的第 292 条（VIX 比 20 天前低就持有）是“待观察”，不公开。
- 累计登记了 301 个检验（编号到 304），t 的门槛 3.8。

不构成任何投资建议。
