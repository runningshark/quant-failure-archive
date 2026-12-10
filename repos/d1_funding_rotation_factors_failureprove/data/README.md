# data/ 里的数据

| 文件 | 内容 |
|---|---|
| `daily/perp_close.csv.gz` | 48 个币安 U 本位永续合约的日收盘价（UTC 0 点开盘的那根日线），2019-09-01 到 2026-10-31；列名是合约名，没有数据的是空的 |
| `daily/spot_close.csv.gz` | 同样 48 列，是每个合约对应的现货的日收盘价。1000FLOKIUSDT、1000PEPEUSDT、1000SHIBUSDT 这三列是 FLOKI、PEPE、SHIB 现货的价格（合约价格是它的 1000 倍） |
| `daily/spot_map.json` | 每个合约对应哪个现货（`spot`），以及算基差时现货价格要乘的倍数（`mult`，上面三个是 1000，其余是 1） |
| `funding_daily.csv` | 这 48 个合约每天的资金费（当天各次结算加总；正好 UTC 0 点结算的那一次算在前一天），2020-02-01 到 2026-10-31；没有结算的是空的 |
| `h1/<合约>.csv.gz` | 1 小时 K 线（只有 H3 用）。列：`t`（开盘时间，UTC 毫秒）、`o`、`h`、`l`、`c`（开高低收）、`qv`（成交额，USDT；这一轮没有用到） |
| `needed_ranges.txt` | 1 小时 K 线下载了哪些月份：每个合约在币池里的季度，加上前一个月和后一个月 |
| `universe.json` | 每个季度第一天选出的 10 个合约（2020-04-01 到 2026-10-01，27 个季度） |

## 来源和许可

- **日线**：币安官方数据站 **Binance Vision**（<https://data.binance.vision>）的月度文件
  `data/futures/um/monthly/klines/<合约>/1d/` 和 `data/spot/monthly/klines/<现货>/1d/`，2026-11-27 下载，`download_daily.py` 可以重新下载并合成同样的文件。
  和第一轮一样，成交额为 0 的日子当作没有数据。
  - 事先登记的那一次分析，程序读的是第一轮的日线快照（截至 2026-11-25，从币安的公开行情接口下载：现货是 data-api.binance.vision，合约是 fapi.binance.com；见合集第 14–24 条的仓库
    [factor_study_failureprove](https://github.com/runningshark/factor_study_failureprove)）。登记里写的是“Binance Vision”，不准确。
  - 公开之前，用 Binance Vision 的文件重新合成了这两个文件，和快照逐个比较：现货的 101,859 个数全部相同；合约的 95,184 个数里，
    除了快照里 BTC、ETH、BCH 在 2020 年以前的 163 个（Binance Vision 的合约日线从 2020 年 1 月开始）和 LUNAUSDT 2022-09 以后的 1,513 个（快照里拼上了新 LUNA，这一轮用不到），其余全部相同。
    Binance Vision 的月度文件里，不少币缺 2022-02-26 到 02-28、2022-04-01 到 04-02 这 5 天，用日度文件补上以后和快照一样。
- **资金费**：Binance Vision 的月度文件 `data/futures/um/monthly/fundingRate/<合约>/`（到 2026-10），`download_daily.py` 一起合成。
  分析时用的是第一轮的日资金费（那一次最后大约 45 天的结算是用币安合约的公开接口补的）；逐个比较 96,311 个数，除了 LUNAUSDT 2022-05-28 以后的 1,514 个（快照里是新 LUNA）
  和 2026-10-31 的 43 个，其余全部相同。2026-10-31 这一天，快照里包含 2026-11-01 00:00 UTC 那一次结算（按规则算在前一天），数据站的 11 月文件还没有出来，所以这里的文件不含这一次。
- **用哪一份算的**：仓库里的数据全部来自 Binance Vision，`results/expected.json` 就是用它算的。和用快照算的相比，6 条的判定、各项标准、报告里写到的每一个数字都一样（差别都在报告的小数位以后）。
- **1 小时 K 线**：Binance Vision 的月度文件 `data/futures/um/monthly/klines/<合约>/1h/`，`download_data.py` 可以重新下载。和第十轮到第十三轮（合集第 54–77 条）是同一份数据。
  月度文件同样缺上面那 5 天：在币池里的有 SOL、SAND、LUNA 缺 2022-02-26 到 02-28，SOL、SAND、LUNA、XRP、FTM 缺 2022-04-01 到 04-02，回测把断档前后当成两段（第十轮到第十三轮的说明里只写了 SAND 和 LUNA）。
- **币池**：来自第一轮的数据。每个季度第一天，现货有连续 90 天以上的价格、永续合约已经上线至少 30 天，按此前 30 天现货日成交额的中位数排前 10（不含稳定币）。
- **许可**：Binance Vision Dataset Terms（1.0 版，2026-08-26，<https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf>）规定，
  数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)（署名、非商业、相同方式共享）提供。
  **这个目录里的数据，以及这个仓库里由它算出来的结果和报告（`results/`、`reports/`、`FAILURE_REPORT.md`），按 CC BY-NC-SA 4.0 提供，署名 Binance Vision。**
  再使用的人同样要署名、只能用于非商业用途，并沿用同一许可。
- **改动**：把每个合约的月度文件（和补缺的日度文件）合成一个文件，日线只留收盘价，资金费按天加总；数值没有改过。
- 这个仓库和币安没有关系，也没有得到币安的赞助、认可或合作。数据按原样提供，币安不提供任何保证。

## 几个数据上的情况

- LUNAUSDT 合约在 2022 年 5 月崩盘后停止交易，日线的最后一个收盘价是 2022-05-12（0.008）；之后的新 LUNA 是另一个合约（LUNA2USDT），这里没有用。
  现货 LUNAUSDT 从 2022-05-31 起是新 LUNA 的交易对，那时 LUNA 已经不在币池里（只有 2022 年前两个季度在），用不到。
- MATICUSDT、FTMUSDT、EOSUSDT 后来也下架或停止交易；它们在币池里的季度照常参与回测。
- FLOKI、PEPE、SHIB 的合约是 1000FLOKIUSDT、1000PEPEUSDT、1000SHIBUSDT（价格是 1000 倍，收益一样）；1000SATSUSDT 对应的现货本身就叫 1000SATSUSDT。
- 1 小时 K 线里同一个合约有超过 24 小时的断档时（不在币池里的那些季度没有下载），回测把它当成两段。
