# data/ 里的数据

| 文件 | 内容 | 来源和许可 |
|---|---|---|
| `daily/perp_close.csv.gz` | 48 个币安 U 本位永续合约的日收盘价（UTC 0 点开盘的那根日线），2019-09-01 到 2026-10-31；列名是合约名，没有数据的是空的 | Binance Vision，CC BY-NC-SA 4.0 |
| `daily/spot_close.csv.gz` | 同样 48 列，是每个合约对应的现货的日收盘价（1000FLOKI、1000PEPE、1000SHIB 这三列是 FLOKI、PEPE、SHIB 现货，合约价格是它的 1000 倍） | Binance Vision，CC BY-NC-SA 4.0 |
| `daily/perp_flow.csv.gz` | 每个合约每天一行：`date`、`sym`、`close`（收盘价）、`qv`（成交额，USDT）、`n_trades`（成交笔数）、`taker_qv`（主动买入成交额，USDT）；成交额为 0 的日子不在里面 | Binance Vision，CC BY-NC-SA 4.0 |
| `daily/spot_map.json` | 每个合约对应哪个现货（`spot`），以及算基差时现货价格要乘的倍数（`mult`） | 本研究 |
| `funding_daily.csv` | 这 48 个合约每天的资金费（当天各次结算加总；正好 UTC 0 点结算的那一次算在前一天），2020-02-01 到 2026-10-31 | Binance Vision，CC BY-NC-SA 4.0 |
| `universe.json` | 每个季度第一天选出的 10 个合约（2020-04-01 到 2026-10-01，27 个季度），和以前各轮相同 | 本研究（由 Binance Vision 的数据算出） |
| `btc_spot_daily.csv` | BTCUSDT 现货的日收盘价，2017-08-17 到 2026-10-31（没有缺的日子） | Binance Vision，CC BY-NC-SA 4.0 |
| `btc_spot_1h.csv.gz` | BTCUSDT 现货的 1 小时 K 线：`t`（开盘时间，UTC 毫秒）、`o`（开盘价）、`c`（收盘价），2017-08-17 到 2026-10-31 | Binance Vision，CC BY-NC-SA 4.0 |
| `bvol_daily.csv` | BTC 期权隐含波动率指数 BVOL（BTCBVOLUSDT）每个 UTC 日的最后一个值，2023-06-20 到 2026-10-31 | Binance Vision，CC BY-NC-SA 4.0 |
| `macro_daily.csv` | `real10y`、`real5y`：美国财政部每日实际收益率曲线（Daily Treasury Par Real Yield Curve）的 10 年期、5 年期（%），2017-01-03 起；`broad_usd`：美联储理事会 H.10 的名义广义美元指数（JRXWTFB_N.B，1997 年 1 月 = 100），2016-06-01 起；到 2026-10-31 | 美国政府作品，公有领域；美元指数注明来源：Board of Governors of the Federal Reserve System |
| `fomc_dates.csv` | FOMC 例会的决议日（第二天），2017-02-01 到 2026-10-28，78 次；不含临时会议、书面表决、取消的会议 | 美联储理事会网站的会议日历和 2017–2020 年的历史页 |
| `dominance_daily.csv` | `btc_cap`：BTC 的流通市值（美元）；`total_cap`：当天所有有流通市值的资产的合计；`btc_share`：两者之比（保留 6 位小数）；`n_assets`：当天有市值的资产个数；2019-01-01 到 2026-05-23 | 由 Coin Metrics 社区数据算出，CC BY-NC 4.0 |

