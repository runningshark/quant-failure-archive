# -*- coding: utf-8 -*-
"""
第四轮要用的数据，全部来自 Deribit 的公开接口，不需要账号。每一步都可以中断后接着跑。用法：
    py download4.py base           # 交割价、永续合约小时线
    py download4.py trades [秒数]  # 每个周五 08:30–16:30 UTC 的期权成交里，下周五到期的那些
    py download4.py build          # 拼成 data/ 下的文件
"""
import csv
import datetime as dt
import gzip
import json
import os
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get("RAW4_DIR") or os.path.join(HERE, "raw4")
OUT = os.path.join(HERE, "data")
API, HIST = "https://www.deribit.com/api/v2/public/", "https://history.deribit.com/api/v2/public/"
UA = {"User-Agent": "Mozilla/5.0"}
FIRST, LAST = dt.date(2019, 7, 5), dt.date(2026, 11, 13)       # 第一个和最后一个进场的周五
MON = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
CURS = ("BTC", "ETH")
UTC = dt.timezone.utc


def get(url, tries=6):
    last = None
    for k in range(tries):
        try:
            resp = urllib.request.urlopen(urllib.request.Request(url, headers=dict(UA, **{"Accept-Encoding": "gzip"})), timeout=40)
            raw = resp.read()
            if resp.headers.get("Content-Encoding") == "gzip":      # 压缩传输，快很多
                raw = gzip.decompress(raw)
            r = json.loads(raw)
            if "result" in r:
                return r["result"]
            last = r.get("error")
        except Exception as e:          # noqa: BLE001
            last = e
        time.sleep(1.0 + 1.5 * k)
    raise RuntimeError("%s: %s" % (url[-90:], str(last)[:120]))


def ms(d, hh=0, mm=0):
    return int(dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=UTC).timestamp() * 1000)


def fridays():
    d = FIRST
    while d <= LAST:
        yield d
        d += dt.timedelta(days=7)


def code(d):
    return "%d%s%02d" % (d.day, MON[d.month - 1], d.year % 100)


def step_base(only_delivery=False):
    os.makedirs(OUT, exist_ok=True)
    for cur in CURS:
        rows, off = [], 0
        while True:
            r = get(API + "get_delivery_prices?index_name=%s_usd&offset=%d&count=1000" % (cur.lower(), off))
            rows += [(x["date"], x["delivery_price"]) for x in r["data"]]
            off += len(r["data"])                       # 接口每次最多给的条数可能比要的少
            if not r["data"] or off >= r["records_total"]:
                break
        with open(os.path.join(OUT, "delivery_%s.csv" % cur), "w") as f:
            f.write("date,price\n" + "".join("%s,%s\n" % x for x in sorted(set(rows))))
        if only_delivery:
            print(cur, "交割价 %d 天" % len(set(rows)))
            continue
        hrs, a = {}, ms(dt.date(2019, 6, 1))
        end = ms(LAST + dt.timedelta(days=13))
        while a < end:
            b = min(end, a + 150 * 86400000)
            r = get(API + "get_tradingview_chart_data?instrument_name=%s-PERPETUAL&start_timestamp=%d&end_timestamp=%d&resolution=60" % (cur, a, b))
            for t, o, c in zip(r.get("ticks", []), r.get("open", []), r.get("close", [])):
                hrs[t] = (o, c)
            a = b
        with gzip.open(os.path.join(OUT, "perp1h_%s.csv.gz" % cur), "wt") as f:
            f.write("time,open,close\n" + "".join("%s,%s,%s\n" % (dt.datetime.fromtimestamp(t / 1000, UTC).strftime("%Y-%m-%d %H:%M"), o, c) for t, (o, c) in sorted(hrs.items())))
        print(cur, "交割价 %d 天，小时线 %d 根" % (len(set(rows)), len(hrs)))


