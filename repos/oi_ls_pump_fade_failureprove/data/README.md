# 数据

## 来源

原始数据来自币安 Vision（https://data.binance.vision），按 CC BY-NC-SA 4.0 许可使用：

- U 本位永续合约的 metrics 日文件，每 5 分钟一个快照，有持仓量、多空人数比、大户多空比；
- 第 124 条用到的 1 小时、15 分钟 K 线和资金费。

原始文件不放在仓库里。`dl_metrics25.py`、`dl_stage1.py`、`dl_stage2.py` 可以重新下载。

## 这里的派生文件

下面这些都由上面的数据算出来，同样按 CC BY-NC-SA 4.0 共享，署名 Binance：

- `events24.csv`：第 124 条的 268 个事件。
- `events25.csv`：其中有 metrics 数据的 235 个。
- `candidate_days.csv`：第 124 条下载 K 线时用的候选日子。
- `../results/trades25.csv`、`../results/trades24.csv`：逐笔结果。
