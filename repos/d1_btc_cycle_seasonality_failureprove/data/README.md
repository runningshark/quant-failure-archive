# data/ 里的数据

| 文件 | 内容 |
|---|---|
| `coinmetrics_btc_price.csv` | 比特币每天的美元参考价格（`PriceUSD`），2010-07-18 到 2026-05-23，每天一行，UTC 日期，没有缺的日子 |

## 来源和许可

- 来源：**Coin Metrics** 的社区数据（Community Data），取自它公开的数据仓库 <https://github.com/coinmetrics/data> 里的 `csv/btc.csv`，2026-11-27 取得（和合集第 49–53 条的仓库是同一份）。Coin Metrics 的网站：<https://coinmetrics.io>。
- 许可：**CC BY-NC 4.0**（署名、非商业使用），全文见 <https://creativecommons.org/licenses/by-nc/4.0/>。再使用这份数据的人同样要署名 Coin Metrics，并且只能用于非商业用途。
- 改动：原文件有 30 多列，这里只留下价格这一列和有价格的日子，数值按 10 位有效数字写出（`download_data.py` 用同样的写法重新下载，得到的是同一个文件）。
- 数据按原样提供，Coin Metrics 不提供任何保证。这个仓库和 Coin Metrics 没有关系，也没有得到它的认可。
- 由这份数据算出来的结果和报告（`results/`、`reports/`、`FAILURE_REPORT.md`）同样按 CC BY-NC 4.0 提供，署名 Coin Metrics。

那个数据仓库的最后一次更新是 2026-05-24，所以数据到 2026-05-23 为止。

`PriceUSD` 是 Coin Metrics 的参考价，不是某一家交易所的成交价；2013 年以前的价格来自更早的交易所（Mt.Gox 等），本身有噪声。和币安 BTCUSDT 的日收盘价相比（2017-08 到 2026-05），两者之差的中位数约 0.13%。
