# 数据

## 来源

原始数据来自币安 Vision（https://data.binance.vision），按 CC BY-NC-SA 4.0 许可使用：U 本位 USDT 永续合约的日线、1 小时 K 线和资金费月度文件（含已下架的合约）。

原始文件不放在仓库里。`dl_stage1.py`（日线）、`dl36.py`（1 小时 K 线和资金费）可以重新下载。

## 这里的派生文件

下面这些都由上面的数据算出来，同样按 CC BY-NC-SA 4.0 共享，署名 Binance：

- `events_A.csv`：203 个“24 小时腰斩”事件。
- `events_B.csv`：1,215 个“24 小时涨五成”事件。
- `events24.csv`：第 124 条的 268 个“24 小时翻倍”事件（算重叠用）。
- `candidate_days.csv`：下载 1 小时 K 线时用的候选日子。
- `../results/trades36_A.csv`、`../results/trades36_B.csv`：逐笔结果。
