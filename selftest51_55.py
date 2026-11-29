# -*- coding: utf-8 -*-
"""第五十一到五十五轮自检。用法：py selftest51_55.py [51 52 53 54 55]（不写就全做；公开仓库里没有的数据对应的轮次会跳过）"""
import csv, gzip, json, math, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
ok_all = True
def say(name, ok, detail):
    global ok_all
    ok_all &= bool(ok)
    print("%s  %s：%s" % ("通过" if ok else "没通过", name, detail), flush=True)
WHICH = [int(x) for x in sys.argv[1:]] or [51, 52, 53, 54, 55]
rng = np.random.default_rng(5155)

if 51 in WHICH:
    import r51 as O
    # 1) 最直白的循环从逐笔成交重算几周
    bad = n = 0
    for sp in O.SPECS:
        r, und, w = O.series(sp["cur"], sp["kind"])
        raw = []
        with gzip.open(os.path.join(O.DATA, "trades_%s.csv.gz" % sp["cur"]), "rt") as f:
            rd = csv.DictReader(f)
            for row in rd: raw.append(row)
        deliv = {row[0]: float(row[1]) for row in csv.reader(open(os.path.join(O.DATA, "delivery_%s.csv" % sp["cur"]))) if row[0][:2] == "20"}
        pick = w.sample(6, random_state=3)
        for exp, row in pick.iterrows():
            fri = str(row.friday.date()); day0 = pd.Timestamp(fri).timestamp()
            g = [x for x in raw if x["friday"] == fri and 8.5 <= (int(x["time_ms"]) / 1000.0 - day0) / 3600.0 < 12.5]
            idx = float(np.median([float(x["index_price"]) for x in g])); st = deliv[str(exp.date())]
            def leg(typ, direction, target):
                c = [x for x in g if x["type"] == typ and x["direction"] == direction]
                ks = sorted({float(x["strike"]) for x in c}); k = min(ks, key=lambda z: (abs(z - target), z))
                c = [x for x in c if float(x["strike"]) == k]
                amt = sum(float(x["amount"]) for x in c)
                return k, sum(float(x["price"]) * float(x["index_price"]) * float(x["amount"]) for x in c) / amt, c
            legs = []
            if sp["kind"] == "call": legs.append((-1, "C") + leg("C", "sell", idx * 1.05))
            if sp["kind"] in ("put", "rr"): legs.append((-1, "P") + leg("P", "sell", idx * 0.95))
            if sp["kind"] == "rr": legs.append((1, "C") + leg("C", "buy", idx * 1.05))
            used = [x for L in legs for x in L[4]]
            s0 = sum(float(x["index_price"]) * float(x["amount"]) for x in used) / sum(float(x["amount"]) for x in used)
            rr = 0.0
            for side, typ, k, prem, _ in legs:
                pay = max(st - k, 0.0) if typ == "C" else max(k - st, 0.0)
                rr += side * (pay - prem) / s0 - 0.00045
            n += 1; bad += int(abs(rr - row.r) > 1e-10)
    say("第五十一轮·逐笔成交重算", bad == 0, "6 个候选各抽 6 周，共 %d 周，不一致 %d 周" % (n, bad))
    # 2) 标的不动时，卖方的收益 = 权利金 − 费用（> −费用），而且卖看涨在大涨的周亏、卖看跌在大跌的周亏
    res = []
    for cur in ("BTC", "ETH"):
        c, p = O.weeks(cur, "call"), O.weeks(cur, "put")
        res.append((float(c[c.move < 0.015].r.min()) > -0.00046, float(p[p.move > -0.015].r.min()) > -0.00046,
                    float(c[c.move > 0.15].r.max()) < 0, float(p[p.move < -0.15].r.max()) < 0))
    say("第五十一轮·方向检查", all(all(x) for x in res), "涨幅不到 1.5%% 的周卖看涨都不亏（除了费用）、跌幅不到 1.5%% 的周卖看跌都不亏；涨超 15%% 的周卖看涨都亏、跌超 15%% 的周卖看跌都亏：%s" % res)

