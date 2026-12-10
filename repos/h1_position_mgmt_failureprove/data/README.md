# data/ 里的数据

| 文件 | 内容 |
|---|---|
| `h1/<合约>.csv.gz` | 币安 U 本位永续合约的 1 小时 K 线，48 个合约。列：`t`（开盘时间，UTC 毫秒）、`o`、`h`、`l`、`c`（开高低收）、`qv`（成交额，USDT；这一轮没有用到） |
| `needed_ranges.txt` | 每个合约下载了哪些月份：它在币池里的季度，加上前一个月（给指标预热）和后一个月（给季度末开的单走完） |
| `universe.json` | 每个季度第一天选出的 10 个合约（2020-04-01 到 2026-10-01，27 个季度） |
| `funding_daily.csv` | 这 48 个合约每天的资金费（当天各次结算加总，2020-02-01 到 2026-11-25） |

## 来源和许可

- **K 线**：币安官方数据站 **Binance Vision**（<https://data.binance.vision>）的月度文件
  `data/futures/um/monthly/klines/<合约>/1h/`，2026-11-27 下载。`download_data.py` 可以重新下载并合成同样的文件。
  和第十轮到第十二轮（合集第 54–71 条，仓库 [h1_price_action_failureprove](https://github.com/runningshark/h1_price_action_failureprove)、[h1_levels_divergence_failureprove](https://github.com/runningshark/h1_levels_divergence_failureprove)、[h1_patterns_chan_failureprove](https://github.com/runningshark/h1_patterns_chan_failureprove)）是同一份数据。
- **币池和资金费**：来自第一轮的数据（合集第 14–24 条的仓库 [factor_study_failureprove](https://github.com/runningshark/factor_study_failureprove)），
  原始来源同样是币安官方数据站和币安合约的公开接口。币池按第一轮的现货日成交额选：每个季度第一天，现货有连续 90 天以上的价格、永续合约已经上线至少 30 天，
  按此前 30 天现货日成交额的中位数排前 10（不含稳定币）。
- **许可**：Binance Vision Dataset Terms（1.0 版，2026-08-26，<https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf>）规定，
  数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)（署名、非商业、相同方式共享）提供。
  **这个目录里的数据，以及这个仓库里由它算出来的结果和报告（`results/`、`reports/`、`FAILURE_REPORT.md`），按 CC BY-NC-SA 4.0 提供，署名 Binance Vision。**
  再使用的人同样要署名、只能用于非商业用途，并沿用同一许可。
- **改动**：把每个合约的月度文件合成一个文件，只留下上面 6 列；数值没有改过。
- 这个仓库和币安没有关系，也没有得到币安的赞助、认可或合作。数据按原样提供，币安不提供任何保证。

## 几个数据上的情况

- 48 个合约里，LUNAUSDT 在 2022 年 5 月崩盘后下架（2022-06、2022-07 的文件不存在），MATICUSDT、FTMUSDT、EOSUSDT 后来也下架或停止交易；它们在币池里的季度照常参与回测。
- FLOKI、PEPE、SHIB 的合约是 1000FLOKIUSDT、1000PEPEUSDT、1000SHIBUSDT（价格是 1000 倍，收益一样）。
- 同一个合约的数据有超过 24 小时的断档时（不在币池里的那些季度没有下载，SANDUSDT 和 LUNAUSDT 另有几天缺数据），回测把它当成两段，指标从头算。
