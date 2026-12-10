# -*- coding: utf-8 -*-
"""第九十四轮：按开盘前的信号只挂一边 / 直接吃单，按《事先登记_第九十四轮.md》。

只读本地数据，不联网、不下单。数据目录里要有 markets/markets.jsonl、fills/<mid>.json.gz、binance_1s/*.zip。
用法：
  python eng94.py run <数据目录> [样本内数据目录]   四个检验 + 只报告的项目，写 results/results94.json
  python eng94.py selftest <数据目录>               登记的 3 项自检，写 results/selftest94.log
"""
import os, sys, json, gzip, math, random, calendar, time, zipfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results"); os.makedirs(OUT, exist_ok=True)
REB = 0.25 * 0.02          # 挂单返佣 = 25% × 2% × min(p, 1−p) × 股数
TAKER = 0.02               # 吃单费 2% × min(p, 1−p)
Q, CAP, REFRESH = 10.0, 30.0, 2
BID, ASK = 0.50, 0.52
T_START, T_STOP = -120, -5
T_DEC, LAG, MAX_ASK = -5, (0.15, 2.0), 0.52
EPS = 1e-9
SPLIT_MAIN = calendar.timegm((2026, 11, 9, 0, 0, 0))     # 后半段 11-09 到 11-15
SPLIT_INS = calendar.timegm((2026, 11, 23, 0, 0, 0))     # 样本内（11-16 到 11-29）的后半段从 11-23 开始


# ------------------------------------------------------------------ 数据
def load_binance(d):
    fs = sorted(f for f in os.listdir(os.path.join(d, "binance_1s")) if f.endswith(".zip"))
    days = [calendar.timegm(time.strptime(f[-14:-4], "%Y-%m-%d")) for f in fs]
    t0 = min(days); n = max(days) - t0 + 86400
    close = np.full(n, np.nan)
    for f in fs:
        z = zipfile.ZipFile(os.path.join(d, "binance_1s", f))
        for line in z.open(z.namelist()[0]).read().decode().splitlines():
            p = line.split(",")
            if not p[0].isdigit(): continue
            ts = int(p[0]); ts = ts // 1000000 if ts > 1e14 else ts // 1000
            i = ts - t0
            if 0 <= i < n: close[i] = float(p[4])
    # 缺秒用上一秒收盘补
    idx = np.where(np.isnan(close), 0, np.arange(n)); np.maximum.accumulate(idx, out=idx)
    close = close[idx]
    return dict(t0=t0, close=close)


def read_rows(d, mid):
    with gzip.open(os.path.join(d, "fills", "%d.json.gz" % mid), "rt") as f: return json.load(f)["f"]


def books(fills):
    """同第九十二轮（修正后）：每一秒取这一秒里所有 Up 卖一样本、Up 买一样本的中位数。"""
    ask, bid = {}, {}
    for ms, ix, q, p, s in fills:
        if ix == 1 and q == "B": ask.setdefault(ms, []).append(p)
        elif ix == 2 and q == "A": ask.setdefault(ms, []).append(1 - p)
        elif ix == 1 and q == "A": bid.setdefault(ms, []).append(p)
        elif ix == 2 and q == "B": bid.setdefault(ms, []).append(1 - p)
    ka = sorted(ask); kb = sorted(bid)
    return dict(ask_ms=np.array(ka, dtype=np.int64), ask_p=np.array([float(np.median(ask[k])) for k in ka]),
                bid_ms=np.array(kb, dtype=np.int64), bid_p=np.array([float(np.median(bid[k])) for k in kb]))


def first_in(ms_arr, p_arr, lo_ms, hi_ms):
    i = np.searchsorted(ms_arr, lo_ms, side="right")
    if i < len(ms_arr) and ms_arr[i] <= hi_ms: return float(p_arr[i])
    return None


def exec_buy(bk, side, t, lag):
    lo, hi = int(t * 1000 + lag[0] * 1000), int(t * 1000 + lag[1] * 1000)
    if side == 1: return first_in(bk["ask_ms"], bk["ask_p"], lo, hi)
    b = first_in(bk["bid_ms"], bk["bid_p"], lo, hi)
    return None if b is None else 1 - b


