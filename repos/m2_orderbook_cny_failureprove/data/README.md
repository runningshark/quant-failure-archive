# data/ 里的数据

| 文件 | 内容 | 来源和许可 |
|---|---|---|
| `daily/perp_close.csv.gz` | 48 个币安 U 本位永续合约的日收盘价（UTC 0 点开盘的那根日线），2019-09-01 到 2026-10-31；列名是合约名，没有数据的是空的 | Binance Vision，CC BY-NC-SA 4.0 |
| `funding_daily.csv` | 这 48 个合约每天的资金费（当天各次结算加总；正好 UTC 0 点结算的那一次算在前一天），2020-02-01 到 2026-10-31 | Binance Vision，CC BY-NC-SA 4.0 |
| `funding_events.csv.gz` | 每次资金费结算一行：`sym`、`calc_time`（结算时刻，UTC 毫秒）、`interval_h`（结算间隔，小时；早期的文件没有这一列，是空的）、`rate`（这一次的费率） | Binance Vision，CC BY-NC-SA 4.0 |
| `h1/<合约>.csv.gz` | 48 个合约的 1 小时 K 线：`t`（开盘时间，UTC 毫秒）、`o`、`h`、`l`、`c`、`qv`（成交额）。只下载了每个合约在币池里的季度，加上前一个月和后一个月（`needed_ranges.txt`），和第十到十四轮的仓库相同 | Binance Vision，CC BY-NC-SA 4.0 |
| `bookdepth_daily.csv` | BTCUSDT、ETHUSDT 永续合约的订单簿深度，每个合约每个 UTC 日一行：`n_snap`（当天快照的个数，正常是 2,880 个，大约每 30 秒一次）、`b1`–`b5`（离中间价 1%–5% 以内的买单金额，USDT，当天所有快照之和）、`a1`–`a5`（卖单，同上），2023-01-01 到 2026-10-31 | Binance Vision，CC BY-NC-SA 4.0 |
| `btc_spot_daily.csv` | BTCUSDT 现货的日收盘价，2017-08-17 到 2026-10-31（没有缺的日子） | Binance Vision，CC BY-NC-SA 4.0 |
| `universe.json` | 每个季度第一天选出的 10 个合约（2020-04-01 到 2026-10-01，27 个季度），和以前各轮相同 | 本研究（由 Binance Vision 的数据算出） |
| `m2_monthly.csv` | 美国 M2，季节调整，月度，十亿美元（H.6 的序列 `M2.M`），`month_end` 是那个月的最后一天，1959-01 到 2026-10 | 美联储理事会 H.6，公有领域；注明来源：Board of Governors of the Federal Reserve System |
| `coinmetrics_btc_price.csv` | BTC 每日价格（`PriceUSD`），2010-07-18 到 2026-05-23（和第十六轮的仓库相同） | Coin Metrics 社区数据，CC BY-NC 4.0 |
| `cny_dates.csv` | 2013–2026 年的春节（正月初一）日期，14 个；和网上公开的历表（例如维基教科书的 Ba Zi/Chinese New Year 表）核对过 | 公开的历法事实 |

## 怎么重新下载、合成

- `download_daily.py`：48 个合约和现货的日 K 线、资金费（Binance Vision 的月度文件，缺的日子用日度文件补），合成 `perp_close`、`funding_daily`（还会合成一个 `spot_close`，这一轮没有用）；原始 zip 放在 `data/raw_daily/`。和第十四、十五、十七轮的仓库相同。
- `download_h1.py`：48 个合约的 1 小时 K 线（`needed_ranges.txt` 里的月份），合成 `data/h1/`。和第十四轮仓库里的 `download_data.py` 相同。
- `download_bookdepth.py`：BTCUSDT、ETHUSDT 的订单簿深度快照（每天一个文件，大约 2,800 个、1.3 GB），合成 `bookdepth_daily.csv`。2026-01-14 起数据站把档位写成 −5.00 这样的小数，按数值读。
- `download_more.py`：BTCUSDT 现货的月度日 K 线、H.6 的数据下载包。
- `download_cm.py`：Coin Metrics 社区数据的 `csv/btc.csv`，只留价格。和第十六轮仓库里的 `download_data.py` 相同。
- `build_data.py`：合成 `funding_events`（用 `download_daily.py` 下载的 fundingRate 文件）、`btc_spot_daily`、`m2_monthly`。

2026-11-28 核对过：从原始文件重新合成的 `funding_events`、`btc_spot_daily`、`m2_monthly` 和这里的逐字节相同。

## 许可

- **Binance Vision**：按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供（署名、非商业、相同方式共享）。
  改动：把月度、日度文件合成一个文件，只留用到的列；订单簿只留每天每一档的合计；数值没有改过。这个仓库和币安没有关系，也没有得到币安的赞助、认可或合作。
- **美联储理事会**：理事会网站上的数据一般属于公有领域，使用时注明来源（Board of Governors of the Federal Reserve System）。H.6 的历史数据会修订。
- **Coin Metrics 社区数据**：[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（署名、非商业）。改动：只留了时间和价格两列。来源：Coin Metrics Community Data，<https://github.com/coinmetrics/data>。
- 由这些数据算出来的结果和报告（`results/`、`reports/`、`FAILURE_REPORT.md`）按 CC BY-NC-SA 4.0 提供，署名 Binance Vision；M4 同时注明美联储理事会，M4、CNY 同时署名 Coin Metrics。

## 几个数据上的情况

- 订单簿：BTCUSDT 有 4 天、ETHUSDT 有 3 天没有文件（2023-02-08、02-09、2026-10-08 等）；另有 16 个币-天的快照不到 1,000 个（最少的只有 2 个），回测里当作没有数据。
- 资金费的结算间隔有 8、4、2、1 小时；FS1 的门槛按每次结算的费率算，不换算。
- LUNAUSDT 合约 2022-05-12 之后没有价格，MATIC、FTM、EOS 后来也下架或停止交易；它们在币池里的季度照常参与回测。
