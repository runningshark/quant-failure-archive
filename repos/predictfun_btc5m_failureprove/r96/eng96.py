# -*- coding: utf-8 -*-
"""第九十六轮：到期之后按币安价买已知的赢家，按《事先登记_第九十六轮.md》。毫秒级时间。

只读本地数据，不联网、不下单。需要同目录下的 eng95.py（数据读取和第九十五轮的规则）。
  <数据目录>/late/<mid>.json.gz         每期 T 前后的成交（collect96.py，同 collect95.py），时间相对 T 的毫秒
  <数据目录>/binance_agg/*.zip          币安 BTCUSDT 逐笔成交 11-16 到 11-29
  <第九十二轮数据目录>/markets/markets.jsonl、binance_1s/*.zip
用法：
  python eng96.py run <数据目录> <第九十二轮数据目录>
  python eng96.py selftest <数据目录> <第九十二轮数据目录>
"""
import os, sys, json, gzip, math, random, calendar, time, bisect
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import eng95
from eng95 import load_agg, B_at, load_sigma, sigma_of, buy_shares, st, verdict, FEE, EPS

OUT = os.path.join(HERE, "results"); os.makedirs(OUT, exist_ok=True)
SPLIT = calendar.timegm((2026, 11, 23, 0, 0, 0))
PX_END = 20000
DEV_THR = 1.0          # 基点
MAX_ASK = 0.99


def load_slots(d, d92):
    M = [json.loads(l) for l in open(os.path.join(d92, "markets", "markets.jsonl"))]
    M = [m for m in M if m.get("mid") and m.get("res") in ("Up", "Down") and m.get("sp")]
    M.sort(key=lambda m: m["start"])
    K1 = load_sigma(d92)
    S = []; info = dict(markets=len(M), missing=0, rows=0, rows_no_uuid=0)
    for m in M:
        p = os.path.join(d, "late", "%d.json.gz" % m["mid"])
        if not os.path.exists(p): info["missing"] += 1; continue
        with gzip.open(p, "rt") as f: rows = json.load(f)["f"]
        info["rows"] += len(rows); info["rows_no_uuid"] += sum(1 for r in rows if r[0] is None)
        rows = [r for r in rows if r[0] is not None and -40000 <= r[0] < PX_END]
        S.append(dict(start=m["start"], mid=m["mid"], up=1.0 if m["res"] == "Up" else 0.0, S0=float(m["sp"]),
                      sig=sigma_of(K1, m["start"]), rows=rows))
    info["used"] = len(S)
    return S, info


def dev_at_T(s, AG, cutoff_us=None):
    b = B_at(AG, (s["start"] + 300) * 1000000, cutoff_us)
    if not (b > 0): return None
    return math.log(b / s["S0"]) * 1e4


def rule_px(s, AG, lam, rate=FEE, dev_thr=DEV_THR, cutoff_us=None, rows=None):
    dev = dev_at_T(s, AG, cutoff_us)
    if dev is None or dev == 0 or abs(dev) < dev_thr: return None
    W = 1 if dev > 0 else 2
    best = None
    for t, e, ix, q, p, sz in (s["rows"] if rows is None else rows):
        if t < lam or t >= PX_END: continue
        if q == "B" and ix == W: a = p
        elif q == "A" and ix == 3 - W: a = 1.0 - p
        else: continue
        if a > MAX_ASK + EPS: continue
        if best is None or t < best[0] or (t == best[0] and a < best[1]): best = (t, a)
    if best is None: return None
    win = s["up"] if W == 1 else 1 - s["up"]
    return dict(t=best[0], L=W, a=best[1], dev=dev, edge=1.0 - best[1], ret=buy_shares(best[1], rate) * win - 1.0, wrong=int(win == 0))


