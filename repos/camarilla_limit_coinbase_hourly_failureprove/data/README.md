# 数据

| 文件 | 内容 | 来源和许可 |
|---|---|---|
| `h1/<合约>.csv.gz`、`universe.json`、`funding_daily.csv` | 48 个 U 本位永续合约的 1 小时 K 线、每季度的币池、按天的资金费。第六十轮只做 BTCUSDT、ETHUSDT，但引擎按合约编号取数据，所以整份都放着；和合集里以前的 1 小时研究是同一份 | Binance Vision，CC BY-NC-SA 4.0 |
| `spot1h_BTCUSDT.csv`、`spot1h_ETHUSDT.csv` | 币安现货小时线的开盘价、收盘价，2017-08 到 2026-10（`dl61.py`） | Binance Vision，CC BY-NC-SA 4.0 |
| （不在仓库里）`coinbase1h_BTCUSD.csv`、`coinbase1h_ETHUSD.csv` | Coinbase Exchange 的小时线，第六十一轮用 | Coinbase 公开接口；不转发，`py dl61.py` 重新下载 |

币安的数据按 Binance Vision 的条款使用：署名 Binance Vision、非商业、相同方式共享。这个仓库和币安没有关系，也没有得到币安的赞助或认可。
