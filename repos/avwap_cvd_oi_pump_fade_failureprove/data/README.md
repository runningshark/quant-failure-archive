# 数据

## 来源

原始数据来自币安 Vision（https://data.binance.vision），按 CC BY-NC-SA 4.0 许可使用：

- 第 124 条用到的 U 本位永续合约 1 小时、15 分钟 K 线（含主动买入量）和资金费；
- 第 125 条用到的 metrics 日文件（每 5 分钟一个快照，有持仓量）；
- 这两轮新下载的一分钟 K 线（每个事件前 2 天到后 7 天，含主动买入量）。

原始文件不放在仓库里。`dl_stage1.py`、`dl_stage2.py`、`dl_metrics25.py`、`dl_m1.py` 可以重新下载。

## 这里的派生文件

下面这些都由上面的数据算出来，同样按 CC BY-NC-SA 4.0 共享，署名 Binance Vision：

- `events24.csv`：第 124 条的 268 个事件（第四十七轮用）。
- `events25.csv`：其中有 metrics 数据的 235 个（第四十八轮用）。
- `candidate_days.csv`：第 124 条下载 K 线时用的候选日子。
- `../results/` 里的逐笔结果和统计。

这个仓库和币安没有关系，也没有得到币安的赞助或认可。