def step_trades(budget):
    d = os.path.join(RAW, "tr")
    os.makedirs(d, exist_ok=True)
    todo = [(c, f) for f in fridays() for c in CURS if not os.path.exists(os.path.join(d, "%s_%s.csv" % (c, f)))]
    t0, stop = time.time(), threading.Event()

    def one(x):
        """一个周五、一个币。中途超时就先存下进度（.part 和 .pos），下次接着翻页。"""
        cur, f = x
        if stop.is_set():
            return 0
        want = code(f + dt.timedelta(days=7))
        a, b = ms(f, 8, 30), ms(f, 16, 30)
        part, posf = os.path.join(d, "%s_%s.part" % (cur, f)), os.path.join(d, "%s_%s.pos" % (cur, f))
        seen, pages = set(), 0
        if os.path.exists(part) and os.path.exists(posf):
            seen = {line.split(",", 1)[0] for line in open(part)}
            a = int(open(posf).read().strip())
        elif os.path.exists(part):
            os.remove(part)
        while True:
            r = get(HIST + "get_last_trades_by_currency_and_time?currency=%s&kind=option&start_timestamp=%d&end_timestamp=%d&count=1000&sorting=asc" % (cur, a, b))
            pages += 1
            rows, fresh = [], 0
            for t in r["trades"]:
                p = t["instrument_name"].split("-")
                if len(p) == 4 and p[1] == want and str(t["trade_id"]) not in seen:
                    seen.add(str(t["trade_id"]))
                    rows.append((t["trade_id"], t["timestamp"], p[2], p[3], t["price"], t["index_price"], t["direction"], t["amount"], t.get("iv", "")))
                fresh += 1 if t["timestamp"] > a else 0
            with open(part, "a") as fh:
                fh.write("".join(",".join(str(v) for v in row) + "\n" for row in rows))
            if not r.get("has_more") or not r["trades"] or not fresh:
                break
            a = r["trades"][-1]["timestamp"]
            open(posf, "w").write(str(a))
            if time.time() - t0 > budget:
                stop.set()
                return pages
        tmp = os.path.join(d, "%s_%s.tmp" % (cur, f))
        with open(tmp, "w") as fh:
            for line in open(part):
                fh.write(line.split(",", 1)[1])
        os.replace(tmp, os.path.join(d, "%s_%s.csv" % (cur, f)))
        for fn in (part, posf):
            if os.path.exists(fn):
                os.remove(fn)
        if time.time() - t0 > budget:
            stop.set()
        return pages

    pages = bad = 0
    with ThreadPoolExecutor(int(os.environ.get("THREADS", "6"))) as p:
        for fu in as_completed([p.submit(one, x) for x in todo]):
            try:
                pages += fu.result()
            except Exception as e:      # noqa: BLE001
                bad += 1
                if bad <= 3:
                    print("  失败:", str(e)[:140])
    left = sum(1 for c, f in todo if not os.path.exists(os.path.join(d, "%s_%s.csv" % (c, f))))
    print("成交：这次请求 %d 次，失败 %d，还剩 %d 个周五·币，用时 %.0f 秒" % (pages, bad, left, time.time() - t0))


def step_build():
    d = os.path.join(RAW, "tr")
    for cur in CURS:
        n = k = 0
        with gzip.open(os.path.join(OUT, "trades_%s.csv.gz" % cur), "wt") as out:
            out.write("friday,time_ms,strike,type,price,index_price,direction,amount,iv\n")
            for f in fridays():
                fn = os.path.join(d, "%s_%s.csv" % (cur, f))
                if not os.path.exists(fn):
                    continue
                k += 1
                for line in open(fn):
                    out.write("%s,%s" % (f, line))
                    n += 1
        print(cur, "周五 %d 个，成交 %d 笔" % (k, n))


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    budget = float(sys.argv[2]) if len(sys.argv) > 2 else 130
    {"base": step_base, "delivery": lambda: step_base(True), "trades": lambda: step_trades(budget), "build": step_build}[step]()
