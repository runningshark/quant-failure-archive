# data/ 里的数据

| 文件 | 内容 | 来源和许可 |
|---|---|---|
| `fed_liquidity_weekly.csv` | 每周三：`total_assets`（总资产，扣除合并抵消后，H.4.1 的 `RESPPMA_N.WW`）、`tga`（财政部一般账户，`RESPPLLDT_N.WW`）、`rrp`（逆回购合计，含外国官方账户，`RESPPLLR_N.WW`），百万美元，2002-12-18 到 2026-11-25 | 美联储理事会 H.4.1，公有领域；注明来源：Board of Governors of the Federal Reserve System |
| `cm_fees.csv` | 每天 BTC、ETH 的手续费（`FeeTotNtv`，币的个数）和价格（`PriceUSD`），到 2026-05-23 | Coin Metrics 社区数据，CC BY-NC 4.0 |
| `ssr_daily.csv` | 每天 BTC、USDT、USDC 的流通市值（`CapMrktCurUSD`，美元），2014-10-06 到 2026-05-23（USDC 从 2018-09-28 起） | Coin Metrics 社区数据，CC BY-NC 4.0 |
| `usdt_dominance.csv` | 每天 USDT 的流通市值和全部资产的市值合计（`total_cap`：Coin Metrics 社区数据里当天所有有市值的资产加起来，含稳定币，70 到 119 个），2019-01-01 到 2026-05-23 | 由 Coin Metrics 社区数据算出，CC BY-NC 4.0 |
| `coinmetrics_btc_price.csv` | BTC 每日价格（`PriceUSD`），2010-07-18 到 2026-05-23（和第十六、十八轮的仓库相同） | Coin Metrics 社区数据，CC BY-NC 4.0 |
| `daily/perp_close.csv.gz` | 48 个币安 U 本位永续合约的日收盘价，2019-09-01 到 2026-10-31（这一轮只用 BTCUSDT、ETHUSDT） | Binance Vision，CC BY-NC-SA 4.0 |
| `funding_daily.csv` | 这 48 个合约每天的资金费，2020-02-01 到 2026-10-31 | Binance Vision，CC BY-NC-SA 4.0 |
| `universe.json` | 每个季度第一天选出的 10 个合约，和以前各轮相同 | 本研究（由 Binance Vision 的数据算出） |

## 怎么重新下载、合成

- `download_more.py`：H.4.1 的数据下载包；Coin Metrics 的 `btc.csv`、`eth.csv`、`usdt.csv`、`usdc.csv`。
- `build_data.py`：合成 `fed_liquidity_weekly`、`cm_fees`、`ssr_daily`、`usdt_dominance`。`usdt_dominance` 的分母来自第十五轮仓库（orderflow_ml_macro_failureprove）的 `data/dominance_daily.csv`，要先把它放到 `data/raw/coinmetrics/`。
- `download_cm.py`：Coin Metrics 的 BTC 价格（和第十六轮仓库相同）。
- `download_daily.py`：48 个合约的日 K 线和资金费（和第十四、十五、十七轮仓库相同）。

2026-11-28 核对过：从原始文件重新合成的四个文件和这里的逐字节相同；重新下载的 Coin Metrics `usdt.csv`、`usdc.csv` 里的市值和第十五轮下载的那一份逐个相同。

## 许可

- **美联储理事会**：理事会网站上的数据一般属于公有领域，使用时注明来源（Board of Governors of the Federal Reserve System）。
- **Coin Metrics 社区数据**：[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（署名、非商业）。改动：只留了用到的列；`usdt_dominance` 的分母是把每天所有资产的市值加起来。来源：Coin Metrics Community Data，<https://github.com/coinmetrics/data>。
- **Binance Vision**：按 [Binance Vision Dataset Terms](https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf)，数据按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供（署名、非商业、相同方式共享）。改动：把月度、日度文件合成一个文件，只留用到的列；数值没有改过。
- 由这些数据算出来的结果和报告（`results/`、`reports/`、`FAILURE_REPORT.md`）按 CC BY-NC-SA 4.0 提供，署名 Binance Vision 和 Coin Metrics；NL1 同时注明美联储理事会。这个仓库和这些机构都没有关系，也没有得到它们的赞助或认可。

## 几个数据上的情况

- 逆回购用的是 H.4.1 的合计（含外国官方账户），不是纽约联储每天公布的隔夜逆回购工具。H.4.1 的历史数据很少修订。
- 全部资产市值合计里的资产个数会变（2019-01-01 是 72 个，2026-05-23 是 107 个，期间最少 70 个、最多 119 个），新资产加进来时 USDT 市占率会跳一下。
- 手续费（美元）= `FeeTotNtv × PriceUSD`，两个都有的日子才有。
