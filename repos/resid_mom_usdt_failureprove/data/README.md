# data/ 里的数据

| 文件 | 内容 | 来源和许可 |
|---|---|---|
| `daily/perp_close.csv.gz` | 48 个币安 U 本位永续合约的日收盘价（UTC 0 点开盘的那根日线），2019-09-01 到 2026-10-31；列名是合约名，没有数据的是空的 | Binance Vision，CC BY-NC-SA 4.0 |
| `daily/perp_flow.csv.gz` | 每个合约每天一行：`date`、`sym`、`close`（收盘价）、`qv`（成交额，USDT）、`n_trades`（成交笔数）、`taker_qv`（主动买入成交额，USDT）；成交额为 0 的日子不在里面。这一轮只用 `qv` | Binance Vision，CC BY-NC-SA 4.0 |
| `daily/spot_flow.csv.gz` | 每个合约对应的现货每天一行：`date`、`sym`（合约名）、`spot_qv`（现货成交额，USDT）、`spot_n_trades`、`spot_taker_qv`；成交额为 0 的日子不在里面。这一轮只用 `spot_qv` | Binance Vision，CC BY-NC-SA 4.0 |
| `daily/spot_map.json` | 每个合约对应哪个现货（`spot`），以及现货价格要乘的倍数（`mult`；1000FLOKI、1000PEPE、1000SHIB 的合约对应 FLOKI、PEPE、SHIB 的现货）。成交额都是 USDT，不用换算 | 本研究 |
| `funding_daily.csv` | 这 48 个合约每天的资金费（当天各次结算加总；正好 UTC 0 点结算的那一次算在前一天），2020-02-01 到 2026-10-31 | Binance Vision，CC BY-NC-SA 4.0 |
| `universe.json` | 每个季度第一天选出的 10 个合约（2020-04-01 到 2026-10-01，27 个季度），和以前各轮相同 | 本研究（由 Binance Vision 的数据算出） |
| `coinmetrics_stable.csv` | `time`、`usdt_SplyCur`：USDT 每天结束时的流通量（各条链合计），2014-10-06 到 2026-05-23 | Coin Metrics 社区数据，CC BY-NC 4.0 |

## 怎么重新下载、合成

- `download_daily.py`：48 个合约和现货的日 K 线、资金费（Binance Vision 的月度文件，缺的日子用日度文件补），合成 `perp_close`、`funding_daily`（还会合成一个 `spot_close`，这一轮没有用）；原始 zip 放在 `data/raw_daily/`。和第十四、十五轮的仓库相同。
- `build_data.py`：从 `data/raw_daily/` 里的日 K 线合成 `perp_flow`、`spot_flow`。规则：日 K 线的第 5、8、9、11 列（收盘价、成交额、成交笔数、主动买入成交额），月度文件优先，缺的日子用日度文件。
- `download_coinmetrics.py`：Coin Metrics 社区数据仓库（github.com/coinmetrics/data）的 `csv/usdt.csv`，只留 `time` 和 `SplyCur` 两列。这个数据仓库 2026-05-24 之后没有再更新。

2026-11-28 核对过：用第十五轮下载的原始 zip 重新合成的 `perp_flow`、`spot_flow` 和这里的内容完全一样；重新下载的 `coinmetrics_stable.csv` 和这里的逐字节相同。

## 许可

- **Binance Vision**：按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供（署名、非商业、相同方式共享）。
  改动：把月度、日度文件合成一个文件，只留用到的列；数值没有改过。这个仓库和币安没有关系，也没有得到币安的赞助、认可或合作。
- **Coin Metrics 社区数据**：[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（署名、非商业）。改动：只留了时间和 USDT 流通量两列，列名改成 `usdt_SplyCur`。来源：Coin Metrics Community Data，<https://github.com/coinmetrics/data>。这个仓库和 Coin Metrics 没有关系。
- 由这些数据算出来的结果和报告（`results/`、`reports/`、`FAILURE_REPORT.md`）按 CC BY-NC-SA 4.0 提供，署名 Binance Vision；E1 的部分同时署名 Coin Metrics。

## 几个数据上的情况

- LUNAUSDT 合约 2022-05-12 之后没有价格（崩盘后停止交易），真实交易在最后一个有价格的收盘平仓；MATIC、FTM、EOS 后来也下架或停止交易，它们在币池里的季度照常参与回测。
- 48 个合约的日收盘价在各自有数据的那一段里没有缺的日子（2026-11-28 核对过）。
- 现货成交额占比 = `spot_qv ÷ (spot_qv + qv)`，币池里的币-天的中位数只有 0.18（合约的成交额大得多）。
- USDT 流通量的日变化大多是一次几亿到几十亿的跳动，增发在一天里的什么时候发生不知道，所以 E1 用的是前一天结束时的数。
