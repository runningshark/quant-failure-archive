# -*- coding: utf-8 -*-
"""
第六轮自检。用法：py selftest6.py
1. 未来函数：把行情截短到某一天，截止日之前每一天的仓位必须和用全部数据算出来的完全一样。
2. 悬崖解锁事件：不用 pandas，直接读原始时间表，用最笨的写法重算一遍，事件必须完全相同。
3. 观察标签（M1）的空头仓位：换一种写法（逐条公告、逐天循环）重算，必须完全相同。
4. 已知事件核对：ARB 2024-03-16 的大额解锁，窗口应该落在哪几天。
5. 安慰剂：同样的币、同样多的事件，日期换成随机的。用来看“挑日子”本身有没有用，也用来排除程序把收益算错的可能。
"""
import csv
import gzip
import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SPECS_MOD = "specs6" if os.path.exists(os.path.join(HERE, "specs6.py")) else "specs"


def dump(out):
    X = __import__(SPECS_MOD)
    np.savez_compressed(out, idx=X.IDX.values.astype("datetime64[D]").astype(str), **{s["id"]: X.book(s)[0].values for s in X.SPECS if X.available(s)})


if len(sys.argv) > 2 and sys.argv[1] == "dump":
    dump(sys.argv[2])
    sys.exit(0)

X = __import__(SPECS_MOD)
S, E = X.S, X.E
ok_all = True


def say(name, ok, detail):
    global ok_all
    ok_all &= bool(ok)
    print("%s  %s：%s" % ("通过" if ok else "没通过", name, detail), flush=True)


# ---------- 1. 未来函数 ----------
for cut in ("2023-06-30", "2025-09-30"):
    tmp = os.path.join(HERE, "_cut.npz")
    subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), "dump", tmp], check=True, env=dict(os.environ, R6_END=cut))
    z = np.load(tmp)
    n = len(z["idx"])
    worst = {}
    for s in X.SPECS:
        if not X.available(s):
            continue
        full = X.book(s)[0].values[:n]
        a = z[s["id"]]
        worst[s["id"]] = float(np.abs(full - a).max())
        if s["kind"] == "dilution":                    # 每周调仓的只有周日那一行会被用到，也单独比一下
            worst[s["id"] + "周日"] = float(np.abs(full - a)[X.P.weekly[:n]].max())
    os.remove(tmp)
    say("未来函数（行情截到 %s）" % cut, max(worst.values()) == 0.0, "截止日之前 %d 天的仓位，最大差 %s" % (n, {k: v for k, v in worst.items()}))

