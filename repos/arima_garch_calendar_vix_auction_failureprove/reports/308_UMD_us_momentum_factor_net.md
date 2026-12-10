# 308 · 动量因子 UMD：做多过去 12 个月（跳过最近 1 个月）涨得最多的美股，做空涨得最少的（UMD）

属于 [量化失败合集](https://github.com/runningshark/quant-failure-archive)。来自第八十六轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。

## 一句话结论

扣成本后年化 +2.4%（t = 1.66）；训练段 / 验证段 t 0.94 / 1.40。

## 原始声称

- 出处：Jegadeesh 和 Titman（1993）、Carhart（1997）的动量因子。

## 复核方法

- 被检验的规则：动量因子 UMD：做多过去 12 个月（跳过最近 1 个月）涨得最多的美股，做空涨得最少的。
- 数据和做法：Ken French 数据库的日度动量因子（1927 起，`dl86.py` 下载，不随仓库转发）。每天的因子收益减去每年 4% 的假设成本，平均值的 t 用 Newey-West 10 阶。训练段到 1976 年底。
- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第八十六轮》](../r86/事先登记_第八十六轮.md)，SHA-256 在 [r86/登记哈希.txt](../r86/登记哈希.txt)。

## 实际数字

| 项目 | 复核结果 |
|---|---|
| 扣成本后 | **+2.4%/年**（t = 1.66） |
| 训练段 / 验证段 | +1.8%（t 0.94）/ +3.0%（t 1.40） |
| 成本翻倍 | −1.6%（t −1.12） |
| 邻近变体 | 去掉每年 1 月 +4.8%（t 3.31）；月度收益（Newey-West 3 阶） +2.8%（t 1.93）；1963 年起 +3.3%（t 1.79） |

## 失败原因

1. 不扣成本 +6.4%（t 4.43），动量是真的；扣掉每年 4% 只剩 +2.4%，成本翻倍就为负。
2. 2000 年以后几乎为零，最大回撤 −85%（1932、2009 两次动量崩盘）。
3. 按登记的标准：不满足“扣成本后平均收益 t ≥ 3.8”；不满足“训练段、验证段 t 都 ≥ 2”；不满足“成本翻倍后 t ≥ 2”；满足“变体全部为正”。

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

- 成本是假设的。
- 同一轮的第 309、310 条是“待观察”，不公开。
- 累计登记了 336 个检验（编号到 341），t 的门槛 3.8。

不构成任何投资建议。
