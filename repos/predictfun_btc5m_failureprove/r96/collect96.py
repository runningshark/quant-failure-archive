# -*- coding: utf-8 -*-
"""第九十五轮数据收集（只读）：每期结束前后的成交，带毫秒撮合时间（settlementId 是 UUIDv7，前 48 位是 Unix 毫秒）。
用法：KFILE=<放 API key 的文件> python collect95.py <markets.jsonl> <秒数预算>
每期写 data/late/<market_id>.json.gz：{"mid", "start", "f": [[撮合时间−T 的毫秒, executedAt−T 的毫秒, 吃单方向 1=Up 2=Down, "B"/"A", 价格, 份数], ...]}
"""
import os, sys, json, time, gzip, calendar, threading
from concurrent.futures import ThreadPoolExecutor
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.join(HERE, "data", "late")
K = open(os.environ["KFILE"]).read().strip(); B = "https://api.predict.fun/v1"
lock = threading.Lock(); last = [0.0]; GAP = 60.0 / float(os.environ.get("RPM", "1400"))
tl = threading.local()
def get(path, params=None):
    if not hasattr(tl, "s"):
        tl.s = requests.Session(); tl.s.headers.update({"x-api-key": K})
    for i in range(8):
        with lock:
            nxt = max(time.time(), last[0] + GAP); last[0] = nxt
        w = nxt - time.time()
        if w > 0: time.sleep(w)
        try:
            r = tl.s.get(B + path, params=params, timeout=40)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(2 + 2 * i); continue
            return r.json()
        except Exception:
            time.sleep(2 + 2 * i)
    return None
def iso_ms(s):
    return calendar.timegm(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")) * 1000 + (int(s[20:23]) if len(s) > 20 else 0)

def main(mfile, budget):
    M = [json.loads(l) for l in open(mfile)]
    M = [m for m in M if m.get("mid")]
    todo = [m for m in M if not os.path.exists(os.path.join(OUTD, "%d.json.gz" % m["mid"]))]
    t_end = time.time() + budget; cnt = [0, 0, 0]
    def one(m):
        if time.time() > t_end: return
        s = m["start"]; T = (s + 300) * 1000; rows = []; cur = None; seen = set()
        for _ in range(40):
            q = dict(first=150, marketId=m["mid"], executedAfter=(s + 250) * 1000, executedBefore=(s + 320) * 1000)
            if cur: q["after"] = cur
            d = get("/orders/matches", q)
            if d is None:
                with lock: cnt[2] += 1
                return                      # 失败就不写文件，下次重来
            x = d.get("data") or []
            for r in x:
                sid = (r.get("settlementId") or "").replace("-", "")
                k = (r.get("transactionHash"), r["taker"].get("hash"), r.get("amountFilled"), sid)
                if k in seen: continue
                seen.add(k)
                t = r["taker"]
                ums = int(sid[:12], 16) if len(sid) >= 12 and sid[12] == "7" else None
                rows.append([None if ums is None else ums - T, iso_ms(r["executedAt"]) - T, t["outcome"]["indexSet"],
                             "B" if t["quoteType"] == "Bid" else "A",
                             int(r.get("priceExecuted") or t["price"]) / 1e18, int(r.get("amountFilled") or t["amount"]) / 1e18])
            cur = d.get("cursor")
            if not x or not cur: break
            if time.time() > t_end + 60: return
        rows.sort(key=lambda r: (r[0] if r[0] is not None else r[1], r[1]))
        tmp = os.path.join(OUTD, "%d.json.gz.tmp" % m["mid"])
        with gzip.open(tmp, "wt") as f: json.dump(dict(mid=m["mid"], start=s, f=rows), f)
        os.replace(tmp, os.path.join(OUTD, "%d.json.gz" % m["mid"]))
        with lock: cnt[0] += 1; cnt[1] += len(rows)
    with ThreadPoolExecutor(int(os.environ.get("THREADS", "16"))) as ex: list(ex.map(one, todo))
    print("late: markets done", cnt[0], "rows", cnt[1], "failed", cnt[2], "remaining", len(todo) - cnt[0])

if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]))
