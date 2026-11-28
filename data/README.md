# data/ 里的数据

和第 118–119 条的仓库（[d1_indicator_zoo2_failureprove](https://github.com/runningshark/d1_indicator_zoo2_failureprove)）的 `data/` 逐个相同。

| 文件 | 内容 | 来源和许可 |
|---|---|---|
| `btc_spot_ohlcv.csv` | BTCUSDT 现货每天的开盘、最高、最低、收盘、成交额（`qvol`，USDT），2017-08-17 到 2026-10-31，3,363 天，没有缺的日子 | Binance Vision，CC BY-NC-SA 4.0 |
| `perp_open.csv.gz`、`perp_high.csv.gz`、`perp_low.csv.gz`、`perp_close.csv.gz`、`perp_qvol.csv.gz` | 48 个币安 U 本位永续合约每天的开盘、最高、最低、收盘、成交额，2019-09-01 到 2026-10-31；没有数据（含当天成交额为 0）的记空。收盘价和第十九、二十轮仓库的 `perp_close.csv.gz` 逐个相同 | Binance Vision，CC BY-NC-SA 4.0 |
| `funding_daily.csv` | 这 48 个合约每天的资金费，2020-02-01 到 2026-10-31（和第十九、二十轮仓库的相同） | Binance Vision，CC BY-NC-SA 4.0 |
| `universe.json` | 每个季度第一天选出的 10 个合约（2020-04-01 到 2026-10-01，27 个季度），和第十到二十轮相同 | 本研究（由 Binance Vision 的数据算出） |

## 怎么重新下载、合成

- `download_data.py`：从 Binance Vision 下载 48 个合约的月度日线（2019-09 到 2026-10）、BTCUSDT 现货的月度日线（2017-08 到 2026-10）、资金费，月度文件缺的日子用日度文件补，原始的 zip 放在 `data/raw_daily/`（不进仓库）；下载完调用 `build_data.py` 合成日线，自己写 `funding_daily.csv`。
- `py download_data.py --offline`：不下载，只用 `data/raw_daily/` 里已有的文件合成。
- 2026-11-28 核对过：用 `--offline` 从原始文件（6,371 个月度文件、77 个日度文件）重新合成的 7 个文件和这里的逐个相同（压缩文件比较解压后的内容）。完整的重新下载没有从头到尾重跑过。

## 许可

- **Binance Vision**：按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供（署名、非商业、相同方式共享）。改动：把月度、日度文件合成每个字段一个文件，只留用到的列，资金费按天加总；数值没有改过。
- 由这些数据算出来的结果和报告（`results/`、`reports/`、`FAILURE_REPORT.md`）同样按 CC BY-NC-SA 4.0 提供，署名 Binance Vision。这个仓库和币安没有关系，也没有得到币安的赞助或认可。

## 几个数据上的情况

- 开盘时间是微秒的（2025 年起的现货文件）先换成毫秒再归到 UTC 的日期。
- 3 天以内的缺数在 `specs.py` 里沿用前一天的值；更长的断档当作没有数据（和第三轮相同）。
- 1000FLOKI、1000PEPE、1000SATS、1000SHIB 的合约是 1000 个币一份，价格是现货的 1000 倍；这里只用涨跌幅，不受影响。
