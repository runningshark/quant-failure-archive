# 数据

## 文件

- `btcusdt_4h.csv`：BTCUSDT 现货的 4 小时 K 线，2017-08-17 04:00 到 2026-10-31 20:00（UTC），共 20,177 根。
  - 由币安 Vision 的 1 小时 K 线月度文件合成：开盘取第一根，最高、最低取极值，收盘取最后一根，成交额相加。
  - 4 个小时都没有数据的有 17 根，都是交易所维护。
- `btc_spot_ohlcv.csv`：BTCUSDT 现货日线，自检时用来核对 4 小时 K 线。和第 118–119 条的仓库相同。

## 来源和许可

原始数据来自币安 Vision（https://data.binance.vision），按 CC BY-NC-SA 4.0 许可使用。这里的文件都由它算出来，同样按 CC BY-NC-SA 4.0 共享，署名 Binance。

## 重新生成

```bash
py download_data.py
```

1 小时 K 线下载到 `data/raw_1h/`（不进仓库），再合成 `btcusdt_4h.csv`。