def summarize(tr, stress):
    v = [x["ret"] for _, x in tr]
    R = dict(all=st(v, [s["start"] for s, _ in tr]), fee_x2=st([x["ret"] for _, x in stress]),
             first_half=st([x["ret"] for s, x in tr if s["start"] < SPLIT]), second_half=st([x["ret"] for s, x in tr if s["start"] >= SPLIT]),
             avg_price=float(np.mean([x["a"] for _, x in tr])) if tr else None,
             wrong_side=int(sum(x["wrong"] for _, x in tr)) if tr else 0,
             entry_ms_p10_50_90=[float(np.percentile([x["t"] for _, x in tr], q)) for q in (10, 50, 90)] if tr else None,
             days_with_trades=len(set(s["start"] // 86400 for s, _ in tr)))
    R["verdict"] = verdict(R["all"], R["second_half"], R["fee_x2"].get("mean") or -9)
    return R


def main_run():
    t0 = time.time()
    d, d92 = sys.argv[2], sys.argv[3]
    AG = load_agg(d); S, info = load_slots(d, d92)
    print("slots", info, "agg", len(AG["t"]), "%.0fs" % (time.time() - t0))
    R = dict(data=info, tests={})
    for code, lam in (("357_PX250", 250), ("358_PX1000", 1000)):
        tr = [(s, x) for s in S for x in [rule_px(s, AG, lam)] if x is not None]
        s2 = [(s, x) for s in S for x in [rule_px(s, AG, lam, 2 * FEE)] if x is not None]
        R["tests"][code] = summarize(tr, s2)
        a = R["tests"][code]
        print(code, a["verdict"], json.dumps(a["all"]), "fee2", json.dumps(a["fee_x2"]), "1st", json.dumps(a["first_half"]),
              "2nd", json.dumps(a["second_half"]), "px %.3f wrong %d days %d entry %s" % (a["avg_price"] or 0, a["wrong_side"], a["days_with_trades"], a["entry_ms_p10_50_90"]))
    # 只报告
    R["dev_variants"] = {}
    for thr in (0.0, 2.0):
        for lam in (250, 1000):
            tr = [(s, x) for s in S for x in [rule_px(s, AG, lam, FEE, thr)] if x is not None]
            R["dev_variants"]["dev%.0f_lam%d" % (thr, lam)] = dict(st(([x["ret"] for _, x in tr]), [s["start"] for s, _ in tr]),
                                                                     wrong=int(sum(x["wrong"] for _, x in tr)))
            print("variant dev>=%.0f lam %d" % (thr, lam), R["dev_variants"]["dev%.0f_lam%d" % (thr, lam)])
    # 全市场：到期后的成交
    post = []
    for s in S:
        dev = dev_at_T(s, AG)
        for t, e, ix, q, p, sz in s["rows"]:
            if t < 0: continue
            L, a = (ix, p) if q == "B" else (3 - ix, 1.0 - p)
            win = s["up"] if L == 1 else 1 - s["up"]
            post.append((s["mid"], t, L, a, sz, win, dev if dev is not None else float("nan"), sz * (win - a) - FEE * min(a, 1 - a) * sz))
    P = np.array([(x[1], x[3], x[4], x[5], x[6], x[7], ((x[2] == 1) == (x[6] > 0))) for x in post], float)
    mw = dict(prints=len(post), slots=len(set(x[0] for x in post)),
              t_ms_p10_50_90_99=[float(v) for v in np.percentile(P[:, 0], [10, 50, 90, 99])] if len(P) else None,
              winner_buys=dict(prints=int((P[:, 3] == 1).sum()), avg_px=float(np.average(P[P[:, 3] == 1, 1], weights=P[P[:, 3] == 1, 2])), pnl=float(P[P[:, 3] == 1, 5].sum())),
              loser_buys=dict(prints=int((P[:, 3] == 0).sum()), avg_px=float(np.average(P[P[:, 3] == 0, 1], weights=P[P[:, 3] == 0, 2])), pnl=float(P[P[:, 3] == 0, 5].sum())))
    for lam in (250, 1000):
        k = (P[:, 0] >= lam) & (np.abs(P[:, 4]) >= DEV_THR) & (P[:, 6] == 1) & (P[:, 1] <= MAX_ASK + EPS)
        mw["upper_bound_lam%d" % lam] = dict(prints=int(k.sum()), notional=float((P[k, 1] * P[k, 2]).sum()), taker_pnl=float(P[k, 5].sum()),
                                             slots=len(set(post[i][0] for i in np.where(k)[0])))
    R["market_wide_after_expiry"] = mw
    print("after expiry", json.dumps(mw))
    agree = []
    for s in S:
        dev = dev_at_T(s, AG)
        if dev is None or dev == 0: continue
        agree.append((abs(dev), float((dev > 0) == (s["up"] == 1.0))))
    A = np.array(agree)
    R["binance_vs_result"] = {"%.1f-%.1f" % (lo, hi): dict(slots=int(((A[:, 0] >= lo) & (A[:, 0] < hi)).sum()),
                                                          agree=float(A[(A[:, 0] >= lo) & (A[:, 0] < hi), 1].mean()) if ((A[:, 0] >= lo) & (A[:, 0] < hi)).sum() else None)
                              for lo, hi in ((0, 0.5), (0.5, 1), (1, 2), (2, 5), (5, 1e9))}
    print("binance vs result", R["binance_vs_result"])
    # 第九十五轮的规则在这段时间上（只报告）
    R["r95_rules_here"] = {}
    for code, lam in (("SN250", 250), ("SN1000", 1000)):
        tr = [(s, x) for s in S for x in [eng95.rule_sn(s, AG, lam)] if x is not None]
        R["r95_rules_here"][code] = st([x["ret"] for _, x in tr], [s["start"] for s, _ in tr])
        print("r95", code, R["r95_rules_here"][code])
    json.dump(R, open(os.path.join(OUT, "results96.json"), "w"), indent=1, ensure_ascii=False)
    print("done %.0fs" % (time.time() - t0))


def selftest():
    d, d92 = sys.argv[2], sys.argv[3]
    AG = load_agg(d); S, info = load_slots(d, d92)
    rng = random.Random(96); log = []
    bad_b = bad_p = n = 0
    for s in S:
        for lam in (250, 1000):
            x = rule_px(s, AG, lam)
            if x is None: continue
            n += 1
            T_us = (s["start"] + 300) * 1000000
            y = rule_px(s, AG, lam, cutoff_us=T_us)
            bad_b += (y is None) or (y["t"], y["L"], y["a"]) != (x["t"], x["L"], x["a"])
            z = rule_px(s, AG, lam, rows=[r for r in s["rows"] if r[0] <= x["t"]])
            bad_p += (z is None) or (z["t"], z["L"], z["a"]) != (x["t"], x["L"], x["a"])
    log.append("1. 未来函数：%d 个进场，删掉 T 之后的币安成交后不一致 %d，删掉进场那一笔之后的成交后不一致 %d" % (n, bad_b, bad_p))
    at = AG["t"].tolist(); ap = AG["p"].tolist()
    def simple(s, lam):
        T_us = (s["start"] + 300) * 1000000
        i = bisect.bisect_right(at, T_us) - 1
        if i < 0 or at[i] < T_us - 45000000: return None
        dev = math.log(ap[i] / s["S0"]) * 10000
        if dev == 0 or abs(dev) < 1.0: return None
        W = 1 if dev > 0 else 2
        c = []
        for t, e, ix, q, p, sz in s["rows"]:
            if not (lam <= t < 20000): continue
            if ix == W and q == "B": c.append((t, p))
            if ix != W and q == "A": c.append((t, 1 - p))
        c = sorted(x for x in c if x[1] <= 0.99 + 1e-12)
        if not c: return None
        a = c[0][1]
        won = (s["up"] == 1.0) if W == 1 else (s["up"] == 0.0)
        return (1 / a) * (1 - 0.02 * min(a, 1 - a) / a) * (1.0 if won else 0.0) - 1
    bad2 = cnt = 0
    for s in rng.sample(S, 200):
        for lam in (250, 1000):
            x = rule_px(s, AG, lam); v = None if x is None else x["ret"]; o = simple(s, lam)
            if (v is None) != (o is None) or (v is not None and abs(v - o) > 1e-9): bad2 += 1
            cnt += v is not None
    log.append("2. 另写一遍：200 期 × 2 条规则（其中进场 %d 笔），不一致 %d" % (cnt, bad2))
    for code, lam in (("357_PX250", 250), ("358_PX1000", 1000)):
        tr = [x for s in S for x in [rule_px(s, AG, lam)] if x is not None]
        reps = []
        for k in range(50):
            r2 = random.Random(4000 + k)
            reps.append(np.mean([(1.0 / x["a"]) * (1.0 if r2.random() < x["a"] else 0.0) - 1.0 for x in tr]))
        reps = np.array(reps); se = reps.std(ddof=1) / math.sqrt(len(reps))
        log.append("3. 安慰剂 %s：%d 笔，按进场价抛硬币、手续费 0，50 次平均 %+.4f（标准误 %.4f），离 0 有 %.1f 个标准误" %
                   (code, len(tr), reps.mean(), se, abs(reps.mean()) / se if se > 0 else float("nan")))
    txt = "\n".join(log); print(txt); open(os.path.join(OUT, "selftest96.log"), "w").write(txt + "\n")


if __name__ == "__main__":
    {"run": main_run, "selftest": selftest}[sys.argv[1]]()
