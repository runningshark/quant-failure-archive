# data/ 里有什么、没有什么

## 有的

| 文件 | 内容 | 来源 |
|---|---|---|
| `ev_close.csv.gz`、`ev_qvol.csv.gz`、`ev_funding.csv.gz`、`ev_meta.csv` | 事件涉及的 296 个永续合约（含已下架的）的日线收盘价、成交额、每天的资金费率 | 币安合约的官方公开接口，个别已经查不到的合约用官方归档（`download_data.py`） |
| `close.csv.gz`、`qvol.csv.gz`、`funding_daily.csv.gz`、`perp_close.csv.gz`、`spot_meta.csv`、`spot2perp.json` | 对冲篮子用的现货面板（含已下架的币）和永续合约价格、资金费率，和合集第 14–24 条用的是同一份 | 币安官方归档 |
| `perp_list.csv`、`needed_perps.txt` | 币安全部 U 本位永续合约的名单；这次下载了哪些 | 币安官方归档和接口 |
| `announcements.csv` | 规则用到的 65 条币安公告的标题和发布时间（下架 39 条、观察标签 26 条） | 币安网站的公告接口 |

## 没有的

**`unlocks.json.gz` 和 `llama_price_check.csv`** 是 DefiLlama 的数据：375 个项目的代币解锁时间表，以及核对“项目 → 合约”对应关系用的历史价格。
DefiLlama 的使用条款不允许转载数据，所以这两个文件不在仓库里，下载它们的脚本也不在。

没有这两个文件时：

- `py verify.py` 照常复现 D1、M1（第 44、45 条）；U1、U2、U3（第 41–43 条）只打印归档时的数字，不重新计算。
- `py selftest.py` 只跑不需要解锁时间表的那几项。
- `results/` 里的数字和输出是带着这两个文件算出来的，可以对照。

如果你自己有 DefiLlama 的数据授权，把两个文件按下面的格式放进 `data/`，五条就都能重算。

### `unlocks.json.gz`

一个 JSON 数组，每个项目一个对象：

```
{
  "slug": "arbitrum-foundation",              项目在 DefiLlama 的标识
  "name": "...",
  "symbol": "ARB",                            代币代码（按 token_id 在 coins.llama.fi 查到的）
  "token_id": "arbitrum:0x912c...",           代币标识（链:合约地址，或 coingecko:标识）
  "categories": {"insiders": ["Team ..."], "privateSale": ["Investors"], "airdrop": [...], ...},
                                              每个类别下有哪些分配项；团队、顾问、投资人是 insiders 和 privateSale
  "series": {"Team ...": {"t0": 1679529600, "step": 86400, "u": [0, 0, ...]}, ...}
                                              每个分配项从 t0 起每天 0 点（UTC）为止累计解锁的数量
}
```

它是从 DefiLlama 每个项目的解锁数据里摘出来的：`documentedData.data` 里每个分配项的 `label` 和逐日的 `unlocked`，
加上 `categories`、`metadata.token` 和 `name`。

### `llama_price_check.csv`

列：`slug, perp, last_day, token_id, llama_price`。每个（项目, 合约）一行：`last_day` 是这个合约最后一根日线的日期，
`llama_price` 是 DefiLlama 在那根日线收盘时刻给这个代币的美元价格。`specs.py` 用它和合约的收盘价比，相差超过 30% 的对应关系作废。
