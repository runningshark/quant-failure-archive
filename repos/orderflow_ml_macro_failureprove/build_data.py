# -*- coding: utf-8 -*-
"""
把 data/raw*/ 里下载的原始文件合成第十五轮用的数据文件（data/ 下面）。用法：  py build_data.py [perp_flow btc_spot ... fng dominance]
  data/daily/perp_flow.csv.gz    48 个合约每天的收盘价、成交额、成交笔数、主动买入成交额（Binance Vision 日线；成交额为 0 的日子当作没有）
  data/btc_spot_daily.csv        BTC 现货日收盘价（Binance Vision，2017-08-17 起）
  data/btc_spot_1h.csv.gz        BTC 现货 1 小时 K 线的开盘时间（毫秒）、开盘价、收盘价（Binance Vision，2017-08-17 起）
  data/bvol_daily.csv            BTC 隐含波动率指数 BVOL 每天最后一个值（Binance Vision，2023-06-20 起）
  data/macro_daily.csv           10 年期、5 年期实际收益率（美国财政部）、名义广义美元指数（美联储理事会 H.10）
  data/fomc_dates.csv            FOMC 例会的决议日（美联储理事会网站；不含临时会议、书面表决、取消的会议）
  data/fng_daily.csv             恐惧贪婪指数（alternative.me；不进仓库，复现 S1 时自己下载）
  data/dominance_daily.csv       BTC 市值、Coin Metrics 社区数据里所有币的市值合计、BTC 占比、当天有市值的币数
"""
import csv
import datetime
import gzip
import io
import json
import os
import re
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
RAW = os.path.join(DATA, "raw")
RAWD = os.path.join(DATA, "raw_daily")


def iso(ms):
    return datetime.datetime.fromtimestamp(ms / 1000.0, datetime.timezone.utc).date().isoformat()


def zrows(path):
    z = zipfile.ZipFile(path)
    for line in z.read(z.namelist()[0]).decode().splitlines():
        p = line.strip().split(",")
        if p and p[0].strip().isdigit():
            yield p


def klines_dir(d):
    """一个合约（或现货）目录下所有月度、日度 1d 文件 → {日期: (收盘价字符串, 成交额, 成交笔数, 主动买入成交额)}，月度优先。"""
    out = {}
    if not os.path.isdir(d):
        return out
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".zip"):
            continue
        for p in zrows(os.path.join(d, fn)):
            t = int(p[0])
            if t > 10 ** 14:
                t //= 1000
            out.setdefault(iso(t), (p[4], float(p[7]), int(p[8]), float(p[10])))
    return out


def perp_flow():
    meta = json.load(open(os.path.join(DATA, "daily", "spot_map.json")))
    rows = []
    for p in sorted(meta["spot"]):
        m = klines_dir(os.path.join(RAWD, "futures", "um", "monthly", "klines", p, "1d"))
        dd = klines_dir(os.path.join(RAWD, "futures", "um", "daily", "klines", p, "1d"))
        for k, v in dd.items():
            m.setdefault(k, v)
        for d in sorted(m):
            if "2019-09-01" <= d <= "2026-10-31" and m[d][1] > 0:
                c, qv, n, tq = m[d]
                rows.append((d, p, "%.10g" % float(c), "%.10g" % qv, n, "%.10g" % tq))
    with gzip.open(os.path.join(DATA, "daily", "perp_flow.csv.gz"), "wt", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "sym", "close", "qv", "n_trades", "taker_qv"])
        w.writerows(rows)
    print("perp_flow:", len(rows), "行")


