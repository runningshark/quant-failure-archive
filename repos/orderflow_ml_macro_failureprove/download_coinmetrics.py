# -*- coding: utf-8 -*-
"""
从 Coin Metrics 社区数据（github.com/coinmetrics/data，CC BY-NC 4.0）下载每个资产的流通市值，给 D1（BTC 市占率）用。
用法：  py download_coinmetrics.py      然后  py build_data.py dominance

1. 列出仓库 csv/ 目录下的所有文件（GitHub 的 git trees 接口；不行的话用 git ls-tree，需要装了 git）。
2. 读每个文件的前 4 KB，找出表头里有 CapMrktCurUSD 的（2026-11-27 下载时是 136 个）。
3. 下载这些文件，只留 time 和 CapMrktCurUSD 两列，放在 data/raw/coinmetrics/<资产>.csv（不进仓库）。
这个数据仓库 2026-05-24 之后没有再更新，所以数据到 2026-05-23。可以中断后重跑，下好的会跳过。
"""
import csv
import io
import json
import os
import subprocess
import tempfile
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "raw", "coinmetrics")
RAW = "https://raw.githubusercontent.com/coinmetrics/data/master/"
UA = {"User-Agent": "Mozilla/5.0"}
_lock = threading.Lock()
_next = [0.0]


def polite(gap=0.1):
    with _lock:
        now = time.time()
        w = _next[0] - now
        _next[0] = max(now, _next[0]) + gap
    if w > 0:
        time.sleep(w)


def get(url, rng=None, tries=4):
    err = None
    for k in range(tries):
        polite()
        try:
            h = dict(UA)
            if rng:
                h["Range"] = rng
            return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60).read()
        except Exception as e:
            err = e
            time.sleep(1 + 2 * k)
    raise err


def list_files():
    try:
        j = json.loads(get("https://api.github.com/repos/coinmetrics/data/git/trees/master?recursive=1"))
        return sorted(t["path"] for t in j["tree"] if t["path"].startswith("csv/") and t["path"].endswith(".csv"))
    except Exception:
        d = tempfile.mkdtemp()
        subprocess.run(["git", "clone", "--quiet", "--depth", "1", "--filter=blob:none", "--no-checkout", "https://github.com/coinmetrics/data", d], check=True)
        out = subprocess.run(["git", "-C", d, "ls-tree", "-r", "--name-only", "HEAD", "csv/"], check=True, capture_output=True, text=True).stdout
        return sorted(l for l in out.split() if l.endswith(".csv"))


def main():
    os.makedirs(OUT, exist_ok=True)
    files = list_files()

    def head(f):
        b = get(RAW + f, "bytes=0-4095")
        return f, b.split(b"\n", 1)[0].decode("utf-8", "replace").strip().split(",")
    with ThreadPoolExecutor(8) as ex:
        have = sorted(f for f, cols in ex.map(head, files) if "CapMrktCurUSD" in cols)
    print("仓库里 %d 个文件，有 CapMrktCurUSD 的 %d 个" % (len(files), len(have)), flush=True)

    def full(f):
        p = os.path.join(OUT, os.path.basename(f))
        if os.path.exists(p):
            return "skip"
        rd = csv.reader(io.StringIO(get(RAW + f).decode("utf-8", "replace")))
        h = next(rd)
        it, ic = h.index("time"), h.index("CapMrktCurUSD")
        with open(p + ".part", "w", newline="") as o:
            w = csv.writer(o, lineterminator="\n")
            w.writerow(["time", "CapMrktCurUSD"])
            for r in rd:
                if len(r) > ic and r[ic]:
                    w.writerow([r[it][:10], r[ic]])
        os.replace(p + ".part", p)
        return "new"
    res = {}
    with ThreadPoolExecutor(6) as ex:
        for r in ex.map(full, have):
            res[r] = res.get(r, 0) + 1
    print("下载：%s；放在 %s" % (res, OUT))


if __name__ == "__main__":
    main()
