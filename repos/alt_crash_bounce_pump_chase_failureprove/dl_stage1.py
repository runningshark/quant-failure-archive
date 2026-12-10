"""取数第一步（沿用第 124 条的脚本）：列出币安 Vision 上所有 U 本位永续（USDT 结算），下载日线月度文件。
数据来自 data.binance.vision（CC BY-NC-SA 4.0）。压缩包只在内存里解析，不落盘。"""
import concurrent.futures as cf, csv, io, os, sys, time, urllib.parse, urllib.request, zipfile
import xml.etree.ElementTree as ET
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
BASE = "https://data.binance.vision/"
NS = {"s": "http://s3.amazonaws.com/doc/2006-03-01/"}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "d1")

def get(url, tries=4):
    for k in range(tries):
        try:
            return urllib.request.urlopen(url, timeout=60).read()
        except Exception as e:
            if getattr(e, "code", None) == 404: return None
            time.sleep(1 + 2 * k)
    raise RuntimeError(url)

def s3_list(prefix):
    prefixes, keys, marker = [], [], ""
    while True:
        url = f"{S3}?delimiter=/&prefix={urllib.parse.quote(prefix)}" + (f"&marker={urllib.parse.quote(marker)}" if marker else "")
        root = ET.fromstring(get(url))
        ps = [p.find("s:Prefix", NS).text for p in root.findall("s:CommonPrefixes", NS)]
        ks = [k.find("s:Key", NS).text for k in root.findall("s:Contents", NS)]
        prefixes += ps; keys += ks
        if root.find("s:IsTruncated", NS).text != "true": break
        nm = root.find("s:NextMarker", NS)
        marker = nm.text if nm is not None else (ks[-1] if ks else ps[-1])
    return prefixes, keys

def parse(raw):
    z = zipfile.ZipFile(io.BytesIO(raw))
    rows = []
    for name in z.namelist():
        for r in csv.reader(io.TextIOWrapper(z.open(name), encoding="utf-8")):
            if not r or not r[0].strip().isdigit(): continue
            rows.append(r[:11])
    return rows

def one(sym):
    _, keys = s3_list(f"data/futures/um/monthly/klines/{sym}/1d/")
    zips = sorted(k for k in keys if k.endswith(".zip"))
    rows = []
    for k in zips:
        raw = get(BASE + urllib.parse.quote(k))
        if raw: rows += parse(raw)
    rows.sort(key=lambda r: int(r[0]))
    with open(os.path.join(OUT, sym + ".csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["open_time", "open", "high", "low", "close", "volume", "close_time", "qvol", "trades", "taker_buy_vol", "taker_buy_qvol"])
        w.writerows(rows)
    return sym, len(zips), len(rows)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    ps, _ = s3_list("data/futures/um/monthly/klines/")
    syms = sorted(p.rstrip("/").split("/")[-1] for p in ps)
    perps = [s for s in syms if s.endswith("USDT") and "_" not in s]
    if "--missing" in sys.argv: perps = [s for s in perps if not os.path.exists(os.path.join(OUT, s + ".csv"))]
    with open(os.path.join(os.path.dirname(OUT), "symbols_all.txt"), "w") as f: f.write("\n".join(syms) + "\n")
    print("前缀", len(syms), "USDT 永续", len(perps), flush=True)
    t0 = time.time(); done = 0; files = 0
    with cf.ThreadPoolExecutor(32) as ex:
        for sym, nz, nr in ex.map(one, perps):
            done += 1; files += nz
            if done % 100 == 0: print(done, files, round(time.time() - t0), flush=True)
    print("完成", done, "个合约", files, "个月度文件", round(time.time() - t0), "秒", flush=True)
