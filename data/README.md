# data/ 里的数据

| 文件 | 内容 | 来源和许可 |
|---|---|---|
| `oi_daily.csv` | BTCUSDT（2020-09-01 起）、ETHUSDT（2021-12-01 起）永续合约每个 UTC 日的最后一个持仓量快照：当天的行数 `n_rows`、最后一行的时刻 `last_time`、持仓量 `oi`（币的个数）和持仓价值 `oi_value`（USDT），到 2026-10-31 | 由 Binance Vision 的 metrics 文件合成，CC BY-NC-SA 4.0 |
| `daily/perp_close.csv.gz` | 48 个币安 U 本位永续合约的日收盘价，2019-09-01 到 2026-10-31（这一轮只用 BTCUSDT、ETHUSDT，2020-01-01 起有价格） | Binance Vision，CC BY-NC-SA 4.0 |
| `funding_daily.csv` | 这 48 个合约每天的资金费，2020-02-01 到 2026-10-31 | Binance Vision，CC BY-NC-SA 4.0 |
| `universe.json` | 每个季度第一天选出的 10 个合约，和以前各轮相同 | 本研究（由 Binance Vision 的数据算出） |
| `coinmetrics_btc_price.csv` | BTC 每日价格（`PriceUSD`），2010-07-18 到 2026-05-23（和第十六、十八、十九轮的仓库相同） | Coin Metrics 社区数据，CC BY-NC 4.0 |
| `coinmetrics_eth_price.csv` | ETH 每日价格（`PriceUSD`），2015-08-08 到 2026-05-23 | Coin Metrics 社区数据，CC BY-NC 4.0 |
| `moon_phases.csv` | 2012–2027 年每次新月、满月的时刻（UTC，到秒） | 本研究按 Meeus《Astronomical Algorithms》（第 2 版）第 49 章算的（`moon.py`） |

## 怎么重新下载、合成

- `download_metrics.py`：Binance Vision 的 metrics 文件（每天一个，约 4,000 个，下载慢），合成 `oi_daily.csv`；`py download_metrics.py build` 只合成。
- `download_cm.py`：Coin Metrics 的 `btc.csv`、`eth.csv`，写出两个价格文件。
- `download_daily.py`：48 个合约的日线和资金费（和第十四、十五、十七、十九轮仓库相同）。
- `moon.py`：重新算 `moon_phases.csv`，并和书上的例题、2024 年公开的月相时刻核对。

2026-11-28 核对过：从原始文件重新合成的 `oi_daily.csv`、两个价格文件、重新算的 `moon_phases.csv` 和这里的逐字节相同。

## 几个数据上的情况

- metrics 文件里有些日子每一行都出现两次（当天 576 行而不是 288 行），不影响“最后一个快照”。
- 3 个日子的最后一个快照不在 23:00 UTC 以后（BTCUSDT 2021-02-19 20:00、2024-02-16 13:30，ETHUSDT 2024-02-16 13:30），按登记当作没有数据。
- 3 个日子的最后一个快照持仓量记成 0（BTCUSDT 2022-03-07、2024-07-10，ETHUSDT 2022-03-07），是数据错误，程序里当作没有数据（见 FAILURE_REPORT.md 的“已知缺陷”）。`oi_daily.csv` 里原样保留。
- 月相的时刻是力学时减 69 秒（ΔT）；规则只用到“新月是哪一天（UTC）”。

## 许可

- **Binance Vision**：按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供（署名、非商业、相同方式共享）。改动：metrics 只留每天最后一个快照的持仓量；日线、资金费合成一个文件，只留用到的列；数值没有改过。
- **Coin Metrics 社区数据**：[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（署名、非商业）。改动：只留价格这一列。来源：Coin Metrics Community Data，<https://github.com/coinmetrics/data>。
- 由这些数据算出来的结果和报告（`results/`、`reports/`、`FAILURE_REPORT.md`）按 CC BY-NC-SA 4.0 提供，署名 Binance Vision 和 Coin Metrics。这个仓库和这些机构都没有关系，也没有得到它们的赞助或认可。
