# bitfinex_margin_positions_failureprove

**“跟着 Bitfinex 鲸鱼做”“空头堆满就会轧空”：用 Bitfinex 的 BTC 保证金多空仓位写成 3 条规则回测，全部失败。** 属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive)。

| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|
| 280 | BF1 | Bitfinex 的 BTC 保证金多头仓位比 30 天前多，就持有 BTC（跟着“Bitfinex 鲸鱼”） | 确认失败（方向相反） | 择时超额 −19.3%/年（t = −1.81）；训练段 / 验证段 t −1.43 / −1.11；平移检验 p = 0.94 | [详情](reports/280_BF1_bitfinex_longs_follow.md) |
| 281 | BF2 | Bitfinex 多头占多空合计的比例高于之前一年的中位数，就持有 BTC | 确认失败（没有择时超额） | 择时超额 −1.9%/年（t = −0.18）；训练段 / 验证段 t 0.03 / −0.41；平移检验 p = 0.47 | [详情](reports/281_BF2_bitfinex_long_share.md) |
| 282 | BF3 | Bitfinex 的 BTC 保证金空头仓位创一年新高，之后做多 BTC 30 天（等轧空） | 确认失败（只有 6 个事件，不比随手挑日子好） | 6 个事件，每笔净收益 +2.3%（t = 0.54）；随手挑日子 +6.7%，差 −4.2% | [详情](reports/282_BF3_bitfinex_shorts_squeeze.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；档案：[reports/](reports/)
- 测之前写下的规则和通过标准：[事先登记_第七十四轮.md](事先登记_第七十四轮.md)

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/runningshark/quant-failure-archive
cd quant-failure-archive && git sparse-checkout set repos/bitfinex_margin_positions_failureprove && cd repos/bitfinex_margin_positions_failureprove
pip install numpy pandas
py dl74.py   # 重新下载 Bitfinex 的仓位（约 1 小时，原始数据不随仓库转发）
py verify.py
```

不构成任何投资建议。
