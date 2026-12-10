# 301 · 每周挑 90 天对 BTC 的贝塔最低的 10 个，等权只做多（LV3）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。来自第八十三轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

对币池的超额 −0.1%/年（t = −0.02）；训练段 / 验证段 t −0.57 / 0.32；比随机选 10 个多 +3.7%（t 0.40）。

## 原始声称

- 出处：Frazzini、Pedersen（2014）的低贝塔异象。

## 复核方法

- 被检验的规则：每周挑 90 天对 BTC 的贝塔最低的 10 个，等权只做多。
- 数据和做法：Coin Metrics 社区数据（CC BY-NC 4.0）91 个资产的每日价格和市值，2018-01 到 2026-05（`dl83.py` 下载，仓库里也附了一份）。每周日从前一天市值前 50 名里选 10 个等权，换手部分每边 0.10%。超额 = 每天收益对币池等权收益回归的截距（年化），另和每周随机选 10 个的平均比。训练段到 2021-06-30。
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第八十三轮》](../r83/事先登记_第八十三轮.md)，SHA-256 在 [r83/登记哈希.txt](../r83/登记哈希.txt)。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 超额 | **−0.1%/年**（t = −0.02） |
| 训练段 / 验证段 | −8.2%（t −0.57）/ +3.7%（t 0.32） |
| 比随机选 10 个 | +3.7%（t 0.40） |
| 成本翻倍 | −1.6%（t −0.18） |
| 邻近变体 | 选 5 个 −1.0%（t −0.08）；币池前 30 +21.5%（t 2.74） |

## 失败原因

1. 低贝塔组合为 −0.1%/年（t −0.02），比随机选也只多 +3.7%。
2. 币池前 30 的变体 t 2.74，是事后看到的单个变体，不算数。
3. 按登记的标准：不满足“超额 t ≥ 3.8”；不满足“训练段、验证段 t 都 ≥ 2”；不满足“比随机选币多的部分为正且 t ≥ 2”；不满足“成本翻倍后 t ≥ 2”；不满足“邻近变体全部为正”。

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

- Coin Metrics 社区数据的资产有限，没有包括很多已经消失的币，币池有幸存者偏差（对“只做多”的规则偏乐观）。
- 登记前把起点从 2017 改到 2018（2017 年初币池只有 14 个），只看了币池大小。
- 累计登记了 301 个检验（编号到 304），t 的门槛 3.8。

不构成任何投资建议。
