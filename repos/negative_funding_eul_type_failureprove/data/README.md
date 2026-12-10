# 数据

| 文件 | 内容 | 来源和许可 |
|---|---|---|
| `funding/<合约>.csv` | 币安 U 本位 USDT 永续每次结算的资金费（923 个合约，含已下架的），2020-01 到 2026-10 | Binance Vision，CC BY-NC-SA 4.0 |
| `symbols_all.txt` | Binance Vision 上列出的全部 U 本位合约 | 同上 |
| （不在仓库里）`m1/*.npz` | 每次资金费 ≤ −0.5% 的结算前 1 天到后 4 天所在月份的 1 分钟线，约 670 MB | Binance Vision；`py dl67.py m1` 重新下载 |

币安的数据按 Binance Vision 的条款使用：署名 Binance Vision、非商业、相同方式共享。这个仓库和币安没有关系，也没有得到币安的赞助或认可。
