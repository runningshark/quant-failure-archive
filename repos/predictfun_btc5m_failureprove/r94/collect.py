# -*- coding: utf-8 -*-
"""第九十二轮数据收集（只读）：predict.fun BTC 5m 每期的市场信息和盘中成交。
用法：python collect.py markets|fills <秒数预算>
可中断续跑；数据写在 data/markets/markets.jsonl 和 data/fills/<market_id>.json.gz
"""
import os, sys, json, time, gzip, calendar, threading
from concurrent.futures import ThreadPoolExecutor
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data")
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
def key():
    for n in (".env", ".env.live"):
        p = os.path.join(ROOT, n)
        if os.path.exists(p):
            for l in open(p, encoding="utf-8-sig"):
                if l.strip().startswith("PREDICT_API_KEY="):
                    return l.split("=", 1)[1].strip().strip('"').strip("'")
K = (open(os.environ["KFILE"]).read().strip() if os.environ.get("KFILE") else key()); B = "https://api.predict.fun/v1"
T0 = calendar.timegm(tuple(int(x) for x in os.environ.get("T0", "2026,11,16").split(",")) + (0, 0, 0)); T1 = calendar.timegm(tuple(int(x) for x in os.environ.get("T1", "2026,11,30").split(",")) + (0, 0, 0))
SLOTS = list(range(T0, T1, 300))
lock = threading.Lock(); last = [0.0]; GAP = 60.0 / float(os.environ.get("RPM", "1400"))  # 全局限速 ~1250 次/分钟
tl = threading.local()
def get(path, params=None):
    if not hasattr(tl, "s"):
        tl.s = requests.Session(); tl.s.headers.update({"x-api-key": K})
    for i in range(6):
        with lock:
            nxt = max(time.time(), last[0] + GAP)
            last[0] = nxt
        w = nxt - time.time()
        if w > 0: time.sleep(w)
        try:
            r = tl.s.get(B + path, params=params, timeout=40)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(2 + 2 * i); continue
            return r.json()
        except Exception:
            time.sleep(2 + 2 * i)
    return {}
def iso_ms(s):
    return calendar.timegm(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")) * 1000 + int(s[20:23] or 0) if len(s) > 20 else calendar.timegm(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")) * 1000

def markets(budget):
    p = os.path.join(D, "markets", "markets.jsonl")
    done = set()
    if os.path.exists(p):
        for l in open(p):
            try: done.add(json.loads(l)["start"])
            except Exception: pass
    todo = [s for s in SLOTS if s not in done]
    t_end = time.time() + budget; out = []
    def one(s):
        if time.time() > t_end: return None
        c = get("/categories/btc-updown-5m-%d" % s).get("data") or {}
        ms = c.get("markets") or []
        if not ms: return dict(start=s, mid=None)
        m = ms[0]; v = m.get("variantData") or {}; r = m.get("resolution") or {}
        return dict(start=s, mid=m.get("id"), status=m.get("status"), res=r.get("name"), res_ix=r.get("indexSet"),
                    sp=v.get("startPrice"), ep=v.get("endPrice"), fee=m.get("feeRateBps"),
                    outcomes=[(o.get("indexSet"), o.get("name")) for o in m.get("outcomes") or []])
    with ThreadPoolExecutor(10) as ex:
        for r in ex.map(one, todo):
            if r: out.append(r)
    with open(p, "a") as f:
        for r in out: f.write(json.dumps(r) + "\n")
    print("markets: new", len(out), "total", len(done) + len(out), "of", len(SLOTS))

def fills(budget):
    M = [json.loads(l) for l in open(os.path.join(D, "markets", "markets.jsonl"))]
    M = [m for m in M if m.get("mid")]
    todo = [m for m in M if not os.path.exists(os.path.join(D, "fills", "%d.json.gz" % m["mid"]))]
    si, sn = (int(x) for x in os.environ.get("SHARD", "0/1").split("/"))
    todo = [m for m in todo if m["mid"] % sn == si]
    t_end = time.time() + budget; cnt = [0, 0]
    def one(m):
        if time.time() > t_end: return
        s = m["start"]; rows = []; cur = None; seen = set()
        for _ in range(60):
            q = dict(first=150, marketId=m["mid"], executedAfter=(s - 300) * 1000, executedBefore=(s + 300) * 1000)
            if cur: q["after"] = cur
            d = get("/orders/matches", q)
            x = d.get("data") or []
            for r in x:
                k = (r.get("transactionHash"), r["taker"].get("hash"), r.get("amountFilled"))
                if k in seen: continue
                seen.add(k)
                t = r["taker"]
                rows.append([iso_ms(r["executedAt"]) - s * 1000, t["outcome"]["indexSet"], "B" if t["quoteType"] == "Bid" else "A",
                             int(r.get("priceExecuted") or t["price"]) / 1e18, int(r.get("amountFilled") or t["amount"]) / 1e18])
            cur = d.get("cursor")
            if not x or not cur: break
            if time.time() > t_end + 45: return  # 超时太多就放弃这一期，下次重来
        else:
            pass
        rows.sort()
        tmp = os.path.join(D, "fills", "%d.json.gz.tmp" % m["mid"])
        with gzip.open(tmp, "wt") as f: json.dump(dict(mid=m["mid"], start=s, f=rows), f)
        os.replace(tmp, os.path.join(D, "fills", "%d.json.gz" % m["mid"]))
        with lock: cnt[0] += 1; cnt[1] += len(rows)
    with ThreadPoolExecutor(int(os.environ.get("THREADS", "10"))) as ex: list(ex.map(one, todo))
    print("fills: markets done this run", cnt[0], "rows", cnt[1], "remaining", len(todo) - cnt[0])

if __name__ == "__main__":
    {"markets": markets, "fills": fills}[sys.argv[1]](float(sys.argv[2]))
