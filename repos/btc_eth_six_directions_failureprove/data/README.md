# 数据

| 文件 | 内容 | 来源和许可 |
|---|---|---|
| `h1/<合约>.csv.gz`、`universe.json`、`funding_daily.csv` | 48 个 U 本位永续合约的 1 小时 K 线、每季度的币池、按天的资金费。第五十轮只做 BTCUSDT、ETHUSDT，但引擎按合约编号取数据，所以整份都放着；和合集第 54–71、145–178 条是同一份 | Binance Vision，CC BY-NC-SA 4.0 |
| `m30_BTCUSDT.csv.gz`、`m30_ETHUSDT.csv.gz` | 永续合约的 30 分钟 K 线，2020-03 到 2026-10（`dl_m30.py`） | Binance Vision，CC BY-NC-SA 4.0 |
| `spot_BTCUSDT.csv`、`spot_ETHUSDT.csv`、`spot_PAXGUSDT.csv` | 现货日线（`dl_data.py`） | Binance Vision，CC BY-NC-SA 4.0 |
| `cm/ETHUSD_YYMMDD.csv` | ETH 币本位季度交割合约的日线，25 个合约（`dl_data.py`） | Binance Vision，CC BY-NC-SA 4.0 |
| `DTB3.csv` | 美国 3 个月国债利率 | FRED（美联储理事会 H.15，公共领域） |
| `release_dates.csv` | CPI、非农每一期数据的实际公布日（`dl_release.py` 从 ALFRED 的历史版本里查出来的日期） | 圣路易斯联储 ALFRED；这里只有日期 |
| （不在仓库里）`NASDAQCOM.csv` | 纳斯达克综合指数，第五十四轮用 | FRED；版权属于 Nasdaq，不转发，`py dl_data.py` 重新下载 |
| （不在仓库里）`deribit/` | Deribit 期权逐笔成交，第五十一轮用 | Deribit 公开接口；不转发。`../results/weeks51_*.csv` 是每周选中的行权价和算出来的收益 |

币安的数据按 Binance Vision 的条款使用：署名 Binance Vision、非商业、相同方式共享。这个仓库和币安没有关系，也没有得到币安的赞助或认可。
