# data/ 里的数据

| 文件 | 内容 |
|---|---|
| `coinmetrics_btc.csv` | 比特币的日数据，2009-01-03 到 2026-05-23（价格从 2010-07-18 起），每天一行，UTC 日期 |

## 来源和许可

- 来源：**Coin Metrics** 的社区数据（Community Data），取自它公开的数据仓库 <https://github.com/coinmetrics/data> 里的 `csv/btc.csv`，2026-11-27 取得。Coin Metrics 的网站：<https://coinmetrics.io>。
- 许可：**CC BY-NC 4.0**（署名、非商业使用），全文见 <https://creativecommons.org/licenses/by-nc/4.0/>。再使用这份数据的人同样要署名 Coin Metrics，并且只能用于非商业用途。
- 改动：原文件有 32 列，这里只留下了用到的 10 列，并去掉了最后一行（2026-05-24，那一天的指标还没有算出来）。数值没有改过。
- 数据按原样提供，Coin Metrics 不提供任何保证。这个仓库和 Coin Metrics 没有关系，也没有得到它的认可。

那个数据仓库的最后一次更新是 2026-05-24，所以数据到 2026-05-23 为止。`download_data.py` 可以重新下载，得到的是同一份。

## 各列

| 列 | 含义 | 用在哪条 |
|---|---|---|
| `PriceUSD` | 当天结束时（UTC）的美元参考价 | 全部 |
| `CapMVRVCur` | MVRV：市值 ÷ 已实现市值 | 49（O1） |
| `SplyExNtv` | 已识别的交易所地址上的 BTC 数量 | 50（O2） |
| `FlowInExNtv`、`FlowOutExNtv` | 当天流入、流出交易所的 BTC 数量 | 50（O2 的变体） |
| `SplyCur` | 流通量 | 50（O2 的变体） |
| `AdrActCnt` | 当天的活跃地址数 | 51（O3） |
| `TxCnt` | 当天的交易笔数 | 51（O3 的变体） |
| `HashRate` | 哈希率（由出块速度估算） | 52（O4） |
| `IssTotUSD` | 当天新发行的币的美元价值 | 53（O5） |

`PriceUSD` 是 Coin Metrics 的参考价，不是某一家交易所的成交价。和币安 BTCUSDT 的日收盘价相比（2017-08 到 2026-05），两者之差的中位数约 0.13%。
