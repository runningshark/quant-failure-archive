# crypto_multifactor_lowvol_failureprove（失败合集第 1461 条）

外部复核 [DanyangDai2000/crypto-multifactor](https://github.com/DanyangDai2000/crypto-multifactor)：币安永续日频，做多波动最低、少暴涨暴跌、资金费不高的 10 个币，每 3 天调仓。作者 2026-12-07 已自己判定 No-Go，这里独立重写一遍确认。

结论：逐日复现一致（期末净值 2.900，和作者差 1e-16）。全样本 +190% 输给 BTC 持有 +565%；相对 BTC 的 alpha −5.6%/年（t −0.34），相对同池等权 +19.7%/年（t 2.24）；2024-07 起 −12.8%。**确认失败**。详见 [FAILURE_REPORT.md](FAILURE_REPORT.md)。

| 文件 | 内容 |
|---|---|
| `事先登记_1461.md`、`事先登记_1461.sha256` | 跑之前写的复核内容和判定标准（单独先提交） |
| `code/get_data.py` | 下载作者冻结包（核对哈希）和 2026-11 前向数据到 `work/` |
| `code/r1461_core.py` | 独立重写：币池、因子、持仓、回测、Newey-West 检验 |
| `code/run_1461.py` | 主程序：重写 → 和作者结果比 → 登记的检验 → `results/` |
| `results/` | `results.json`（全部数字）、逐日净值、基准、多空版 |
| `verify.py` | 从头下载、重跑、和 `results/results.json` 逐项比对 |

```bash
py verify.py
```

原作者代码为 MIT 许可证；本文件夹没有复制作者代码和数据，只在运行时下载。
