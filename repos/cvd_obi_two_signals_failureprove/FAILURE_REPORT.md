# 失败总览：第六十九轮

**“指标不用堆，只有 CVD 和订单簿失衡两个信号有用，两个一致才进场”：写成规则回测，2 条都失败。**

## 共同结论

1. CVD 和订单簿失衡一致的时候顺着做，不扣成本就是负的，比随机时刻进场还差一点。
2. CVD 背离加订单簿确认，和随机时刻没有分别。
3. 换成拿 1 分钟到 4 小时，不扣成本最好的也只有千分之几个百分点，一进一出的成本是 0.11%。
4. 两个信号拆开单独用，也都不比随机好。

## 条目

| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|
| 257 | O1 | CVD 方向和订单簿失衡一致就顺着做，拿 15 分钟 | 确认失败（不扣成本就比随机进场差） | 每笔净收益 −0.127%（t = −22.06）；不扣成本 −0.017%；和随机时刻进场比 −0.014%（t = −2.70） | [详情](reports/257_O1_cvd_obi_agree_follow.md) |
| 258 | O2 | CVD 背离、订单簿失衡同方向就反着做，拿 15 分钟 | 确认失败（和随机进场没有分别） | 每笔净收益 −0.119%（t = −5.05）；不扣成本 −0.009%；和随机时刻进场比 −0.005%（t = −0.24） | [详情](reports/258_O2_cvd_divergence_obi.md) |

## 自检

`selftest69.py`：两条规则的信号用 pandas 和循环各另算一遍，逐分钟一致；截掉后面的数据，之前的信号不变；交易的净收益另算一致。输出在 `results/selftest69.txt`。

## 复现命令

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/cvd_obi_two_signals_failureprove && cd repos/cvd_obi_two_signals_failureprove
pip install numpy pandas sortedcontainers orjson
py prep68.py        # 下载并整理 24 天的 Bybit 逐笔成交和盘口，约 5 GB
py verify.py
```

## 已知缺陷

- 文章没有给参数、持有时间和出场方式，这里的写法是复核时补上的；结论只对这种写法成立（邻近变体和 1 分钟到 4 小时的持有时间都报告了）。
- 只有 24 个合约 · 天；每分钟判断一次，比文章说的“实时”慢。
- 进出按成交价算，没有考虑盘口深度和排队。
- Bybit 的原始数据不放在仓库里，`prep68.py` 重新下载。
- 累计登记了 255 个检验，t 的门槛定在 3.75。

不构成任何投资建议。