# ---------- 2. 悬崖解锁事件，笨办法重算 ----------
U = {j["slug"]: j for j in json.load(gzip.open(os.path.join(S.DATA, "unlocks.json.gz"), "rt", encoding="utf-8"))} if X.HAVE_UNLOCKS else {}
d0 = pd.Timestamp("1970-01-01")
lo, hi = (pd.Timestamp("2020-07-01") - d0).days, (X.IDX[-1] - d0).days
mine = set()
for sl in X.SLUGS:
    j = U[sl]
    cat = {str(l).strip().lower(): c for c, labs in (j.get("categories") or {}).items() for l in (labs or [])}
    ser = []
    for lab, s in j["series"].items():
        c = cat.get(lab.rstrip("#").strip().lower(), "uncategorized")
        if c != "burned":
            ser.append((c in ("insiders", "privateSale"), s["t0"] // 86400, s["u"]))

    def val(day, only_ins):
        t = 0.0
        for is_ins, first, u in ser:
            if only_ins and not is_ins:
                continue
            if day >= first:
                t += u[min(day - first, len(u) - 1)]
        return t
    for D in range(lo, hi + 1):
        a = val(D + 1, True) - val(D, True)
        if a <= 0:
            continue
        base = val(D - 15, False)
        prev = val(D, True) - val(D - 1, True)
        if base > 0 and a >= 0.01 * base and a >= 10.0 * prev:
            mine.add((sl, D))
if X.HAVE_UNLOCKS:
    ev = X.cliffs(0.01)[X.SLUGS]
    ev = ev[(ev.index >= "2020-07-01") & (ev.index <= X.IDX[-1])]
    theirs = {(sl, (d - d0).days) for sl in X.SLUGS for d in ev.index[ev[sl].values]}
    say("悬崖解锁事件重算", mine == theirs, "两种写法各找到 %d / %d 个事件，不一致的 %d 个" % (len(mine), len(theirs), len(mine ^ theirs)))

# ---------- 3. M1 的空头仓位，逐条公告重算 ----------
close = pd.read_csv(os.path.join(S.DATA, "ev_close.csv.gz"), index_col=0, parse_dates=True).reindex(X.IDX)
qv = pd.read_csv(os.path.join(S.DATA, "ev_qvol.csv.gz"), index_col=0, parse_dates=True).reindex(X.IDX)[close.columns]
cols = list(close.columns)
C, Q = close.values, qv.values
pos = np.zeros(C.shape, dtype=bool)


def liquid(i, j):
    w = Q[max(0, i - 30):i, j]
    w = w[~np.isnan(w)]
    return len(w) >= 20 and np.median(w) >= 10e6 and not np.isnan(C[i, j])


for r in csv.DictReader(open(os.path.join(S.DATA, "announcements.csv"), encoding="utf-8")):
    t = r["title"]
    k = t.find("Extend the Monitoring Tag to ")
    if k < 0:
        continue
    body = t[k + len("Extend the Monitoring Tag to "):]
    if body.startswith("Include "):
        body = body[len("Include "):]
    for stop in (", and Remove ", ", Remove ", " and Remove ", " on 20"):
        if stop in body:
            body = body[:body.index(stop)]
    toks = [x.strip() for x in body.replace(" & ", ",").replace(" and ", ",").split(",") if x.strip()]
    day = pd.Timestamp(int(r["release_ms"]), unit="ms").normalize()
    if day > X.IDX[-1]:
        continue
    i0 = X.IDX.get_loc(day)
    for tok in toks:
        cand = [c for c in cols if c in (tok + "USDT", "1000" + tok + "USDT", "1000000" + tok + "USDT", "1M" + tok + "USDT") or (c[:-4] in E.ALIAS.get(tok, []))]
        for i in range(i0, min(i0 + 30, len(X.IDX))):
            good = [c for c in cand if liquid(i, cols.index(c))]
            if good:
                best = max(good, key=lambda c: np.median(Q[max(0, i - 30):i, cols.index(c)][~np.isnan(Q[max(0, i - 30):i, cols.index(c)])]))
                pos[i, cols.index(best)] = True
n = pos.sum(axis=1)
w_mine = -(pos * np.where(n >= 1, np.minimum(0.05, 0.5 / np.maximum(n, 1)), 0.0)[:, None])
w_spec = X.book(X.BY_ID["M1"])[0][["E:" + c for c in cols]].values
say("M1 空头仓位重算", np.abs(w_mine - w_spec).max() < 1e-12, "最大差 %.2e，有仓位的（合约, 天）%d 个" % (np.abs(w_mine - w_spec).max(), int(pos.sum())))

# ---------- 4. 已知事件核对 ----------
if X.HAVE_UNLOCKS:
    sl = "arbitrum-foundation"
    D = pd.Timestamp("2024-03-16")
    is_ev = bool(X.cliffs(0.01).at[D, sl])
    pre, post = X.book(X.BY_ID["U1"])[2]["act"][sl], X.book(X.BY_ID["U2"])[2]["act"][sl]
    seg = lambda a: (str(a[(a.index >= "2024-02-20") & (a.index <= "2024-03-14") & a].index[0].date()), str(a[(a.index >= "2024-02-20") & (a.index <= "2024-03-14") & a].index[-1].date()))
    pre_seg = seg(pre)
    post_rows = post[(post.index >= "2024-03-10") & (post.index <= "2024-03-31")]
    post_seg = (str(post_rows[post_rows].index[0].date()), str(post_rows[post_rows].index[-1].date()))
    ok = is_ev and pre_seg == ("2024-03-01", "2024-03-14") and post_seg == ("2024-03-15", "2024-03-28")
    say("ARB 2024-03-16 解锁", ok, "是事件 %s；解锁前窗口的仓位行 %s 到 %s（吃 03-02 到 03-15 的收益）；解锁后 %s 到 %s（吃 03-16 到 03-29）" % (is_ev, pre_seg[0], pre_seg[1], post_seg[0], post_seg[1]))

# ---------- 5. 安慰剂：随机日期 ----------
if X.HAVE_UNLOCKS:
    for sid in ("U1", "U2"):
        ts = X.placebo(X.BY_ID[sid])
        real = S.nw_t(X.run(X.BY_ID[sid])[0].values)
        say("安慰剂 %s（同样的币，日期随机，40 次）" % sid, abs(ts.mean()) < 1.5, "t 平均 %.2f，标准差 %.2f，范围 %.2f 到 %.2f；真实日期的 t 是 %.2f，随机日期里有 %d 次不低于它" % (
            ts.mean(), ts.std(), ts.min(), ts.max(), real, int((ts >= real).sum())))
else:
    print("跳过  第 2、4、5 项和 U1–U3 的未来函数检查：需要 DefiLlama 的解锁时间表，仓库里没有（见 data/README.md）")

print("全部通过" if ok_all else "有没通过的项")
sys.exit(0 if ok_all else 1)
