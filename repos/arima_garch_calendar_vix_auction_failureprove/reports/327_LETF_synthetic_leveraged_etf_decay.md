# 327 · 杠杆 ETF 损耗：同时做空 2 倍做多和 2 倍做空的合成 ETF 各 50%，每月调回（LETF）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。来自第八十九轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

扣成本后年化 −5.2%（t = −0.58）；训练段 / 验证段 t −0.60 / 0.92。

## 原始声称

- 出处：同时做空一对杠杆 ETF 吃每日重置的损耗。

## 复核方法

- 被检验的规则：杠杆 ETF 损耗：同时做空 2 倍做多和 2 倍做空的合成 ETF 各 50%，每月调回。
- 数据和做法：Ken French 日度市场收益（1926 起）、美联储历年议息日期（`dl89.py` 下载，不随仓库转发）。持有市场或拿国债，换仓每边 0.10%。择时超额 = 每天净超额收益对市场超额收益回归的截距（年化 252 天），Newey-West 10 阶；平移检验。**美股，不是加密货币。**
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第八十九轮》](../r89/事先登记_第八十九轮.md)，SHA-256 在 [r89/登记哈希.txt](../r89/登记哈希.txt)。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 扣成本后 | **−5.2%/年**（t = −0.58） |
| 训练段 / 验证段 | −10.5%（t −0.60）/ +0.4%（t 0.92） |
| 成本翻倍 | +210.8%（t 1.53） |
| 邻近变体 | 3 倍 −84.1%（t −1.15）；每周调回 −3.7%（t −0.74） |

## 失败原因

1. 1929–1932 年做空的那只反向 ETF 涨得太多，组合在 1932-08 已经亏掉一半，1940-05 净值跌到零以下（爆仓）。之后的数字没有意义。
2. 不扣成本的平均 +6.8%（t 1.31）只是说明损耗存在；真实的杠杆 ETF 2006 年才有，这里是合成的。
3. 按登记的标准：不满足“扣成本后平均收益 t ≥ 3.8”；不满足“训练段、验证段 t 都 ≥ 2”；不满足“成本翻倍后 t ≥ 2”；不满足“变体全部为正”。

## 剩下的东西

没有。

## 复现命令

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/arima_garch_calendar_vix_auction_failureprove && cd repos/arima_garch_calendar_vix_auction_failureprove
pip install numpy pandas statsmodels scipy scikit-learn arch openpyxl
py verify.py
```

## 已知缺陷 / 未验证部分

- 同一轮的第 321、326 条不公开。
- 合成杠杆 ETF 的组合爆仓以后的数字没有意义，代码没有在爆仓时停下来（登记以后发现，判定不受影响）。
- VB1 的变体参数名冲突，第一次运行报错，改名后重跑，规则没有变。
- 累计登记了 336 个检验（编号到 341），t 的门槛 3.8。

不构成任何投资建议。
