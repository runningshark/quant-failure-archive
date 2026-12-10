# -*- coding: utf-8 -*-
"""第九十二轮回测引擎：predict.fun BTC 5 分钟涨跌盘，按《事先登记_第九十二轮.md》。

只读本地数据（data/markets、data/fills、data/binance_1s），不联网、不下单。
用法：
  python engine92.py run        跑 6 条规则 + 压力 + 变体 + 对照 + 开盘前测量，写 results/
  python engine92.py selftest   登记的 3 项自检
"""
import os, sys, json, gzip, math, zipfile, random, calendar, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "results")
os.makedirs(OUT, exist_ok=True)

FEE = 0.02
SPLIT_DAY = calendar.timegm((2026, 11, 23, 0, 0, 0))      # 验证段从 11-23 开始
D3_FIRST = calendar.timegm((2026, 11, 19, 0, 0, 0))       # D3 从第 4 天开始交易
D3_SPLIT = calendar.timegm((2026, 11, 25, 0, 0, 0))


def phi(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


# ------------------------------------------------------------------ 数据
def load_binance():
    """返回 dict: 秒(unix) -> (close, volume, taker_buy_volume)。用 numpy 数组按秒索引。"""
    t0 = calendar.timegm((2026, 11, 15, 0, 0, 0)); n = 16 * 86400
    close = np.full(n, np.nan); vol = np.zeros(n); tbv = np.zeros(n)
    for f in sorted(os.listdir(os.path.join(D, "binance_1s"))):
        if not f.endswith(".zip"): continue
        try: z = zipfile.ZipFile(os.path.join(D, "binance_1s", f))
        except Exception: continue
        for line in z.open(z.namelist()[0]).read().decode().splitlines():
            p = line.split(",")
            ts = int(p[0]); ts = ts // 1000000 if ts > 1e14 else ts // 1000
            i = ts - t0
            if 0 <= i < n:
                close[i] = float(p[4]); vol[i] = float(p[5]); tbv[i] = float(p[9])
    # 缺秒用上一秒收盘补（成交量记 0）
    last = np.nan
    for i in range(n):
        if np.isnan(close[i]): close[i] = last
        else: last = close[i]
    return dict(t0=t0, close=close, vol=vol, tbv=tbv)


def load_markets():
    M = [json.loads(l) for l in open(os.path.join(D, "markets", "markets.jsonl"))]
    M = [m for m in M if m.get("mid") and m.get("status") == "RESOLVED" and m.get("sp")]
    M.sort(key=lambda m: m["start"])
    return M


def load_fills(mid):
    p = os.path.join(D, "fills", "%d.json.gz" % mid)
    if not os.path.exists(p): return None
    with gzip.open(p, "rt") as f: d = json.load(f)
    return d["f"]


def books(fills):
    """把成交拆成 Up 卖一样本和 Up 买一样本。接口的成交时间只精确到整秒，同一秒里的先后不知道，
    所以每一秒取这一秒里所有样本的中位数（买、卖、Up、Down 对称）。返回每秒一个值的有序数组。"""
    ask, bid = {}, {}
    for ms, ix, q, p, s in fills:
        if ix == 1 and q == "B": ask.setdefault(ms, []).append(p)          # 吃单买 Up
        elif ix == 2 and q == "A": ask.setdefault(ms, []).append(1 - p)    # 吃单卖 Down = 吃 Up 的卖一
        elif ix == 1 and q == "A": bid.setdefault(ms, []).append(p)        # 吃单卖 Up
        elif ix == 2 and q == "B": bid.setdefault(ms, []).append(1 - p)    # 吃单买 Down = 吃 Up 的买一
    ka = sorted(ask); kb = sorted(bid)
    return dict(ask_ms=np.array(ka, dtype=np.int64), ask_p=np.array([float(np.median(ask[k])) for k in ka]),
                bid_ms=np.array(kb, dtype=np.int64), bid_p=np.array([float(np.median(bid[k])) for k in kb]))


def first_in(ms_arr, p_arr, lo_ms, hi_ms):
    """(lo, hi] 里最早那一秒的价格（这一秒的中位数）"""
    i = np.searchsorted(ms_arr, lo_ms, side="right")
    if i < len(ms_arr) and ms_arr[i] <= hi_ms: return float(p_arr[i])
    return None


def exec_buy(bk, side, t, lag):
    lo, hi = int(t * 1000 + lag[0] * 1000), int(t * 1000 + lag[1] * 1000)
    if side == 1:
        return first_in(bk["ask_ms"], bk["ask_p"], lo, hi)
    b = first_in(bk["bid_ms"], bk["bid_p"], lo, hi)
    return None if b is None else 1 - b


def exec_sell(bk, side, t, lag):
    lo, hi = int(t * 1000 + lag[0] * 1000), int(t * 1000 + lag[1] * 1000)
    if side == 1:
        return first_in(bk["bid_ms"], bk["bid_p"], lo, hi)
    a = first_in(bk["ask_ms"], bk["ask_p"], lo, hi)
    return None if a is None else 1 - a


def fee_c(p, rate):
    return rate * min(p, 1 - p)


def buy_shares(p, rate):
    return (1.0 / p) * (1 - rate * min(p, 1 - p) / p)


def sell_proceeds(n, b, rate):
    return n * b - rate * min(b, 1 - b) * n


# ------------------------------------------------------------------ 特征
class Slot:
    def __init__(self, m, BN, fills):
        self.m = m; self.start = m["start"]; self.S0 = float(m["sp"])
        self.up_won = 1.0 if m["res"] == "Up" else 0.0
        i0 = self.start - BN["t0"]
        self.BN = BN; self.i0 = i0
        c = BN["close"][i0 - 1801:i0]
        r = np.diff(np.log(c))
        self.sig = float(np.nanstd(r)) if np.isfinite(r).sum() > 100 else float("nan")
        self.bk = books(fills)

    def S(self, t):
        """[t−1, t) 那一秒的收盘价"""
        return float(self.BN["close"][self.i0 + int(t) - 1])

    def z(self, t):
        tau = 300 - t
        if tau <= 0 or not (self.sig > 0): return None
        return math.log(self.S(t) / self.S0) / (self.sig * math.sqrt(tau))

    def P(self, t):
        z = self.z(t)
        return None if z is None else phi(z)

    def feats(self, t):
        z = self.z(t)
        if z is None: return None
        out = [z]
        for w in (10, 30, 60):
            a, b = self.S(t), self.S(t - w)
            out.append(math.log(a / b) / (self.sig * math.sqrt(w)))
        for w in (10, 30):
            lo, hi = self.i0 + int(t) - w, self.i0 + int(t)
            v = self.BN["vol"][lo:hi].sum(); tb = self.BN["tbv"][lo:hi].sum()
            out.append(0.0 if v <= 0 else (2 * tb - v) / v)
        out.append(t / 300.0)
        return out


# ------------------------------------------------------------------ 逻辑回归（L2，C=1）
def fit_logit(X, y, C=1.0, iters=50):
    mu = X.mean(0); sd = X.std(0); sd[sd == 0] = 1
    Z = (X - mu) / sd
    Z = np.hstack([np.ones((len(Z), 1)), Z])
    w = np.zeros(Z.shape[1]); lam = np.ones(Z.shape[1]) / C; lam[0] = 0
    for _ in range(iters):
        p = 1 / (1 + np.exp(-Z @ w))
        g = Z.T @ (p - y) + lam * w
        H = (Z * (p * (1 - p))[:, None]).T @ Z + np.diag(lam)
        step = np.linalg.solve(H, g)
        w -= step
        if np.max(np.abs(step)) < 1e-8: break
    return dict(w=w, mu=mu, sd=sd)


def pred_logit(mod, x):
    z = (np.array(x) - mod["mu"]) / mod["sd"]
    return float(1 / (1 + math.exp(-(mod["w"][0] + z @ mod["w"][1:]))))


# ------------------------------------------------------------------ 规则
def run_rule(sl, rule, rate=FEE, lag=(0.15, 2.0), thr=None, zthr=None, model=None, coin=None):
    """返回 None（不进场）或一笔交易的 dict"""
    P = (lambda t: sl.P(t)) if model is None else (lambda t: (None if sl.feats(t) is None else pred_logit(model, sl.feats(t))))
    if rule in ("D1", "D2", "D3"):
        grid = range(30, 151, 5); band = (0.45, 0.55); th = 0.03 if thr is None else thr
    elif rule == "S1":
        grid = range(30, 241, 5); band = (0.50, 0.70); th = None
    elif rule == "F1":
        grid = range(5, 296, 5); band = (0.0, 1.0); th = 0.02 if thr is None else thr
    elif rule == "L1":
        grid = range(270, 299, 1); band = (0.0, 0.97); th = 0.03 if thr is None else thr
    else:
        raise ValueError(rule)
    entry = None
    for t in grid:
        p = P(t)
        if p is None: continue
        if coin is not None:                       # 对照：方向抛硬币，只看价格带
            side = coin
            a = exec_buy(sl.bk, side, t, lag)
            if a is not None and band[0] <= a <= band[1]:
                entry = (t, side, a, p if side == 1 else 1 - p); break
            continue
        if rule == "S1":
            S, S0 = sl.S(t), sl.S0
            if S == S0: continue
            side = 1 if S > S0 else 2
            zz = sl.z(t)
            if zz is None or abs(zz) < (0.5 if zthr is None else zthr): continue
            a = exec_buy(sl.bk, side, t, lag)
            if a is not None and band[0] <= a <= band[1]:
                entry = (t, side, a, p if side == 1 else 1 - p); break
            continue
        side = 1 if p >= 0.5 else 2
        ps = max(p, 1 - p)
        a = exec_buy(sl.bk, side, t, lag)
        if a is None or not (band[0] <= a <= band[1]): continue
        if ps - a - fee_c(a, rate) >= th:
            entry = (t, side, a, ps); break
    if entry is None: return None
    t, side, a, ps = entry
    n = buy_shares(a, rate)
    won = sl.up_won if side == 1 else 1 - sl.up_won
    tr = dict(start=sl.start, t=t, side=side, ask=a, p=ps, n=n, won=won, exit="hold", exit_t=None, bid=None)
    payoff = n * won
    if rule in ("D2", "D3") and coin is None:
        tt = t + 15
        while tt <= 270:
            p = P(tt)
            if p is not None:
                pheld = p if side == 1 else 1 - p
                if pheld < 0.52:
                    b = exec_sell(sl.bk, side, tt, lag)
                    if b is not None:
                        payoff = sell_proceeds(n, b, rate)
                        tr.update(exit="scratch", exit_t=tt, bid=b)
                        break
            tt += 15
    tr["ret"] = payoff - 1.0
    return tr


# ------------------------------------------------------------------ 统计
def stats(trs):
    r = np.array([x["ret"] for x in trs])
    n = len(r)
    if n < 3: return dict(n=n)
    m = r.mean(); sd = r.std(ddof=1); t = m / (sd / math.sqrt(n)) if sd > 0 else float("nan")
    # 按天聚类
    days = {}
    for x in trs: days.setdefault(x["start"] // 86400, []).append(x["ret"] - m)
    se_c = math.sqrt(sum(sum(v) ** 2 for v in days.values())) / n
    return dict(n=n, mean=m, t=t, t_day=m / se_c if se_c > 0 else float("nan"), win=float(np.mean([x["won"] for x in trs])),
                avg_ask=float(np.mean([x["ask"] for x in trs])), scratch=float(np.mean([x["exit"] == "scratch" for x in trs])))


def halves(trs, split):
    a = [x for x in trs if x["start"] < split]; b = [x for x in trs if x["start"] >= split]
    return stats(a), stats(b)


# ------------------------------------------------------------------ 主程序
def build_slots(BN, M, limit=None):
    out = []
    for m in M[:limit]:
        f = load_fills(m["mid"])
        if f is None: continue
        sl = Slot(m, BN, f)
        if not (sl.sig > 0): continue
        out.append(sl)
    return out


def train_models(slots):
    """逐日向前：第 d 天的模型只用 d 之前的天。返回 {day: model}"""
    days = sorted({s.start // 86400 for s in slots})
    rows = {}
    for s in slots:
        X = []
        for t in range(30, 151, 5):
            f = s.feats(t)
            if f is not None: X.append(f)
        rows.setdefault(s.start // 86400, []).append((np.array(X), s.up_won))
    models = {}
    for d in days:
        if d * 86400 < D3_FIRST: continue
        Xs, ys = [], []
        for dd in days:
            if dd >= d: break
            for X, y in rows.get(dd, []):
                Xs.append(X); ys.append(np.full(len(X), y))
        if not Xs: continue
        models[d] = fit_logit(np.vstack(Xs), np.concatenate(ys))
    return models


def run_all(slots, models, rate=FEE, lag=(0.15, 2.0), thr_shift=0.0, zthr=None, coin_seed=None):
    res = {}
    rng = random.Random(coin_seed) if coin_seed is not None else None
    coins = {s.start: (rng.choice([1, 2]) if rng else None) for s in slots}
    for rule in ("D1", "D2", "D3", "S1", "F1", "L1"):
        base = {"D1": 0.03, "D2": 0.03, "D3": 0.03, "F1": 0.02, "L1": 0.03}.get(rule)
        thr = None if base is None else base + thr_shift
        trs = []
        for s in slots:
            mod = None
            if rule == "D3":
                mod = models.get(s.start // 86400)
                if mod is None: continue
            tr = run_rule(s, rule, rate=rate, lag=lag, thr=thr, zthr=zthr, model=mod, coin=coins[s.start])
            if tr: trs.append(tr)
        res[rule] = trs
    return res


def preopen(slots):
    out = dict(slots=len(slots), le48=0, le49=0, shares48=0.0, shares49=0.0)
    for s in slots:
        f48 = f49 = False
        for t in range(-290, -4, 5):
            for side in (1, 2):
                a = exec_buy(s.bk, side, t, (0.15, 2.0))
                if a is None: continue
                if a <= 0.48: f48 = True
                if a <= 0.49: f49 = True
        out["le48"] += f48; out["le49"] += f49
    return out


def settlement_check(slots):
    agree = 0; n = 0; diffs = []
    for s in slots:
        S0 = s.S(0); S1 = s.S(300)
        bn_up = 1.0 if S1 > S0 else 0.0
        agree += (bn_up == s.up_won); n += 1
        diffs.append(s.S0 - S0)
    d = np.array(diffs)
    return dict(n=n, binance_agree=agree / n, startprice_minus_binance_med=float(np.median(d)),
                abs_p90=float(np.percentile(np.abs(d), 90)))


def main_run():
    t0 = time.time()
    BN = load_binance(); M = load_markets()
    slots = build_slots(BN, M)
    print("slots", len(slots), "of", len(M), "%.0fs" % (time.time() - t0))
    models = train_models(slots)
    R = {}
    R["settlement"] = settlement_check(slots)
    R["preopen"] = preopen(slots)
    main = run_all(slots, models)
    R["main"] = {k: stats(v) for k, v in main.items()}
    R["halves"] = {}
    for k, v in main.items():
        a, b = halves(v, D3_SPLIT if k == "D3" else SPLIT_DAY)
        R["halves"][k] = dict(train=a, valid=b)
    R["fee_x2"] = {k: stats(v) for k, v in run_all(slots, models, rate=0.04).items()}
    R["slow_1s"] = {k: stats(v) for k, v in run_all(slots, models, lag=(1.0, 3.0)).items()}
    R["thr_minus"] = {k: stats(v) for k, v in run_all(slots, models, thr_shift=-0.01, zthr=0.3).items()}
    R["thr_plus"] = {k: stats(v) for k, v in run_all(slots, models, thr_shift=+0.01, zthr=0.8).items()}
    R["coin"] = {k: stats(v) for k, v in run_all(slots, models, coin_seed=92).items()}
    R["models"] = {str(d): dict(w=m["w"].round(4).tolist()) for d, m in models.items()}
    json.dump(R, open(os.path.join(OUT, "results92.json"), "w"), indent=1)
    with open(os.path.join(OUT, "trades92_main.json"), "w") as f:
        json.dump({k: v for k, v in main.items()}, f)
    print(json.dumps(R["main"], indent=1))
    print("done %.0fs" % (time.time() - t0))


if __name__ == "__main__":
    if sys.argv[1] == "run": main_run()


# ------------------------------------------------------------------ 不看收益的试跑（只数进场）
def main_dry(limit=None):
    BN = load_binance(); M = load_markets()
    slots = build_slots(BN, M, limit)
    models = train_models(slots)
    res = run_all(slots, models)
    print("slots", len(slots), "models", len(models))
    for k, v in res.items():
        if not v: print(k, "0 entries"); continue
        print("%-3s entries %4d  avg t %5.1f  avg ask %.3f  Up share %.2f  scratch share %.2f" % (
            k, len(v), np.mean([x["t"] for x in v]), np.mean([x["ask"] for x in v]),
            np.mean([x["side"] == 1 for x in v]), np.mean([x["exit"] == "scratch" for x in v])))
    print("settlement", settlement_check(slots))


# ------------------------------------------------------------------ 自检
def selftest():
    BN = load_binance(); M = load_markets()
    slots = build_slots(BN, M)
    models = train_models(slots)
    main = run_all(slots, models)
    rng = random.Random(7)
    by_start = {s.start: s for s in slots}
    log = []
    # 1. 未来函数：把数据截到决策窗口结束，重算必须一致
    bad = 0; checked = 0
    pairs = [(k, tr) for k, v in main.items() for tr in v]
    for k, tr in rng.sample(pairs, min(200, len(pairs))):
        s = by_start[tr["start"]]
        t_end = (tr["exit_t"] if tr["exit"] == "scratch" else tr["t"])
        cut_ms = int(t_end * 1000 + 2000)
        f = [r for r in load_fills(s.m["mid"]) if r[0] <= cut_ms]
        BN2 = dict(BN); c2 = BN["close"].copy(); v2 = BN["vol"].copy(); b2 = BN["tbv"].copy()
        i_cut = s.start - BN["t0"] + int(t_end)
        c2[i_cut:] = np.nan; v2[i_cut:] = 0; b2[i_cut:] = 0
        BN2.update(close=c2, vol=v2, tbv=b2)
        s2 = Slot(s.m, BN2, f)
        mod = models.get(s.start // 86400) if k == "D3" else None
        tr2 = run_rule(s2, k, model=mod)
        checked += 1
        same = tr2 is not None and tr2["t"] == tr["t"] and tr2["side"] == tr["side"] and abs(tr2["ask"] - tr["ask"]) < 1e-12 \
            and tr2["exit"] == tr["exit"] and tr2["exit_t"] == tr["exit_t"]
        if tr["exit"] == "hold" and k in ("D2", "D3"):
            same = tr2 is not None and tr2["t"] == tr["t"] and tr2["side"] == tr["side"]   # 拿到结算的，截断后本来就看不到之后的刮单判断
        bad += (not same)
    log.append("1. 未来函数：%d 笔截断重算，不一致 %d" % (checked, bad))
    # 2. 另写一遍：循环找成交、算份数和收益
    bad2 = 0; n2 = 0
    for k, tr in rng.sample(pairs, min(200, len(pairs))):
        s = by_start[tr["start"]]
        rows = load_fills(s.m["mid"])
        def first(side, t, buy):
            lo, hi = t * 1000 + 150, t * 1000 + 2000
            best_ms = None; ps = []
            for ms, ix, q, p, sz in rows:
                if ms <= lo: continue
                if ms > hi: break
                if best_ms is not None and ms != best_ms: break
                # 用 Up 的卖一 / 买一样本，最后按方向换算
                if buy == (side == 1):   # 需要 Up 的卖一
                    if ix == 1 and q == "B": v = p
                    elif ix == 2 and q == "A": v = 1 - p
                    else: continue
                else:                    # 需要 Up 的买一
                    if ix == 1 and q == "A": v = p
                    elif ix == 2 and q == "B": v = 1 - p
                    else: continue
                best_ms = ms; ps.append(v)
            if not ps: return None
            ps.sort(); k = len(ps)
            med = ps[k // 2] if k % 2 else (ps[k // 2 - 1] + ps[k // 2]) / 2
            return med if side == 1 else 1 - med
        a = first(tr["side"], tr["t"], True)
        n = (1 / a) * (1 - 0.02 * min(a, 1 - a) / a)
        if tr["exit"] == "scratch":
            b = first(tr["side"], tr["exit_t"], False)
            pay = n * b - 0.02 * min(b, 1 - b) * n
        else:
            win = (s.m["res"] == "Up") if tr["side"] == 1 else (s.m["res"] == "Down")
            pay = n * (1.0 if win else 0.0)
        n2 += 1
        if abs((pay - 1) - tr["ret"]) > 1e-9 or abs(a - tr["ask"]) > 1e-12: bad2 += 1
    log.append("2. 另写一遍：%d 笔，不一致 %d" % (n2, bad2))
    # 3. 安慰剂：结算换成随机硬币
    rng3 = random.Random(3); ts = {}
    for rep in range(20):
        for s in slots: s.up_won = float(rng3.random() < 0.5)
        r = run_all(slots, models)
        for k, v in r.items(): ts.setdefault(k, []).append(stats(v).get("t", float("nan")))
    for s in slots: s.up_won = 1.0 if s.m["res"] == "Up" else 0.0
    for k, v in ts.items():
        v = np.array(v); log.append("3. 安慰剂 %s：20 次随机结算，t 平均 %+.2f、标准差 %.2f、|t|≥2 的 %d 次" % (k, np.nanmean(v), np.nanstd(v), int(np.sum(np.abs(v) >= 2))))
    txt = "\n".join(log); print(txt)
    open(os.path.join(OUT, "selftest92.log"), "w").write(txt + "\n")


if __name__ == "__main__" and sys.argv[1] in ("dry", "selftest"):
    if sys.argv[1] == "dry": main_dry(int(sys.argv[2]) if len(sys.argv) > 2 else None)
    else: selftest()
