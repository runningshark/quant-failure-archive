# 数据

| 文件 | 内容 | 来源和许可 |
|---|---|---|
| `h1/<合约>.csv.gz`、`universe.json`、`funding_daily.csv` | 48 个 U 本位永续合约的 1 小时 K 线、每季度的币池、按天的资金费（和合集里以前的 1 小时研究是同一份） | Binance Vision，CC BY-NC-SA 4.0 |
| （不在仓库里）`m1_BTCUSDT.npz`、`m1_ETHUSDT.npz` | BTC、ETH 永续的 1 分钟线（收盘价、成交额、主动买入成交额），第六十二轮用 | Binance Vision；太大，`py dl62.py` 重新下载 |
| `../results/weeks65_*.csv` | 每周一行：宽跨的收益、标的涨跌、一周隐含波动率、DVOL | 从 Deribit 公开接口的逐笔成交和 DVOL 算出来的派生表；原始数据不转发 |
| `../results/funding_daily66_*.csv` | 每天一行：币安、Deribit 永续当天的资金费合计 | 币安：Binance Vision；Deribit：公开接口，按天加总 |

币安的数据按 Binance Vision 的条款使用：署名 Binance Vision、非商业、相同方式共享。这个仓库和币安、Deribit 没有关系，也没有得到它们的赞助或认可。
