# 数据

| 文件 | 内容 | 来源和许可 |
|---|---|---|
| `h1/<合约>.csv.gz`、`universe.json`、`funding_daily.csv` | 48 个 U 本位永续合约的 1 小时 K 线、每季度的币池、按天的资金费。第五十九轮只做 BTCUSDT、ETHUSDT，但引擎按合约编号取数据，所以整份都放着；和合集里以前的 1 小时研究是同一份 | Binance Vision，CC BY-NC-SA 4.0 |
| `spot_BTCUSDT.csv` | 币安现货 BTCUSDT 日线（第五十六轮） | Binance Vision，CC BY-NC-SA 4.0 |
| `coinmetrics_btc_price.csv` | BTC 每日价格 PriceUSD，2010-07-18 到 2026-05-23（第五十七、五十八轮；和合集第 96–98 条用的是同一份） | Coin Metrics 社区数据，CC BY-NC 4.0 |
| （不在仓库里）`coinbase_BTCUSD.csv` | Coinbase Exchange 的 BTC-USD 日线，第五十六轮用 | Coinbase 公开接口；不转发，`py dl56.py` 重新下载 |

币安的数据按 Binance Vision 的条款使用：署名 Binance Vision、非商业、相同方式共享。Coin Metrics 的数据按 CC BY-NC 4.0 使用：署名 Coin Metrics、非商业。这个仓库和它们没有关系，也没有得到它们的赞助或认可。
