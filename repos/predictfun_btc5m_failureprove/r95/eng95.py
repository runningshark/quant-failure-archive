# -*- coding: utf-8 -*-
"""第九十五轮：最后几秒按币安价抢旧报价，按《事先登记_第九十五轮.md》。毫秒级时间。

只读本地数据，不联网、不下单。
  <数据目录>/late/<mid>.json.gz         每期结束前后的成交（collect95.py），时间相对 T（= 开始 + 300 秒）的毫秒
  <数据目录>/binance_agg/*.zip          币安 BTCUSDT 逐笔成交（aggTrades）
  <第九十四轮数据目录>/markets/markets.jsonl、binance_1s/*.zip   市场信息、1 秒 K 线（算 σ）
用法：
  python eng95.py run <数据目录> <第九十四轮数据目录>
  python eng95.py selftest <数据目录> <第九十四轮数据目录>
"""
import os, sys, json, gzip, math, random, calendar, time, zipfile, bisect
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results"); os.makedirs(OUT, exist_ok=True)
FEE = 0.02
THR = 0.10
SPLIT = calendar.timegm((2026, 11, 9, 0, 0, 0))
P2_WIN = (-5000, -500)          # [T−5 秒, T−0.5 秒]，两头都含
P1_WIN = (-35000, -6000)        # [T−35 秒, T−6 秒)
P1_FLAT = (-6000, -3000)        # 强制平仓找买价成交的时间段 [T−6, T−3)
EPS = 1e-12