def btc_spot():
    m = klines_dir(os.path.join(RAW, "vision", "spot", "monthly", "klines", "BTCUSDT", "1d"))
    dd = klines_dir(os.path.join(RAWD, "spot", "daily", "klines", "BTCUSDT", "1d"))
    for k, v in dd.items():
        m.setdefault(k, v)
    ds = [d for d in sorted(m) if d <= "2026-10-31" and m[d][1] > 0]
    with open(os.path.join(DATA, "btc_spot_daily.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "close"])
        for d in ds:
            w.writerow([d, "%.10g" % float(m[d][0])])
    a = datetime.date.fromisoformat(ds[0])
    full = set((a + datetime.timedelta(days=i)).isoformat() for i in range((datetime.date.fromisoformat(ds[-1]) - a).days + 1))
    print("btc_spot:", ds[0], ds[-1], len(ds), "天，缺", sorted(full - set(ds))[:10])


def btc_spot_1h():
    d = os.path.join(RAW, "vision", "spot", "monthly", "klines", "BTCUSDT", "1h")
    out = {}
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".zip"):
            continue
        for p in zrows(os.path.join(d, fn)):
            t = int(p[0])
            if t > 10 ** 14:
                t //= 1000
            out.setdefault(t, (p[1], p[4]))
    ts = [t for t in sorted(out) if iso(t) <= "2026-10-31"]
    with gzip.open(os.path.join(DATA, "btc_spot_1h.csv.gz"), "wt", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["t", "o", "c"])
        for t in ts:
            w.writerow([t, out[t][0], out[t][1]])
    gaps = [(iso(a), (b - a) // 3600000 - 1) for a, b in zip(ts[:-1], ts[1:]) if b - a != 3600000]
    print("btc_spot_1h:", iso(ts[0]), iso(ts[-1]), len(ts), "根；缺口", len(gaps), "处，共缺", sum(g[1] for g in gaps), "根；最长的", sorted(gaps, key=lambda g: -g[1])[:5])


def bvol():
    d = os.path.join(RAW, "vision", "option", "daily", "BVOLIndex", "BTCBVOLUSDT")
    out = {}
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".zip"):
            continue
        last = None
        for p in zrows(os.path.join(d, fn)):
            t = int(p[0])
            if last is None or t >= last[0]:
                last = (t, p[4])
        if last is not None:
            out[iso(last[0])] = last[1]
    with open(os.path.join(DATA, "bvol_daily.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "bvol"])
        for k in sorted(out):
            if k <= "2026-10-31":
                w.writerow([k, out[k]])
    print("bvol:", min(out), max(out), len(out), "天")


def macro():
    real, real5 = {}, {}
    for y in range(2017, 2027):
        p = os.path.join(RAW, "treasury", "real_%d.csv" % y)
        rd = csv.reader(io.StringIO(open(p, encoding="utf-8-sig").read()))
        h = next(rd)
        j, j5 = h.index("10 YR"), h.index("5 YR")
        for r in rd:
            mm, dd, yy = r[0].split("/")
            k = "%s-%s-%s" % (yy, mm, dd)
            if len(r) > j and r[j].strip():
                real[k] = r[j].strip()
            if len(r) > j5 and r[j5].strip():
                real5[k] = r[j5].strip()
    z = zipfile.ZipFile(os.path.join(RAW, "fed", "H10.zip"))
    xml = z.read("H10_data.xml").decode("utf-8")
    i = xml.index('SERIES_NAME="JRXWTFB_N.B"')
    j = xml.index("</kf:Series>", i)
    usd = {}
    for st, v, t in re.findall(r'<frb:Obs OBS_STATUS="([^"]*)" OBS_VALUE="([^"]+)" TIME_PERIOD="(\d{4}-\d{2}-\d{2})"', xml[i:j]):
        if st == "A":
            usd[t] = v
    with open(os.path.join(DATA, "macro_daily.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "real10y", "real5y", "broad_usd"])
        for k in sorted(set(real) | set(real5) | set(usd)):
            if "2016-06-01" <= k <= "2026-10-31":
                w.writerow([k, real.get(k, ""), real5.get(k, ""), usd.get(k, "")])
    print("macro: 实际收益率", min(real), max(real), len(real), "天；美元指数", min(usd), max(usd), len(usd), "天")


MON = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august", "september",
                                    "october", "november", "december"], 1)}


def fomc():
    out = []
    s = open(os.path.join(RAW, "fed", "fomccalendars.htm"), encoding="utf-8", errors="replace").read()
    parts = re.split(r'<h4><a id="\d+">(\d{4}) FOMC Meetings</a></h4>', s)
    for k in range(1, len(parts), 2):
        y = int(parts[k])
        for mon, dd in re.findall(r'fomc-meeting__month[^>]*><strong>([^<]+)</strong>.*?fomc-meeting__date[^>]*>([^<]+)<', parts[k + 1], flags=re.S):
            dd = dd.strip()
            if not re.fullmatch(r"\d+-\d+\*?", dd):
                continue                       # 书面表决、临时会议等不算
            last_mon = mon.split("/")[-1].strip().lower()
            mm = [m for name, m in MON.items() if name.startswith(last_mon[:3])][0]
            day = int(dd.rstrip("*").split("-")[1])
            out.append(datetime.date(y, mm, day))
    for y in range(2017, 2021):
        s = open(os.path.join(RAW, "fed", "fomchistorical%d.htm" % y), encoding="utf-8", errors="replace").read()
        for head in re.findall(r'<h5 class="panel-heading[^"]*">([^<]+) Meeting - (\d{4})</h5>', s):
            txt, yy = head
            if "unscheduled" in txt.lower() or "cancel" in txt.lower() or "conference call" in txt.lower():
                continue
            m = re.fullmatch(r"([A-Za-z]+)(?:/([A-Za-z]+))?\s+(\d+)-(?:([A-Za-z]+)\s+)?(\d+)", txt.strip())
            if not m:
                continue
            mon = (m.group(4) or m.group(2) or m.group(1)).lower()
            mm = [v for name, v in MON.items() if name.startswith(mon[:3])][0]
            out.append(datetime.date(int(yy), mm, int(m.group(5))))
    out = sorted(set(d for d in out if datetime.date(2017, 1, 1) <= d <= datetime.date(2026, 10, 31)))
    with open(os.path.join(DATA, "fomc_dates.csv"), "w", newline="") as f:
        f.write("decision_date\n" + "\n".join(d.isoformat() for d in out) + "\n")
    print("fomc:", len(out), "次例会，", out[0], "到", out[-1])


def fng():
    j = json.load(open(os.path.join(RAW, "alternative_me", "fng.json")))
    rows = sorted((iso(int(r["timestamp"]) * 1000), int(r["value"])) for r in j["data"])
    with open(os.path.join(DATA, "fng_daily.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "fng"])
        w.writerows(r for r in rows if r[0] <= "2026-10-31")
    print("fng:", rows[0], rows[-1], len(rows), "天")


def dominance():
    d = os.path.join(RAW, "coinmetrics")
    tot, btc, cnt = {}, {}, {}
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".csv") or fn == "files.txt":
            continue
        a = fn[:-4]
        for r in csv.DictReader(open(os.path.join(d, fn))):
            v = float(r["CapMrktCurUSD"])
            if not (v > 0):
                continue
            t = r["time"][:10]
            tot[t] = tot.get(t, 0.0) + v
            cnt[t] = cnt.get(t, 0) + 1
            if a == "btc":
                btc[t] = v
    with open(os.path.join(DATA, "dominance_daily.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "btc_cap", "total_cap", "btc_share", "n_assets"])
        for t in sorted(btc):
            if "2019-01-01" <= t:
                w.writerow([t, "%.6g" % btc[t], "%.6g" % tot[t], "%.6f" % (btc[t] / tot[t]), cnt[t]])
    print("dominance:", min(btc), max(btc), "资产数", min(cnt.values()), "到", max(cnt.values()))


if __name__ == "__main__":
    import sys
    want = sys.argv[1:] or ["perp_flow", "btc_spot", "btc_spot_1h", "bvol", "macro", "fomc", "fng", "dominance"]
    for w in want:
        globals()[w]()