def build(m, rows):
    pre = {}; fs = {}
    for ms, ix, q, pr, sz in rows:
        if -300000 <= ms < 0:
            T = ms // 1000
            pre.setdefault(T, []).append((ix, q, pr))
            up = (ix == 1 and q == "B") or (ix == 2 and q == "A")
            fs[T] = fs.get(T, 0.0) + (sz if up else -sz)
    flow = np.zeros(301); acc = 0.0
    for k in range(301):               # flow[t+300] = FLOW(t) = 成交时间 < t 秒的净方向
        flow[k] = acc; acc += fs.get(k - 300, 0.0)
    bk = books(rows)
    return dict(start=m["start"], mid=m["mid"], up=1.0 if m["res"] == "Up" else 0.0, pre=pre, flow=flow,
                px={1: exec_buy(bk, 1, T_DEC, LAG), 2: exec_buy(bk, 2, T_DEC, LAG)})


def load_slots(d):
    M = [json.loads(l) for l in open(os.path.join(d, "markets", "markets.jsonl"))]
    n_all = len(M)
    M = [m for m in M if m.get("mid") and m.get("status") == "RESOLVED" and m.get("res") in ("Up", "Down")]
    M.sort(key=lambda m: m["start"])
    S = []; miss = 0
    for m in M:
        p = os.path.join(d, "fills", "%d.json.gz" % m["mid"])
        if not os.path.exists(p): miss += 1; continue
        S.append(build(m, read_rows(d, m["mid"])))
    return S, dict(markets=n_all, resolved=len(M), missing_fills=miss, used=len(S))


# ------------------------------------------------------------------ 信号
def flow_side(s, t):
    f = s["flow"][t + 300]
    return 1 if f > EPS else (2 if f < -EPS else None)


def rev_side(BN, start, t):
    i1 = start + t - 1 - BN["t0"]; i0 = start + t - 301 - BN["t0"]
    if i0 < 0 or i1 >= len(BN["close"]): return None
    c1, c0 = BN["close"][i1], BN["close"][i0]
    if not (c1 > 0 and c0 > 0): return None
    r = math.log(c1 / c0)
    return 2 if r > 0 else (1 if r < 0 else None)      # 涨了看好 Down，跌了看好 Up


def sides_of(s, BN, kind):
    """第 T 秒生效的那一边 = T−1 秒时按信号做的决定"""
    return {T: (flow_side(s, T - 1) if kind == "F" else rev_side(BN, s["start"], T - 1)) for T in range(T_START + 1, T_STOP)}


# ------------------------------------------------------------------ 挂单（只挂一边）
def hit(rows, kind, price, strict):
    """同第九十三轮。kind: bu/bd（Up/Down 买单）、au/ad（Up/Down 卖单）"""
    for ix, q, p in rows:
        if kind == "bu":
            if (ix == 1 and q == "A" and (p < price - EPS if strict else p <= price + EPS)) or \
               (ix == 2 and q == "B" and (p > 1 - price + EPS if strict else p >= 1 - price - EPS)): return True
        elif kind == "bd":
            if (ix == 2 and q == "A" and (p < price - EPS if strict else p <= price + EPS)) or \
               (ix == 1 and q == "B" and (p > 1 - price + EPS if strict else p >= 1 - price - EPS)): return True
        elif kind == "au":
            if (ix == 1 and q == "B" and (p > price + EPS if strict else p >= price - EPS)) or \
               (ix == 2 and q == "A" and (p < 1 - price - EPS if strict else p <= 1 - price + EPS)): return True
        elif kind == "ad":
            if (ix == 2 and q == "B" and (p > price + EPS if strict else p >= price - EPS)) or \
               (ix == 1 and q == "A" and (p < 1 - price - EPS if strict else p <= 1 - price + EPS)): return True
    return False