def phi(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


# ------------------------------------------------------------------ 数据
def load_agg(d):
    """币安逐笔成交，只留每个 5 分钟格子结束前 45 秒到结束后 6 秒（足够覆盖 [T−42 秒, T+5 秒] 的查询）。返回 (微秒时间, 价格)"""
    import pandas as pd
    ts, ps = [], []
    for f in sorted(os.listdir(os.path.join(d, "binance_agg"))):
        if not f.endswith(".zip"): continue
        z = zipfile.ZipFile(os.path.join(d, "binance_agg", f))
        df = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[1, 5], names=["p", "t"], dtype={"p": "float64", "t": "int64"})
        t = df["t"].to_numpy(); p = df["p"].to_numpy()
        if t.max() < 1e14: t = t * 1000                       # 毫秒 → 微秒
        ph = (t // 1000) % 300000                              # 在 5 分钟格子里的位置（毫秒）
        keep = (ph >= 255000) | (ph < 6000)
        ts.append(t[keep]); ps.append(p[keep])
    t = np.concatenate(ts); p = np.concatenate(ps); o = np.argsort(t, kind="stable")
    return dict(t=t[o], p=p[o])


def B_at(AG, t_us, cutoff_us=None):
    """时间 ≤ t 的最后一笔成交价；要求这一笔在 t 之前 45 秒以内（窗口外就当没有）"""
    if cutoff_us is not None and t_us > cutoff_us: return float("nan")
    i = int(np.searchsorted(AG["t"], t_us, side="right")) - 1
    if i < 0 or AG["t"][i] < t_us - 45_000_000: return float("nan")
    return float(AG["p"][i])


def load_sigma(d94):
    fs = sorted(f for f in os.listdir(os.path.join(d94, "binance_1s")) if f.endswith(".zip"))
    days = [calendar.timegm(time.strptime(f[-14:-4], "%Y-%m-%d")) for f in fs]
    t0 = min(days); n = max(days) - t0 + 86400
    close = np.full(n, np.nan)
    for f in fs:
        z = zipfile.ZipFile(os.path.join(d94, "binance_1s", f))
        for line in z.open(z.namelist()[0]).read().decode().splitlines():
            p = line.split(",")
            if not p[0].isdigit(): continue
            ts = int(p[0]); ts = ts // 1000000 if ts > 1e14 else ts // 1000
            if 0 <= ts - t0 < n: close[ts - t0] = float(p[4])
    idx = np.where(np.isnan(close), 0, np.arange(n)); np.maximum.accumulate(idx, out=idx)
    close = close[idx]
    return dict(t0=t0, close=close)


def sigma_of(K1, start):
    i0 = start - K1["t0"]
    c = K1["close"][i0 - 1801:i0]
    r = np.diff(np.log(c))
    return float(np.nanstd(r)) if np.isfinite(r).sum() > 100 else float("nan")


def load_slots(d, d94):
    M = [json.loads(l) for l in open(os.path.join(d94, "markets", "markets.jsonl"))]
    M = [m for m in M if m.get("mid") and m.get("res") in ("Up", "Down") and m.get("sp")]
    M.sort(key=lambda m: m["start"])
    K1 = load_sigma(d94)
    S = []; info = dict(markets=len(M), missing=0, rows=0, rows_no_uuid=0)
    for m in M:
        p = os.path.join(d, "late", "%d.json.gz" % m["mid"])
        if not os.path.exists(p): info["missing"] += 1; continue
        with gzip.open(p, "rt") as f: rows = json.load(f)["f"]
        info["rows"] += len(rows); info["rows_no_uuid"] += sum(1 for r in rows if r[0] is None)
        rows = [r for r in rows if r[0] is not None and -40000 <= r[0] < 5000]
        S.append(dict(start=m["start"], mid=m["mid"], up=1.0 if m["res"] == "Up" else 0.0, S0=float(m["sp"]),
                      sig=sigma_of(K1, m["start"]), rows=rows))
    info["used"] = len(S)
    return S, info


# ------------------------------------------------------------------ 规则
def ask_prints(rows, lo, hi, hi_inclusive=True):
    """(t, L, a)：L 这一边的卖价成交"""
    out = []
    for t, e, ix, q, p, sz in rows:
        if t < lo or (t > hi if hi_inclusive else t >= hi): continue
        if q == "B": out.append((t, ix, p))                  # 吃单买 ix
        else: out.append((t, 3 - ix, 1.0 - p))              # 吃单卖 ix = 另一边的卖价 1 − p
    out.sort(key=lambda x: x[0])
    return out


def bid_prints(rows, L, lo, hi):
    """(t, b)：L 这一边的买价成交，lo < t < hi"""
    out = []
    for t, e, ix, q, p, sz in rows:
        if not (lo < t < hi): continue
        if ix == L and q == "A": out.append((t, p))
        elif ix == 3 - L and q == "B": out.append((t, 1.0 - p))
    out.sort()                                              # 同一毫秒先看低价（保守）
    return out


def p_long(s, AG, L, t_rel, lam, cutoff_us=None):
    T_ms = (s["start"] + 300) * 1000
    d_ms = T_ms + t_rel - lam
    b = B_at(AG, d_ms * 1000, cutoff_us)
    tau = (T_ms - d_ms) / 1000.0
    if not (b > 0) or not (s["sig"] > 0) or tau <= 0: return None
    pu = phi(math.log(b / s["S0"]) / (s["sig"] * math.sqrt(tau)))
    return pu if L == 1 else 1.0 - pu


def entry(s, AG, win, lam, thr=THR, hi_inclusive=True, cutoff_us=None, rows=None):
    rows = s["rows"] if rows is None else rows
    best = None
    for t, L, a in ask_prints(rows, win[0], win[1], hi_inclusive):
        if best is not None and t > best[0]: break
        P = p_long(s, AG, L, t, lam, cutoff_us)
        if P is None: continue
        e = P - a
        if e >= thr - EPS:
            if best is None or e > best[3] + EPS or (abs(e - best[3]) <= EPS and a < best[2]):
                best = (t, L, a, e, P)
    return best


def buy_shares(a, rate):
    return (1.0 / a) * (1 - rate * min(a, 1 - a) / a)


def ret_hold(s, L, a, rate, up=None):
    up = s["up"] if up is None else up
    win = up if L == 1 else 1 - up
    return buy_shares(a, rate) * win - 1.0


def rule_sn(s, AG, lam, rate=FEE, thr=THR):
    e = entry(s, AG, P2_WIN, lam, thr, True)
    if e is None: return None
    return dict(t=e[0], L=e[1], a=e[2], edge=e[3], P=e[4], ret=ret_hold(s, e[1], e[2], rate), how="hold")


def rule_p1(s, AG, rate=FEE):
    e = entry(s, AG, P1_WIN, 250, THR, False)
    if e is None: return None
    t0, L, a = e[0], e[1], e[2]
    n = buy_shares(a, rate)
    for t, b in bid_prints(s["rows"], L, t0, P1_WIN[1]):
        if b >= a + 0.10 - EPS or b <= a - 0.10 + EPS:
            return dict(t=t0, L=L, a=a, edge=e[3], P=e[4], ret=n * b - rate * min(b, 1 - b) * n - 1.0,
                        how="tp" if b >= a + 0.10 - EPS else "stop", t_exit=t, b=b)
    fl = [x for x in bid_prints(s["rows"], L, P1_FLAT[0] - 1, P1_FLAT[1])]
    if fl:
        t, b = fl[0]
        return dict(t=t0, L=L, a=a, edge=e[3], P=e[4], ret=n * b - rate * min(b, 1 - b) * n - 1.0, how="flat", t_exit=t, b=b)
    return dict(t=t0, L=L, a=a, edge=e[3], P=e[4], ret=ret_hold(s, L, a, rate), how="hold")


# ------------------------------------------------------------------ 统计
def st(x, starts=None):
    x = np.asarray(x, float); n = len(x)
    if n < 3: return dict(n=n, mean=float(x.mean()) if n else None)
    m = x.mean(); sd = x.std(ddof=1); t = m / (sd / math.sqrt(n)) if sd > 0 else float("nan")
    out = dict(n=n, mean=float(m), sd=float(sd), t=float(t))
    if starts is not None:
        g = {}
        for v, s0 in zip(x, starts): g.setdefault(s0 // 86400, []).append(v - m)
        se = math.sqrt(sum(sum(v) ** 2 for v in g.values())) / n
        out["t_day"] = float(m / se) if se > 0 else float("nan")
    return out


def verdict(full, second, stress_mean):
    if full.get("t", -9) >= 3.8 and (second.get("mean") or -9) > 0 and second.get("t", -9) >= 2 and stress_mean > 0: return "通过"
    if full.get("t", -9) >= 2 and (second.get("mean") or -9) > 0: return "待观察"
    return "失败"


def summarize(trades, stress):
    v = [x["ret"] for _, x in trades]; st_ = [s["start"] for s, _ in trades]
    R = dict(all=st(v, st_), fee_x2=st([x["ret"] for _, x in stress]),
             first_half=st([x["ret"] for s, x in trades if s["start"] < SPLIT]),
             second_half=st([x["ret"] for s, x in trades if s["start"] >= SPLIT]),
             avg_price=float(np.mean([x["a"] for _, x in trades])) if trades else None,
             avg_edge=float(np.mean([x["edge"] for _, x in trades])) if trades else None,
             win_rate=float(np.mean([(s["up"] if x["L"] == 1 else 1 - s["up"]) for s, x in trades])) if trades else None,
             entry_t_p10_50_90=[float(np.percentile([x["t"] for _, x in trades], q)) for q in (10, 50, 90)] if trades else None)
    R["verdict"] = verdict(R["all"], R["second_half"], R["fee_x2"].get("mean") or -9)
    return R


def market_wide(S, AG):
    """全市场：吃单买某一边（卖价成交）的盈亏，按窗口、λ、边际分组；到期后成交；executedAt 和撮合时间的差"""
    out = {}
    for wname, (lo, hi, inc) in (("P2_T-5_T-0.5", (-5000, -500, True)), ("P1_T-35_T-6", (-35000, -6000, False))):
        for lam in (0, 250, 1000):
            agg = {}
            for s in S:
                sz_by = {}
                for t, e, ix, q, p, sz in s["rows"]:
                    if t < lo or (t > hi if inc else t >= hi): continue
                    L, a = (ix, p) if q == "B" else (3 - ix, 1.0 - p)
                    P = p_long(s, AG, L, t, lam)
                    if P is None: continue
                    ed = P - a
                    k = ">=0.20" if ed >= 0.20 else (">=0.10" if ed >= 0.10 else (">=0.05" if ed >= 0.05 else ("-0.05..0.05" if ed > -0.05 else "<=-0.05")))
                    win = s["up"] if L == 1 else 1 - s["up"]
                    pnl = sz * (win - a) - FEE * min(a, 1 - a) * sz
                    g = agg.setdefault(k, [0, 0.0, 0.0, 0.0, set()])
                    g[0] += 1; g[1] += sz; g[2] += sz * a; g[3] += pnl; g[4].add(s["mid"])
            out["%s_lam%d" % (wname, lam)] = {k: dict(trades=v[0], shares=v[1], notional=v[2], taker_pnl=v[3],
                                                      pnl_pct=100 * v[3] / v[2] if v[2] else None, slots=len(v[4])) for k, v in sorted(agg.items())}
    post = [0, 0.0, 0.0, 0.0]
    for s in S:
        for t, e, ix, q, p, sz in s["rows"]:
            if t < 0: continue
            L, a = (ix, p) if q == "B" else (3 - ix, 1.0 - p)
            win = s["up"] if L == 1 else 1 - s["up"]
            post[0] += 1; post[1] += sz; post[2] += sz * a; post[3] += sz * (win - a) - FEE * min(a, 1 - a) * sz
    out["after_expiry"] = dict(trades=post[0], shares=post[1], notional=post[2], taker_pnl=post[3])
    d = np.array([e - t for s in S for t, e, ix, q, p, sz in s["rows"]], float)
    d5 = np.array([e - t for s in S for t, e, ix, q, p, sz in s["rows"] if -5000 <= t < 0], float)
    out["executedAt_minus_match_ms"] = dict(all=[float(x) for x in np.percentile(d, [1, 10, 50, 90, 99])],
                                            last5s=[float(x) for x in np.percentile(d5, [1, 10, 50, 90, 99])] if len(d5) else None)
    return out


def main_run():
    t0 = time.time()
    d, d94 = sys.argv[2], sys.argv[3]
    AG = load_agg(d); print("binance agg trades kept", len(AG["t"]), "%.0fs" % (time.time() - t0))
    S, info = load_slots(d, d94); print("slots", info, "%.0fs" % (time.time() - t0))
    R = dict(data=info, tests={})
    for code, fn, fn2 in (("354_SN250", lambda s: rule_sn(s, AG, 250), lambda s: rule_sn(s, AG, 250, 2 * FEE)),
                          ("355_SN1000", lambda s: rule_sn(s, AG, 1000), lambda s: rule_sn(s, AG, 1000, 2 * FEE)),
                          ("356_P1", lambda s: rule_p1(s, AG), lambda s: rule_p1(s, AG, 2 * FEE))):
        tr = [(s, x) for s in S for x in [fn(s)] if x is not None]
        st2 = [(s, x) for s in S for x in [fn2(s)] if x is not None]
        R["tests"][code] = summarize(tr, st2)
        if code == "356_P1":
            R["tests"][code]["exits"] = {h: sum(1 for _, x in tr if x["how"] == h) for h in ("tp", "stop", "flat", "hold")}
        a = R["tests"][code]
        print(code, a["verdict"], json.dumps(a["all"]), "fee2", json.dumps(a["fee_x2"]), "2nd", json.dumps(a["second_half"]),
              "px %.3f edge %.3f win %.3f" % (a["avg_price"] or 0, a["avg_edge"] or 0, a["win_rate"] or 0))
    R["thresholds_SN250"] = {}
    for thr in (0.05, 0.20):
        tr = [(s, x) for s in S for x in [rule_sn(s, AG, 250, FEE, thr)] if x is not None]
        R["thresholds_SN250"][str(thr)] = st([x["ret"] for _, x in tr], [s["start"] for s, _ in tr])
        print("SN250 thr", thr, R["thresholds_SN250"][str(thr)])
    R["market_wide"] = market_wide(S, AG)
    for k in ("P2_T-5_T-0.5_lam0", "P2_T-5_T-0.5_lam250", "P2_T-5_T-0.5_lam1000"):
        print(k, json.dumps({kk: (v["trades"], round(v["taker_pnl"]), round(v["pnl_pct"] or 0, 2), v["slots"]) for kk, v in R["market_wide"][k].items()}))
    print("after expiry", R["market_wide"]["after_expiry"], "execAt-match", R["market_wide"]["executedAt_minus_match_ms"])
    json.dump(R, open(os.path.join(OUT, "results95.json"), "w"), indent=1, ensure_ascii=False)
    print("done %.0fs" % (time.time() - t0))


# ------------------------------------------------------------------ 自检
def selftest():
    d, d94 = sys.argv[2], sys.argv[3]
    AG = load_agg(d); S, info = load_slots(d, d94)
    rng = random.Random(95); log = []
    # 1. 未来函数
    bad_b = bad_p = n_e = 0
    for s in S:
        for win, lam, inc in ((P2_WIN, 250, True), (P2_WIN, 1000, True), (P1_WIN, 250, False)):
            e = entry(s, AG, win, lam, THR, inc)
            if e is None: continue
            n_e += 1
            T_ms = (s["start"] + 300) * 1000
            cut = (T_ms + e[0] - lam) * 1000
            e2 = entry(s, AG, win, lam, THR, inc, cutoff_us=cut)
            bad_b += (e2 is None) or e2[:3] != e[:3]
            e3 = entry(s, AG, win, lam, THR, inc, rows=[r for r in s["rows"] if r[0] <= e[0]])
            bad_p += (e3 is None) or e3[:3] != e[:3]
    log.append("1. 未来函数：%d 个进场，删掉决定时刻之后的币安成交后不一致 %d，删掉进场那一笔之后的成交后不一致 %d" % (n_e, bad_b, bad_p))
    # 2. 另写一遍
    at = AG["t"].tolist(); ap = AG["p"].tolist()
    def B2(t_us):
        i = bisect.bisect_right(at, t_us) - 1
        if i < 0 or at[i] < t_us - 45_000_000: return None
        return ap[i]
    def simple(s):
        T_ms = (s["start"] + 300) * 1000; out = {}
        def P(L, t, lam):
            b = B2((T_ms + t - lam) * 1000)
            if b is None or not (s["sig"] > 0): return None
            z = math.log(b / s["S0"]) / (s["sig"] * math.sqrt((lam - t) / 1000.0))
            pu = 0.5 * (1 + math.erf(z / math.sqrt(2)))
            return pu if L == 1 else 1 - pu
        cands = []
        for t, e, ix, q, p, sz in s["rows"]:
            L = ix if q == "B" else 3 - ix; a = p if q == "B" else 1 - p
            cands.append((t, L, a))
        cands.sort()
        for name, lo, hi, inc, lam in (("SN250", -5000, -500, True, 250), ("SN1000", -5000, -500, True, 1000), ("P1", -35000, -6000, False, 250)):
            got = None
            for t, L, a in cands:
                if t < lo or (t > hi if inc else t >= hi): continue
                if got is not None and t > got[0]: break
                Pl = P(L, t, lam)
                if Pl is None or Pl - a < 0.10 - 1e-12: continue
                if got is None or Pl - a > got[3] + 1e-12 or (abs(Pl - a - got[3]) <= 1e-12 and a < got[2]): got = (t, L, a, Pl - a)
            if got is None: out[name] = None; continue
            t0, L, a = got[0], got[1], got[2]
            n = (1 / a) * (1 - 0.02 * min(a, 1 - a) / a)
            win = s["up"] if L == 1 else 1 - s["up"]
            r = n * win - 1
            if name == "P1":
                bids = []
                for t, e, ix, q, p, sz in s["rows"]:
                    if ix == L and q == "A": bids.append((t, p))
                    elif ix == 3 - L and q == "B": bids.append((t, 1 - p))
                bids.sort()
                done = False
                for t, b in bids:
                    if t0 < t < -6000 and (b >= a + 0.1 - 1e-12 or b <= a - 0.1 + 1e-12):
                        r = n * b - 0.02 * min(b, 1 - b) * n - 1; done = True; break
                if not done:
                    for t, b in bids:
                        if -6000 <= t < -3000:
                            r = n * b - 0.02 * min(b, 1 - b) * n - 1; break
            out[name] = r
        return out
    bad2 = 0; cnt = 0
    for s in rng.sample(S, 200):
        o = simple(s)
        for name, x in (("SN250", rule_sn(s, AG, 250)), ("SN1000", rule_sn(s, AG, 1000)), ("P1", rule_p1(s, AG))):
            v = None if x is None else x["ret"]
            if (v is None) != (o[name] is None) or (v is not None and abs(v - o[name]) > 1e-9): bad2 += 1
            cnt += v is not None
    log.append("2. 另写一遍：200 期 × 3 条规则（其中进场 %d 笔），不一致 %d" % (cnt, bad2))
    # 3. 安慰剂
    for code, lam in (("354_SN250", 250), ("355_SN1000", 1000)):
        tr = [(s, x) for s in S for x in [rule_sn(s, AG, lam)] if x is not None]
        reps = []
        for k in range(50):
            r2 = random.Random(3000 + k)
            v = []
            for s, x in tr:
                won = r2.random() < x["a"]
                v.append((1.0 / x["a"]) * (1.0 if won else 0.0) - 1.0)
            reps.append(np.mean(v))
        reps = np.array(reps); se = reps.std(ddof=1) / math.sqrt(len(reps))
        log.append("3. 安慰剂 %s：%d 笔，按进场价抛硬币、手续费 0，50 次平均 %+.4f（标准误 %.4f），离 0 有 %.1f 个标准误" %
                   (code, len(tr), reps.mean(), se, abs(reps.mean()) / se if se > 0 else float("nan")))
    txt = "\n".join(log); print(txt); open(os.path.join(OUT, "selftest95.log"), "w").write(txt + "\n")


if __name__ == "__main__":
    {"run": main_run, "selftest": selftest}[sys.argv[1]]()
