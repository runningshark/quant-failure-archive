# 数据

## 来源

原始数据来自币安 Vision（https://data.binance.vision），按 CC BY-NC-SA 4.0 许可使用，用的是 U 本位永续合约的日线、1 小时 K 线、15 分钟 K 线和资金费。原始文件不放在仓库里，`dl_stage1.py`、`dl_stage2.py` 可以重新下载。

## 派生文件

下面这些都由上面的数据算出来，同样按 CC BY-NC-SA 4.0 共享，署名 Binance：

- `events.csv`：268 个"24 小时翻倍"事件，和第 124 条相同。
- `candidate_days.csv`：下载 K 线时用的候选日子。
- `../results/trades27.csv`、`../results/trades24.csv`：逐笔结果。

## 不在仓库里的

PORTAL 样板的数据来自币安公开行情接口，不在仓库里。