if 52 in WHICH or 53 in WHICH:
    import ev as E
    def alt_trade(t0, t1, d, cost=0.001):
        """另一种写法：直接读 CSV，逐天加资金费。"""
        out = []
        for sym in ("BTCUSDT", "ETHUSDT"):
            if sym not in alt_trade.px:
                with gzip.open(os.path.join(HERE, "data", "m30_%s.csv.gz" % sym), "rt") as f:
                    alt_trade.px[sym] = {int(r[0]): float(r[1]) for r in csv.reader(f) if r[0].isdigit()}
                fd = {}
                rows = list(csv.reader(open(os.path.join(HERE, "data", "funding_daily.csv")))); col = rows[0].index(sym)
                for r in rows[1:]:
                    if r[col] != "": fd[r[0]] = float(r[col])
                alt_trade.fd[sym] = fd
            a, b = int(t0.value // 10 ** 6), int(t1.value // 10 ** 6)
            p = alt_trade.px[sym]
            if a not in p or b not in p: return None
            f, day = 0.0, t0.normalize()
            while day < t1:
                lo, hi = max(t0, day), min(t1, day + pd.Timedelta(days=1))
                f += alt_trade.fd[sym].get(str(day.date()), 0.0) * ((hi - lo).total_seconds() / 86400.0); day += pd.Timedelta(days=1)
            out.append(d * (p[b] / p[a] - 1.0) - 2 * cost - d * f)
        return sum(out) / 2.0
    alt_trade.px, alt_trade.fd = {}, {}

if 52 in WHICH:
    import r52 as R
    last, other = R.fridays()
    okd = all(t.dayofweek == 4 and t.hour == 8 and (t + pd.Timedelta(days=7)).month != t.month for t in last) and not (set(last) & set(other)) and all(t.dayofweek == 4 for t in other)
    say("第五十二轮·事件时刻", okd and len(last) == 79, "%d 个到期日都是当月最后一个周五 08:00，其他周五 %d 个，两组没有重叠；前 3 个 %s" % (len(last), len(other), [str(t) for t in last[:3]]))
    bad = n = 0
    for sp in R.SPECS:
        ev = R.run(sp, last)
        for row in ev.itertuples():
            x = alt_trade(row.t + sp["a"] * R.H, row.t + sp["b"] * R.H, sp["d"]); n += 1; bad += int(x is None or abs(x - row.net) > 1e-9)
    say("第五十二轮·收益重算", bad == 0, "%d 笔，相差超过 1e-9 的 %d 笔（两种写法在资金费的时间折算上有 1e-11 量级的舍入差）" % (n, bad))
    ts = []
    allf = last + other
    for k in range(200):
        pick = [allf[i] for i in rng.choice(len(allf), 79, replace=False)]
        ts.append(E.tstat(R.run(R.SPECS[0], pick).gross - R.run(R.SPECS[0], other).gross.mean()))
    ts = np.array(ts)
    say("第五十二轮·随机日子", abs(ts.mean()) < 0.35 and 0.7 < ts.std() < 1.3, "随机挑 79 个周五当“到期日”200 次，减去其他周五平均后的 t：平均 %.2f，标准差 %.2f" % (ts.mean(), ts.std()))

if 53 in WHICH:
    import r53 as M
    okd, shown = True, []
    for s in ("CPIAUCSL", "PAYEMS"):
        for d in M.dates(s):
            R0 = M.at_0830(d)
            summer = pd.Timestamp(d.year, 3, 8) + pd.Timedelta(days=(6 - pd.Timestamp(d.year, 3, 8).dayofweek) % 7) <= d < pd.Timestamp(d.year, 11, 1) + pd.Timedelta(days=(6 - pd.Timestamp(d.year, 11, 1).dayofweek) % 7)
            okd &= (R0.hour, R0.minute) == ((12, 30) if summer else (13, 30)) and R0.normalize() == d and d.dayofweek < 5
        shown.append((s, str(M.at_0830(M.dates(s)[0])), str(M.at_0830(M.dates(s)[-1]))))
    d = M.dates("CPIAUCSL"); ctl = M.control_days(d, [1, 2, 3, 4]); evs = set(M.dates("CPIAUCSL")) | set(M.dates("PAYEMS"))
    okc = not (set(ctl) & evs) and all(t.dayofweek in (1, 2, 3, 4) for t in ctl) and all((t - pd.Timedelta(days=1)) not in evs and (t + pd.Timedelta(days=1)) not in evs for t in ctl)
    say("第五十三轮·事件时刻和对照日", okd and okc, "公布时刻：夏令时 12:30、冬令时 13:30 UTC，都是工作日；%d 个对照日里没有公布日和它们前后一天；首尾 %s" % (len(ctl), shown))
    bad = n = 0
    for sp in M.SPECS:
        ev = M.run(sp, M.dates(sp["series"]))
        for row in ev.itertuples():
            R0 = M.at_0830(row.t)
            if sp["kind"] == "pre":
                x = alt_trade(R0 - 24 * M.H, R0, 1)
            else:
                x = None                                  # 顺方向的两条在下面单独核对方向
            if x is not None:
                n += 1; bad += int(abs(x - row.net) > 1e-9)
    say("第五十三轮·收益重算（公布前做多的两条）", bad == 0, "%d 笔，相差超过 1e-9 的 %d 笔" % (n, bad))
    # 顺方向的两条：方向用“下一根开盘 − 这一根开盘”再判一遍，统计有多少次和主程序（用这一根的收盘）不同
    diff = tot = 0
    for s in ("CPIAUCSL", "PAYEMS"):
        for d0 in M.dates(s):
            R0 = M.at_0830(d0)
            for sym in ("BTCUSDT", "ETHUSDT"):
                p = E.px(sym)
                if R0 in p.index and R0 + M.M30 in p.index:
                    tot += 1; diff += int(np.sign(p.c[R0] - p.o[R0]) != np.sign(p.o[R0 + M.M30] - p.o[R0]))
    say("第五十三轮·头 30 分钟的方向", diff <= 0.03 * tot, "用这一根的收盘判和用下一根的开盘判，%d 次里不同的 %d 次" % (tot, diff))

if 54 in WHICH:
    import r54 as N, common as G
    bad = 0; detail = []
    for sp in N.SPECS:
        dec, ret = N.positions(sp["kind"])
        # 截短：只留到 2024-06-30 的数据重算，之前的仓位必须一样
        old = N.END; N.END = pd.Timestamp("2024-06-30")
        o_nas, o_daily = N.nasdaq, N.daily
        N.nasdaq = lambda: o_nas().loc[:"2024-06-30"]; N.daily = lambda name: o_daily(name).loc[:"2024-06-30"]
        d2, _ = N.positions(sp["kind"]); N.END, N.nasdaq, N.daily = old, o_nas, o_daily
        same = (dec.reindex(d2.index) == d2).all(); bad += int(not same)
        # 逐日循环重算仓位
        px = N.daily("spot_BTCUSDT").loc[:N.END]; days = list(px.index[1:]); mine = {}
        if sp["kind"] in ("N1", "N2"):
            n = N.nasdaq(); dts, vals = list(n.index), n.values.tolist()
            import bisect
            for t in days:
                i = bisect.bisect_right(dts, t - pd.Timedelta(days=1)) - 1
                if sp["kind"] == "N1": v = float(vals[i] > vals[i - 1]) if i >= 1 else None
                else: v = float(vals[i] > sum(vals[i - 49:i + 1]) / 50.0) if i >= 49 else None
                if v is not None and t >= pd.Timestamp("2017-09-01"): mine[t] = v
        else:
            g = N.daily("spot_PAXGUSDT")
            for t in days:
                a, b = t - pd.Timedelta(days=91), t - pd.Timedelta(days=181)
                if a in g.index and b in g.index and t - pd.Timedelta(days=1) in g.index: mine[t] = float(g[a] / g[b] - 1.0 > 0)
        pos = dec.shift(1).dropna()                      # dec[t−1] 就是第 t 天的仓位
        cmpd = [(t, v) for t, v in pos.items()]
        diff = sum(1 for t, v in cmpd if mine.get(t) != v)
        bad += int(diff > 0); detail.append((sp["id"], len(d2), bool(same), len(cmpd), diff))
    say("第五十四轮·仓位（截短后不变、逐日循环重算）", bad == 0, "（候选，截短后的天数，截短后一致，比较的天数，不一致的天数）%s" % detail)
    dec, ret = N.positions("N2"); ts = []
    for k in range(200):
        fake = pd.Series(np.roll(dec.values, int(rng.integers(200, len(dec) - 200))), index=dec.index)
        net = G.net_returns(fake, ret, 0.0).iloc[1:]; ts.append(G.ols_alpha(net, ret.iloc[1:])[2])
    ts = np.array(ts)
    say("第五十四轮·随机仓位", abs(ts.mean()) < 0.4, "把 N2 的仓位随机错开 200 次，择时超额的 t：平均 %.2f，标准差 %.2f" % (ts.mean(), ts.std()))

if 55 in WHICH:
    import r55 as C
    coins = [s["coin"] for s in C.SPECS]
    bad = n = 0; near = []
    for coin in sorted(set(coins)):
        T = C.trades(coin)
        for k in (3, 17):
            row = T.iloc[k]
            def close(path, day):
                for r in csv.reader(open(os.path.join(HERE, "data", path + ".csv"))):
                    if r[0].isdigit() and pd.to_datetime(int(r[0]), unit="ms") == day: return float(r[4])
            e = C.EXP[k]
            S0, S1 = close("spot_%sUSDT" % coin, row.t_in), close("spot_%sUSDT" % coin, row.t_out)
            F0, F1 = close("cm/%sUSD_%s" % (coin, e), row.t_in), close("cm/%sUSD_%s" % (coin, e), row.t_out)
            ret = S1 * F0 / (F1 * S0) - 1 - 0.004
            n += 1; bad += int(abs(ret - row.ret) > 1e-12 or row.t_in != pd.Timestamp("20" + C.EXP[k - 1]) or row.t_out != pd.Timestamp("20" + e) - pd.Timedelta(days=1))
        z = T.copy(); z["F0"] = z.S0; z["F1"] = z.S1
        flat = (z.S1 * z.F0 / (z.F1 * z.S0) - 1 - 0.004)
        bad += int((flat + 0.004).abs().max() > 1e-12)
        near.append((coin, float(T.basis_ann.mean()), float(T.coins_min.min()), float(T.exit_gap.abs().max())))
    say("第五十五轮·手算两个季度、没有价差时等于负的成本", bad == 0, "%d 笔手算一致；（币，进场年化价差平均，持有期间最少剩下的币，平仓时合约和现货最多差多少）%s" % (n, [(a, round(b, 4), round(c, 3), round(d, 4)) for a, b, c, d in near]))
    p38 = os.path.join(HERE, "不公开的第三十八轮结果.csv")          # 公开仓库里没有，这一项会跳过
    if os.path.exists(p38) and "BTC" in coins:
        U = pd.read_csv(p38, parse_dates=["expiry"]); U = U[U.coin == "BTCUSDT"].set_index("expiry").basis_ann
        Cb = C.trades("BTC").set_index("expiry").basis_ann
        j = pd.concat([U, Cb], axis=1, keys=["u", "c"]).dropna()
        say("第五十五轮·和第三十八轮 U 本位的价差比", j.corr().iloc[0, 1] > 0.9, "%d 个共同的季度，进场年化价差的相关系数 %.3f，平均相差 %.4f" % (len(j), j.corr().iloc[0, 1], float((j.c - j.u).mean())))

print("全部通过" if ok_all else "有没通过的项")
sys.exit(0 if ok_all else 1)