def sim_os(s, sides, strict=True, up_override=None, log=None):
    b, a = BID, ASK
    inv = {1: 0.0, 2: 0.0}
    cash = dict(buy=0.0, sell=0.0, merge=0.0, settle=0.0, reb=0.0)
    ready = {1: T_START + 1, 2: T_START + 1}      # 买单最早能成交的秒（成交后 2 秒补单、下一秒生效）
    ask = {1: None, 2: None}; ask_sz = {1: 0.0, 2: 0.0}
    nfill = 0
    for T in range(T_START + 1, T_STOP):
        rows = s["pre"].get(T)
        if not rows: continue
        act = sides[T]
        for side in (1, 2):
            if act == side and T >= ready[side] and inv[side] + Q <= CAP + EPS:
                if hit(rows, "bu" if side == 1 else "bd", b, strict):
                    inv[side] += Q; cash["buy"] += Q * b; cash["reb"] += REB * min(b, 1 - b) * Q; nfill += 1
                    if log is not None: log.append((T, "buy", side, b, Q))
                    ready[side] = T + REFRESH + 1
                    if ask[side] is None: ask[side] = T + REFRESH + 1; ask_sz[side] = min(Q, inv[side])
            if ask[side] is not None and T >= ask[side] and ask_sz[side] > 0:
                if hit(rows, "au" if side == 1 else "ad", a, strict):
                    n = min(ask_sz[side], inv[side])
                    inv[side] -= n; cash["sell"] += n * a; cash["reb"] += REB * min(a, 1 - a) * n; nfill += 1
                    if log is not None: log.append((T, "sell", side, a, n))
                    if inv[side] > EPS: ask[side] = T + REFRESH + 1; ask_sz[side] = min(Q, inv[side])
                    else: ask[side] = None; ask_sz[side] = 0.0
    m = min(inv[1], inv[2]); inv[1] -= m; inv[2] -= m; cash["merge"] += m
    held = dict(inv)
    up = s["up"] if up_override is None else up_override
    cash["settle"] += inv[1] * up + inv[2] * (1 - up)
    pnl = cash["sell"] + cash["merge"] + cash["settle"] + cash["reb"] - cash["buy"]
    sold = cash["sell"] / a
    return dict(pnl=pnl, nfill=nfill, held_up=held[1], held_dn=held[2], merged=m,
                rt=cash["sell"] - sold * b, mg=m * (1 - 2 * b), reb=cash["reb"],
                held_pnl=cash["settle"] - (held[1] + held[2]) * b, held_half=(held[1] + held[2]) * (0.5 - b))


# ------------------------------------------------------------------ 吃单
def buy_shares(p, rate):
    return (1.0 / p) * (1 - rate * min(p, 1 - p) / p)


def taker(s, side, rate=TAKER):
    if side is None: return None
    p = s["px"][side]
    if p is None or p > MAX_ASK + EPS: return None
    win = s["up"] if side == 1 else 1 - s["up"]
    return buy_shares(p, rate) * win - 1.0


