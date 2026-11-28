# 数据

## 来源

原始数据来自币安 Vision（https://data.binance.vision），按 CC BY-NC-SA 4.0 许可使用。用到的是 U 本位永续合约的这几种月度文件：

- 日线；
- 1 小时 K 线；
- 15 分钟 K 线；
- 资金费。

原始文件约 800 MB，不放在仓库里。`py dl_stage1.py` 和 `py dl_stage2.py` 可以重新下载。

## 这里的派生文件

下面这些文件都由上面的数据算出来，同样按 CC BY-NC-SA 4.0 共享，署名 Binance：

- `events.csv`：268 个“24 小时翻倍”事件（合约、触发时刻、触发时的收盘价、24 小时前的收盘价）。
- `candidate_days.csv`：用日线先筛出的候选日子。
- `symbols_all.txt`：Vision 上 U 本位合约的目录名。
- `../results/trades24.csv`：每个事件、每条规则的开仓时刻、开仓价、平仓价、资金费和收益。

## 不在仓库里的

PORTAL 样板（不计入检验）的数据来自币安公开行情接口，不在仓库里。`portal_case24.py` 读的是 `data/portal/` 下的三个文件：1 小时 K 线、15 分钟 K 线、资金费。