**不在这里的**：恐惧贪婪指数（`fng_daily.csv`，S1 用）。alternative.me 的条款要求注明来源，没有说可以转载，所以仓库里只放下载脚本：
`py download_data.py fng`，然后 `py build_data.py fng`。数据来源：[alternative.me Crypto Fear & Greed Index](https://alternative.me/crypto/fear-and-greed-index/)。

## 怎么重新下载、合成

- `download_daily.py`：48 个合约和现货的日 K 线、资金费（Binance Vision 的月度文件，缺的日子用日度文件补），合成 `perp_close`、`spot_close`、`funding_daily`；原始 zip 放在 `data/raw_daily/`。和第十四轮的仓库相同。
- `download_data.py`：BTC 现货日线和 1 小时 K 线、BVOL、财政部的实际收益率、H.10、FOMC 日历页面、恐惧贪婪指数，原始文件放在 `data/raw/`。
- `download_coinmetrics.py`：Coin Metrics 社区数据仓库（github.com/coinmetrics/data）里所有有 `CapMrktCurUSD` 这一列的资产（2026-11-27 下载时是 136 个），只留时间和市值两列。
- `build_data.py`：把上面的原始文件合成这个目录里的文件（`perp_flow`、`btc_spot_daily`、`btc_spot_1h`、`bvol_daily`、`macro_daily`、`fomc_dates`、`fng_daily`、`dominance_daily`）。

合成的规则：

- `perp_flow`：日 K 线的第 5、8、9、11 列（收盘价、成交额、成交笔数、主动买入成交额），月度文件优先，缺的日子用日度文件。和 `perp_close` 逐个比较过，收盘价完全一样。
- `btc_spot_1h`：2025 年起数据站的时间戳是微秒，换成毫秒。有 29 处缺口、一共缺 126 根（最长的是 2018-02-08 起 32 根，都在 2020 年以前），回测按时间戳找进出场的那两根，不跨缺口插值。
- `bvol_daily`：每天一个文件、每秒一个值，取当天最后一个。数据站上 2023-06-20 以前没有文件；之后缺 26 天（最长的是 2025-12-15 起两周多）。
- `macro_daily`：财政部每年一个 CSV（10 YR、5 YR 两列）；H.10 是美联储的数据下载包（SDMX XML），只取状态为 A 的观测（ND 是没有数据的日子，比如美国的节假日）。
- `fomc_dates`：会议日历页的“月份 + 日期”（像 `27-28`、`17-18*`），取最后一天作为决议日；历史页的“January 28-29 Meeting - 2020”同理。带 unscheduled、cancelled、conference call 字样的、书面表决（notation vote）都去掉。2020 年 3 月的例会取消了（换成了 3 月 3 日、15 日两次临时会议），所以 2020 年只有 7 次。
- `dominance_daily`：把每个资产每天的市值加起来（含稳定币；Coin Metrics 社区数据只有约 110 个资产，不是全市场），BTC 除以合计。

## 许可

- **Binance Vision**：按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供（署名、非商业、相同方式共享）。
  改动：把月度、日度文件合成一个文件，只留用到的列，BVOL 每天只留最后一个值；数值没有改过。这个仓库和币安没有关系，也没有得到币安的赞助、认可或合作。
- **Coin Metrics 社区数据**：[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（署名、非商业）。改动：每天把各资产的市值加总、算 BTC 的占比。来源：Coin Metrics Community Data，<https://github.com/coinmetrics/data>。
- **美国财政部**：美国政府作品，公有领域。**美联储理事会**：理事会网站上的数据一般属于公有领域，使用时注明来源。
- **alternative.me**：数据不在仓库里；报告里由它算出的统计注明了来源。
- 由这些数据算出来的结果和报告（`results/`、`reports/`、`FAILURE_REPORT.md`）按 CC BY-NC-SA 4.0 提供，署名 Binance Vision；D1 的部分同时署名 Coin Metrics，S1 的部分注明 alternative.me。

## 几个数据上的情况

- LUNAUSDT 合约 2022-05-12 之后没有价格（崩盘后停止交易），真实交易在最后一个有价格的收盘平仓；MATIC、FTM、EOS 后来也下架或停止交易，它们在币池里的季度照常参与回测。
- 主动买入占比 = `taker_qv / qv`，全部币-天的平均 0.487、中位数 0.488，最低 0.215、最高 0.704。
- 平均每笔成交额 = `qv / n_trades`。2020 年山寨合约成交笔数少，这个数容易翻倍（见登记第 8 节为什么 OF3 用标准差的写法）。