# ------------------------------------------------------------------ 统计
def st(x, starts=None):
    x = np.asarray(x, float); n = len(x)
    if n < 3: return dict(n=n)
    m = x.mean(); sd = x.std(ddof=1); t = m / (sd / math.sqrt(n)) if sd > 0 else float("nan")
    out = dict(n=n, mean=float(m), sd=float(sd), t=float(t))
    if starts is not None:
        g = {}
        for v, s0 in zip(x, starts): g.setdefault(s0 // 86400, []).append(v - m)
        se = math.sqrt(sum(sum(v) ** 2 for v in g.values())) / n
        out["t_day"] = float(m / se) if se > 0 else float("nan")
    return out


def summarize(res, S):
    return dict(all=st([r["pnl"] for r in res], [s["start"] for s in S]),
                fills_per_slot=float(np.mean([r["nfill"] for r in res])),
                slots_with_fill=float(np.mean([r["nfill"] > 0 for r in res])),
                held_shares=float(np.mean([r["held_up"] + r["held_dn"] for r in res])),
                parts=dict(round_trip=float(np.mean([r["rt"] for r in res])), merge=float(np.mean([r["mg"] for r in res])),
                           held=float(np.mean([r["held_pnl"] for r in res])), rebate=float(np.mean([r["reb"] for r in res])),
                           held_at_half=float(np.mean([r["held_half"] for r in res]))))


def verdict(full, second, extra_mean):
    ok = full.get("t", -9) >= 3.8 and second.get("mean", -9) > 0 and second.get("t", -9) >= 2 and extra_mean > 0
    if ok: return "通过"
    if full.get("t", -9) >= 2 and second.get("mean", -9) > 0: return "待观察"
    return "失败"


def evaluate(S, BN, split):
    R = {}
    for nm in ("FLOW", "REV"):
        x = []
        for s in S:
            sd = flow_side(s, T_DEC) if nm == "FLOW" else rev_side(BN, s["start"], T_DEC)
            if sd is not None: x.append(float((sd == 1) == (s["up"] == 1.0)))
        n = len(x); h = float(np.mean(x)) if n else float("nan")
        R["signal_" + nm] = dict(n=n, same_dir=h, z=float((h - 0.5) / math.sqrt(0.25 / n)) if n else None)
    for code, kind in (("350_OF", "F"), ("351_OR", "R")):
        sides = [sides_of(s, BN, kind) for s in S]
        logs = [[] for _ in S]
        rc = [sim_os(s, sd, True, log=lg) for s, sd, lg in zip(S, sides, logs)]
        ro = [sim_os(s, sd, False) for s, sd in zip(S, sides)]
        f1 = [r["pnl"] for r, s in zip(rc, S) if s["start"] < split]
        f2 = [r["pnl"] for r, s in zip(rc, S) if s["start"] >= split]
        L = [x for lg in logs for x in lg]
        buys = [x for x in L if x[1] == "buy"]; sells = [x for x in L if x[1] == "sell"]
        R[code] = dict(cons=summarize(rc, S), opt=summarize(ro, S), first_half=st(f1), second_half=st(f2),
                       footprint=dict(buys=len(buys), sells=len(sells),
                                      buy_t_p10_50_90=[float(np.percentile([x[0] for x in buys], q)) for q in (10, 50, 90)] if buys else None,
                                      sell_t_p10_50_90=[float(np.percentile([x[0] for x in sells], q)) for q in (10, 50, 90)] if sells else None,
                                      seconds_with_side=float(np.mean([sum(v is not None for v in sd.values()) for sd in sides])),
                                      side_switches=float(np.mean([sum(1 for T in range(T_START + 2, T_STOP) if sd[T] != sd[T - 1]) for sd in sides]))))
        R[code]["verdict"] = verdict(R[code]["cons"]["all"], R[code]["second_half"], R[code]["opt"]["all"]["mean"])
    for code, kind in (("352_TF", "F"), ("353_TR", "R")):
        rows = []
        for s in S:
            sd = flow_side(s, T_DEC) if kind == "F" else rev_side(BN, s["start"], T_DEC)
            v = taker(s, sd)
            if v is not None: rows.append((v, taker(s, sd, 2 * TAKER), s["start"], s["px"][sd]))
        v = [x[0] for x in rows]; st_ = [x[2] for x in rows]
        R[code] = dict(all=st(v, st_), fee_x2=st([x[1] for x in rows]),
                       first_half=st([x[0] for x in rows if x[2] < split]), second_half=st([x[0] for x in rows if x[2] >= split]),
                       trades=len(rows), slots=len(S), avg_price=float(np.mean([x[3] for x in rows])) if rows else None,
                       hit_rate=float(np.mean([x[0] > 0 for x in rows])) if rows else None)
        R[code]["verdict"] = verdict(R[code]["all"], R[code]["second_half"], R[code]["fee_x2"].get("mean", -9))
    return R


def main_run():
    t0 = time.time()
    d = sys.argv[2]
    BN = load_binance(d); S, info = load_slots(d)
    print("main data", info, "%.0fs" % (time.time() - t0))
    R = dict(data=info, main=evaluate(S, BN, SPLIT_MAIN))
    for k in ("350_OF", "351_OR"):
        print(k, R["main"][k]["verdict"], json.dumps(R["main"][k]["cons"]["all"]), "opt", json.dumps(R["main"][k]["opt"]["all"]),
              "2nd", json.dumps(R["main"][k]["second_half"]))
    for k in ("352_TF", "353_TR"):
        print(k, R["main"][k]["verdict"], json.dumps(R["main"][k]["all"]), "fee2", json.dumps(R["main"][k]["fee_x2"]),
              "2nd", json.dumps(R["main"][k]["second_half"]))
    print("signals", R["main"]["signal_FLOW"], R["main"]["signal_REV"])
    del S, BN
    if len(sys.argv) > 3:
        d2 = sys.argv[3]
        BN = load_binance(d2); S, info2 = load_slots(d2)
        R["in_sample_info"] = info2
        R["in_sample"] = evaluate(S, BN, SPLIT_INS)
        print("in-sample", info2)
        for k in ("350_OF", "351_OR"): print(" ", k, json.dumps(R["in_sample"][k]["cons"]["all"]))
        for k in ("352_TF", "353_TR"): print(" ", k, json.dumps(R["in_sample"][k]["all"]))
    json.dump(R, open(os.path.join(OUT, "results94.json"), "w"), indent=1, ensure_ascii=False)
    print("done %.0fs" % (time.time() - t0))


# ------------------------------------------------------------------ 自检
def selftest():
    d = sys.argv[2]
    BN = load_binance(d); S, info = load_slots(d)
    M = {json.loads(l)["mid"]: json.loads(l) for l in open(os.path.join(d, "markets", "markets.jsonl")) if json.loads(l).get("mid")}
    rng = random.Random(94); log = []
    # 1. 未来函数
    bad_mm = bad_side = bad_rev = 0
    for s in rng.sample(S, 300):
        raw = read_rows(d, s["mid"])
        s2 = build(M[s["mid"]], [r for r in raw if r[0] < T_DEC * 1000])
        for kind in "FR":
            a = sim_os(s, sides_of(s, BN, kind), True)["pnl"]; b = sim_os(s2, sides_of(s2, BN, kind), True)["pnl"]
            bad_mm += abs(a - b) > 1e-12
        bad_side += flow_side(s, T_DEC) != flow_side(s2, T_DEC)
        c2 = BN["close"].copy(); c2[s["start"] + T_DEC - BN["t0"]:] = np.nan
        BN2 = dict(t0=BN["t0"], close=c2)
        bad_rev += rev_side(BN, s["start"], T_DEC) != rev_side(BN2, s["start"], T_DEC)
        bad_rev += sides_of(s, BN, "R") != sides_of(s, BN2, "R")
    log.append("1. 未来函数：300 期截掉 −5 秒及之后的成交，挂单两条规则的盈亏不一致 %d，吃单 FLOW 选边不一致 %d；"
               "币安数据截掉 −5 秒及之后，REV 选边（吃单和挂单每一秒）不一致 %d" % (bad_mm, bad_side, bad_rev))
    # 2. 另写一遍：直接从原始成交和原始 K 线重算
    raw_close = {}
    for f in sorted(os.listdir(os.path.join(d, "binance_1s"))):
        if not f.endswith(".zip"): continue
        z = zipfile.ZipFile(os.path.join(d, "binance_1s", f))
        for line in z.open(z.namelist()[0]).read().decode().splitlines():
            p = line.split(",")
            if p[0].isdigit():
                ts = int(p[0]); raw_close[ts // 1000000 if ts > 1e14 else ts // 1000] = float(p[4])
    def close_at(k):
        for j in range(k, k - 3600, -1):
            if j in raw_close: return raw_close[j]
        return None
    def simple(m, raw):
        start = m["start"]; up = 1.0 if m["res"] == "Up" else 0.0
        def flow(t):
            v = 0.0
            for ms, ix, q, p, sz in raw:
                if -300000 <= ms < t * 1000:
                    v += sz if ((ix == 1 and q == "B") or (ix == 2 and q == "A")) else -sz
            return 1 if v > 1e-9 else (2 if v < -1e-9 else None)
        def rev(t):
            c1 = close_at(start + t - 1); c0 = close_at(start + t - 301)
            if c1 is None or c0 is None: return None
            return 2 if c1 > c0 else (1 if c1 < c0 else None)
        out = {}
        for kind in "FR":
            inv = {1: 0.0, 2: 0.0}; money = 0.0
            nxt_bid = {1: -119, 2: -119}; ask_on = {1: None, 2: None}; ask_n = {1: 0.0, 2: 0.0}
            for T in range(-119, -5):
                rows = [(ix, q, p) for ms, ix, q, p, sz in raw if T * 1000 <= ms < (T + 1) * 1000]
                if not rows: continue
                side_now = flow(T - 1) if kind == "F" else rev(T - 1)
                for sd in (1, 2):
                    o = 3 - sd
                    if side_now == sd and T >= nxt_bid[sd] and inv[sd] + 10 <= 30 + 1e-9:
                        if any((ix == sd and q == "A" and p < 0.5 - 1e-9) or (ix == o and q == "B" and p > 0.5 + 1e-9) for ix, q, p in rows):
                            inv[sd] += 10; money -= 5.0; money += 0.005 * 0.5 * 10
                            nxt_bid[sd] = T + 3
                            if ask_on[sd] is None: ask_on[sd] = T + 3; ask_n[sd] = min(10, inv[sd])
                    if ask_on[sd] is not None and T >= ask_on[sd] and ask_n[sd] > 0:
                        if any((ix == sd and q == "B" and p > 0.52 + 1e-9) or (ix == o and q == "A" and p < 0.48 - 1e-9) for ix, q, p in rows):
                            n = min(ask_n[sd], inv[sd]); inv[sd] -= n; money += n * 0.52 + 0.005 * 0.48 * n
                            if inv[sd] > 1e-9: ask_on[sd] = T + 3; ask_n[sd] = min(10, inv[sd])
                            else: ask_on[sd] = None; ask_n[sd] = 0.0
            mg = min(inv[1], inv[2]); money += mg; inv[1] -= mg; inv[2] -= mg
            money += inv[1] * up + inv[2] * (1 - up)
            out["mm_" + kind] = money
            # 吃单
            sd = flow(-5) if kind == "F" else rev(-5)
            v = None
            if sd is not None:
                cand = {}
                for ms, ix, q, p, sz in raw:
                    if -4850 < ms <= -3000:
                        if sd == 1 and ((ix == 1 and q == "B") or (ix == 2 and q == "A")):
                            cand.setdefault(ms, []).append(p if ix == 1 else 1 - p)
                        if sd == 2 and ((ix == 1 and q == "A") or (ix == 2 and q == "B")):
                            cand.setdefault(ms, []).append(p if ix == 1 else 1 - p)
                if cand:
                    px = float(np.median(cand[min(cand)]))
                    if sd == 2: px = 1 - px
                    if px <= 0.52 + 1e-9:
                        sh = (1 / px) * (1 - 0.02 * min(px, 1 - px) / px)
                        v = sh * (up if sd == 1 else 1 - up) - 1
            out["tk_" + kind] = v
        return out
    bad2 = 0; n_tk = 0
    for s in rng.sample(S, 200):
        raw = read_rows(d, s["mid"]); o = simple(M[s["mid"]], raw)
        for kind in "FR":
            bad2 += abs(o["mm_" + kind] - sim_os(s, sides_of(s, BN, kind), True)["pnl"]) > 1e-9
            sd = flow_side(s, T_DEC) if kind == "F" else rev_side(BN, s["start"], T_DEC)
            v = taker(s, sd)
            if (v is None) != (o["tk_" + kind] is None) or (v is not None and abs(v - o["tk_" + kind]) > 1e-9): bad2 += 1
            n_tk += v is not None
    log.append("2. 另写一遍：200 期 × 4 条规则（其中吃单 %d 笔），不一致 %d" % (n_tk, bad2))
    # 3. 记账核对
    for code, kind in (("350_OF", "F"), ("351_OR", "R")):
        sides = [sides_of(s, BN, kind) for s in S]
        half = np.mean([sim_os(s, sd, True)["held_half"] for s, sd in zip(S, sides)])
        reps = []
        for k in range(50):
            r2 = random.Random(2000 + k)
            reps.append(np.mean([sim_os(s, sd, True, up_override=float(r2.random() < 0.5))["held_pnl"] for s, sd in zip(S, sides)]))
        reps = np.array(reps); se = reps.std(ddof=1) / math.sqrt(len(reps))
        log.append("3. 记账核对 %s：随机结算 50 次，留到结算部分平均 %+.4f（标准误 %.4f），按 0.5 估值 %+.4f，差 %.1f 个标准误" %
                   (code, reps.mean(), se, half, abs(reps.mean() - half) / se if se > 0 else float("nan")))
    txt = "\n".join(log); print(txt); open(os.path.join(OUT, "selftest94.log"), "w").write(txt + "\n")


if __name__ == "__main__":
    {"run": main_run, "selftest": selftest}[sys.argv[1]]()
