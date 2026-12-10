# -*- coding: utf-8 -*-
"""第九十三轮：predict.fun BTC 5 分钟盘开盘前挂单的模拟，按《事先登记_第九十三轮.md》。

只读本地数据（和第九十二轮同一份：data/markets/markets.jsonl、data/fills/*.json.gz），不联网、不下单。
用法：
  python mm93.py run [数据目录]       跑网格、两个检验、变体、诊断，写 results/
  python mm93.py selftest [数据目录]  登记的 3 项自检
"""
import os, sys, json, gzip, math, random, calendar, time, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "r92_btc5m_20261130", "data")
OUT = os.path.join(HERE, "results"); os.makedirs(OUT, exist_ok=True)
SPLIT = calendar.timegm((2026, 11, 23, 0, 0, 0))
REB = 0.25 * 0.02          # 返佣 = 25% × 2% × min(p, 1−p) × 股数
TAKER = 0.02
Q, CAP, REFRESH = 10.0, 30.0, 2
EPS = 1e-9


def load():
    M = [json.loads(l) for l in open(os.path.join(DATA, "markets", "markets.jsonl"))]
    M = [m for m in M if m.get("mid") and m.get("status") == "RESOLVED"]
    M.sort(key=lambda m: m["start"])
    S = []
    for m in M:
        p = os.path.join(DATA, "fills", "%d.json.gz" % m["mid"])
        if not os.path.exists(p): continue
        with gzip.open(p, "rt") as f: rows = json.load(f)["f"]
        pre = {}
        post = []
        for ms, ix, q, pr, sz in rows:
            if -300000 <= ms < 0: pre.setdefault(ms // 1000, []).append((ix, q, pr))
            elif 0 < ms <= 3000: post.append((ms, ix, q, pr))
        S.append(dict(start=m["start"], up=1.0 if m["res"] == "Up" else 0.0, pre=pre, post=post))
    return S


def hit(rows, kind, price, strict):
    """这一秒里有没有别人的吃单能吃到我们的单。kind: bu/bd（Up/Down 买单）、au/ad（Up/Down 卖单）"""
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


def open_bid(post, side):
    """开盘后 (0.15, 2.0] 秒里最早那一秒，别人卖这一边成交价的中位数（= 这一边的买一）"""
    by = {}
    for ms, ix, q, p in post:
        if ms <= 150 or ms > 2000: continue
        if side == 1 and ix == 1 and q == "A": by.setdefault(ms, []).append(p)
        elif side == 1 and ix == 2 and q == "B": by.setdefault(ms, []).append(1 - p)
        elif side == 2 and ix == 2 and q == "A": by.setdefault(ms, []).append(p)
        elif side == 2 and ix == 1 and q == "B": by.setdefault(ms, []).append(1 - p)
    if not by: return None
    return float(np.median(by[min(by)]))


def sim(s, b, sp, t0, t1, strict=True, exit_open=False, up_override=None, log=None):
    a = round(b + sp, 4)
    inv = {1: 0.0, 2: 0.0}
    cash = dict(buy=0.0, sell=0.0, merge=0.0, settle=0.0, reb=0.0, open_sell=0.0)
    # 每张单：生效秒、价格、数量
    bid = {1: t0 + 1, 2: t0 + 1}          # 买单从这一秒开始有效（None = 没挂）
    ask = {1: None, 2: None}; ask_sz = {1: 0.0, 2: 0.0}
    nfill = 0
    for T in range(t0 + 1, t1):
        rows = s["pre"].get(T)
        # 到时间该补的单（成交后 2 秒补，下一秒生效）在上一步已经写好生效秒
        if not rows: continue
        for side in (1, 2):
            if bid[side] is not None and T >= bid[side] and inv[side] + Q <= CAP + EPS:
                if hit(rows, "bu" if side == 1 else "bd", b, strict):
                    inv[side] += Q; cash["buy"] += Q * b; cash["reb"] += REB * min(b, 1 - b) * Q; nfill += 1
                    if log is not None: log.append((T, "buy", side, b, Q))
                    bid[side] = T + REFRESH + 1 if T + REFRESH < t1 else None
                    if ask[side] is None: ask[side] = T + REFRESH + 1; ask_sz[side] = min(Q, inv[side])
            if ask[side] is not None and T >= ask[side] and ask_sz[side] > 0:
                if hit(rows, "au" if side == 1 else "ad", a, strict):
                    n = min(ask_sz[side], inv[side])
                    inv[side] -= n; cash["sell"] += n * a; cash["reb"] += REB * min(a, 1 - a) * n; nfill += 1
                    if log is not None: log.append((T, "sell", side, a, n))
                    if inv[side] > EPS and T + REFRESH < t1:
                        ask[side] = T + REFRESH + 1; ask_sz[side] = min(Q, inv[side])
                    else:
                        ask[side] = None; ask_sz[side] = 0.0
            if bid[side] is None and T + REFRESH < t1 and inv[side] + Q <= CAP + EPS:
                pass
        # 库存降回上限以内时恢复买单
        for side in (1, 2):
            if bid[side] is None and inv[side] + Q <= CAP + EPS and T + REFRESH < t1:
                bid[side] = T + REFRESH + 1
    # 撤单、合并
    m = min(inv[1], inv[2])
    inv[1] -= m; inv[2] -= m; cash["merge"] += m
    held = dict(inv)
    up = s["up"] if up_override is None else up_override
    if exit_open:
        for side in (1, 2):
            if inv[side] > EPS:
                p = open_bid(s["post"], side)
                if p is not None:
                    cash["open_sell"] += inv[side] * p - TAKER * min(p, 1 - p) * inv[side]; inv[side] = 0.0
    cash["settle"] += inv[1] * up + inv[2] * (1 - up)
    pnl = cash["sell"] + cash["merge"] + cash["settle"] + cash["open_sell"] + cash["reb"] - cash["buy"]
    # 拆分：每股成本都是 b
    sold = cash["sell"] / a if a > 0 else 0.0
    return dict(pnl=pnl, nfill=nfill, held_up=held[1], held_dn=held[2], merged=m,
                rt=cash["sell"] - sold * b, mg=m * (1 - 2 * b), reb=cash["reb"],
                held_pnl=cash["settle"] + cash["open_sell"] - (held[1] + held[2]) * b,
                held_half=(held[1] + held[2]) * (0.5 - b))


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


GRID = list(itertools.product((0.48, 0.49, 0.50), (0.01, 0.02, 0.03), (-300, -180, -120), (-30, -10, -3)))


def summarize(res, slots):
    starts = [s["start"] for s in slots]
    return dict(all=st([r["pnl"] for r in res], starts),
                fills_per_slot=float(np.mean([r["nfill"] for r in res])),
                held_shares=float(np.mean([r["held_up"] + r["held_dn"] for r in res])),
                parts=dict(round_trip=float(np.mean([r["rt"] for r in res])), merge=float(np.mean([r["mg"] for r in res])),
                           held=float(np.mean([r["held_pnl"] for r in res])), rebate=float(np.mean([r["reb"] for r in res])),
                           held_at_half=float(np.mean([r["held_half"] for r in res]))))


def main_run():
    t0 = time.time()
    S = load(); tr = [s for s in S if s["start"] < SPLIT]; va = [s for s in S if s["start"] >= SPLIT]
    print("slots", len(S), "train", len(tr), "valid", len(va), "%.0fs" % (time.time() - t0))
    R = dict(grid=[])
    best = None
    for (b, sp, a0, a1) in GRID:
        rc = [sim(s, b, sp, a0, a1, True) for s in tr]
        ro = [sim(s, b, sp, a0, a1, False) for s in tr]
        row = dict(b=b, s=sp, t_start=a0, t_stop=a1, train_cons=st([r["pnl"] for r in rc]), train_opt=st([r["pnl"] for r in ro]),
                   train_fills=float(np.mean([r["nfill"] for r in rc])))
        R["grid"].append(row)
        if best is None or row["train_cons"]["mean"] > best["train_cons"]["mean"]: best = row
    print("grid done %.0fs; best on train:" % (time.time() - t0), best["b"], best["s"], best["t_start"], best["t_stop"], best["train_cons"])
    P1 = (best["b"], best["s"], best["t_start"], best["t_stop"])
    P2 = (0.50, 0.02, -300, -5)
    out = {}
    for name, P, sample in (("348_MM1", P1, va), ("349_MM2", P2, S)):
        rc = [sim(s, *P, True) for s in sample]
        ro = [sim(s, *P, False) for s in sample]
        re_ = [sim(s, *P, True, exit_open=True) for s in sample]
        half = len(sample) // 2
        d = dict(params=dict(b=P[0], s=P[1], t_start=P[2], t_stop=P[3]), cons=summarize(rc, sample), opt=summarize(ro, sample),
                 exit_open=summarize(re_, sample),
                 first_half=st([r["pnl"] for r in rc[:half]]), second_half=st([r["pnl"] for r in rc[half:]]))
        if name == "349_MM2":
            vv = [r for r, s in zip(rc, sample) if s["start"] >= SPLIT]
            tt = [r for r, s in zip(rc, sample) if s["start"] < SPLIT]
            d["train"] = st([r["pnl"] for r in tt]); d["valid"] = st([r["pnl"] for r in vv])
        out[name] = d
        print(name, json.dumps(d["cons"]["all"]), "opt", json.dumps(d["opt"]["all"]))
    R["tests"] = out
    R["best_train"] = best
    # 和他的成交特征比：MM2 保守成交的价格和时点
    logs = []
    for s in S[:4032:4]:
        lg = []; sim(s, *P2, True, log=lg); logs += lg
    R["footprint_MM2"] = dict(n=len(logs), buy_t=[float(np.percentile([x[0] for x in logs if x[1] == "buy"], q)) for q in (10, 50, 90)] if logs else None,
                              sell_t=[float(np.percentile([x[0] for x in logs if x[1] == "sell"], q)) for q in (10, 50, 90)] if any(x[1] == "sell" for x in logs) else None)
    json.dump(R, open(os.path.join(OUT, "results93.json"), "w"), indent=1)
    print("done %.0fs" % (time.time() - t0))


def selftest():
    S = load(); rng = random.Random(93); log = []
    R = json.load(open(os.path.join(OUT, "results93.json")))
    P1 = tuple(R["tests"]["348_MM1"]["params"][k] for k in ("b", "s", "t_start", "t_stop"))
    P2 = (0.50, 0.02, -300, -5)
    # 1. 截掉 t_stop 之后的数据，结果不变
    bad = 0
    for s in rng.sample(S, 300):
        for P in (P1, P2):
            s2 = dict(s); s2["pre"] = {T: v for T, v in s["pre"].items() if T < P[3]}
            a = sim(s, *P, True); c = sim(s2, *P, True)
            bad += abs(a["pnl"] - c["pnl"]) > 1e-12
    log.append("1. 未来函数：300 期 × 2 组参数截掉 t_stop 之后的数据，不一致 %d" % bad)
    # 2. 另写一遍：逐条成交、最简单的记账
    def simple(s, b, sp, t0, t1):
        a = b + sp; inv = [0.0, 0.0, 0.0]; money = 0.0
        bid_on = {1: t0 + 1, 2: t0 + 1}; ask_on = {1: None, 2: None}; ask_n = {1: 0.0, 2: 0.0}
        for T in range(t0 + 1, t1):
            rows = s["pre"].get(T, [])
            if not rows: continue
            for side in (1, 2):
                other = 3 - side
                if bid_on[side] is not None and T >= bid_on[side] and inv[side] + 10 <= 30 + 1e-9:
                    got = any((ix == side and q == "A" and p < b - 1e-9) or (ix == other and q == "B" and p > 1 - b + 1e-9) for ix, q, p in rows)
                    if got:
                        inv[side] += 10; money -= 10 * b; money += 0.005 * min(b, 1 - b) * 10
                        bid_on[side] = T + 3 if T + 2 < t1 else None
                        if ask_on[side] is None: ask_on[side] = T + 3; ask_n[side] = min(10, inv[side])
                if ask_on[side] is not None and T >= ask_on[side] and ask_n[side] > 0:
                    got = any((ix == side and q == "B" and p > a + 1e-9) or (ix == other and q == "A" and p < 1 - a - 1e-9) for ix, q, p in rows)
                    if got:
                        n = min(ask_n[side], inv[side]); inv[side] -= n; money += n * a + 0.005 * min(a, 1 - a) * n
                        if inv[side] > 1e-9 and T + 2 < t1: ask_on[side] = T + 3; ask_n[side] = min(10, inv[side])
                        else: ask_on[side] = None; ask_n[side] = 0.0
            for side in (1, 2):
                if bid_on[side] is None and inv[side] + 10 <= 30 + 1e-9 and T + 2 < t1: bid_on[side] = T + 3
        m = min(inv[1], inv[2]); money += m; inv[1] -= m; inv[2] -= m
        money += inv[1] * s["up"] + inv[2] * (1 - s["up"])
        return money
    bad2 = 0
    for s in rng.sample(S, 200):
        for P in (P1, P2):
            bad2 += abs(simple(s, *P) - sim(s, *P, True)["pnl"]) > 1e-9
    log.append("2. 另写一遍：200 期 × 2 组参数，不一致 %d" % bad2)
    # 3. 记账核对：结算换成随机硬币 50 次，留到结算部分的均值 vs 按 0.5 估值
    for name, P in (("MM1", P1), ("MM2", P2)):
        half = np.mean([sim(s, *P, True)["held_half"] for s in S])
        reps = []
        for k in range(50):
            r2 = random.Random(1000 + k)
            reps.append(np.mean([sim(s, *P, True, up_override=float(r2.random() < 0.5))["held_pnl"] for s in S]))
        reps = np.array(reps)
        se = reps.std(ddof=1) / math.sqrt(len(reps))
        log.append("3. 记账核对 %s：随机结算 50 次留到结算部分平均 %+.4f（标准误 %.4f），按 0.5 估值 %+.4f，差 %.1f 个标准误" %
                   (name, reps.mean(), se, half, abs(reps.mean() - half) / se if se > 0 else float("nan")))
    txt = "\n".join(log); print(txt); open(os.path.join(OUT, "selftest93.log"), "w").write(txt + "\n")


if __name__ == "__main__":
    {"run": main_run, "selftest": selftest}[sys.argv[1]]()
