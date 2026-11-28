"""第二十五轮 · 取数：第二十四轮 268 个事件，各下载触发前 2 天到后 7 天的币安 Vision 合约 metrics 日文件
（每 5 分钟一次的持仓量、多空人数比、大户持仓多空比、主动买卖量比），CC BY-NC-SA 4.0。"""
import concurrent.futures as cf, csv, io, os, sys, time, urllib.parse, urllib.request, zipfile
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "metrics")
BASE = "https://data.binance.vision/data/futures/um/daily/metrics/"
def get(url, tries=4):
    for k in range(tries):
        try:
            return urllib.request.urlopen(url, timeout=60).read()
        except Exception as e:
            if getattr(e, "code", None) == 404: return None
            time.sleep(1 + 2 * k)
    raise RuntimeError(url)
def one(item):
    sym, day = item
    p = os.path.join(OUT, sym, f"{day}.csv")
    if os.path.exists(p): return sym, day, "已有"
    raw = get(BASE + urllib.parse.quote(f"{sym}/{sym}-metrics-{day}.zip"))
    if raw is None: return sym, day, "没有"
    z = zipfile.ZipFile(io.BytesIO(raw)); txt = z.open(z.namelist()[0]).read().decode("utf-8")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(txt)
    return sym, day, "下载"
if __name__ == "__main__":
    ev = pd.read_csv(sys.argv[1], parse_dates=["t0"])
    items = sorted({(e.symbol, str((e.t0 + pd.Timedelta(days=k)).date())) for e in ev.itertuples() for k in range(-2, 8)})
    t0 = time.time(); stat = {}
    with cf.ThreadPoolExecutor(32) as ex:
        for sym, day, s in ex.map(one, items):
            stat[s] = stat.get(s, 0) + 1
    print("文件", len(items), stat, round(time.time() - t0), "秒")
