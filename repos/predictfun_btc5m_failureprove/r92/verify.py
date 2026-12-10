# -*- coding: utf-8 -*-
"""第九十二轮核对脚本：
1. 用 trades92_main.json 里的逐笔收益重算 6 条规则的均值和 t，必须和 results92.json 一致；
2. 如果 data/fills 和 data/binance_1s 在，随机抽 50 期用 engine92 从原始数据重跑，逐笔必须一致。
用法：python verify.py
"""
import os, json, math, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "results", "results92.json")))
T = json.load(open(os.path.join(HERE, "results", "trades92_main.json")))
ok = True
for k, v in T.items():
    r = [x["ret"] for x in v]; n = len(r); m = sum(r) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in r) / (n - 1)); t = m / (sd / math.sqrt(n))
    same = n == R["main"][k]["n"] and abs(m - R["main"][k]["mean"]) < 1e-12 and abs(t - R["main"][k]["t"]) < 1e-9
    ok &= same
    print("%-3s n %4d  每笔 %+.4f  t %+.2f  %s" % (k, n, m, t, "一致" if same else "不一致"))
if os.path.isdir(os.path.join(HERE, "data", "fills")) and os.path.isdir(os.path.join(HERE, "data", "binance_1s")):
    sys.path.insert(0, HERE); sys.argv = [sys.argv[0], "none"]
    import engine92 as E
    BN = E.load_binance(); M = E.load_markets()
    slots = E.build_slots(BN, M); models = E.train_models(slots)
    by = {s.start: s for s in slots}
    rng = random.Random(2026)
    pick = rng.sample(sorted(by), 50); bad = 0; cnt = 0
    for k, v in T.items():
        idx = {x["start"]: x for x in v}
        for st in pick:
            s = by[st]
            mod = models.get(st // 86400) if k == "D3" else None
            if k == "D3" and mod is None: continue
            tr = E.run_rule(s, k, model=mod)
            old = idx.get(st)
            cnt += 1
            if (tr is None) != (old is None) or (tr and abs(tr["ret"] - old["ret"]) > 1e-12): bad += 1
    print("从原始数据重跑：%d 个（规则, 期），不一致 %d" % (cnt, bad)); ok &= bad == 0
print("全部一致" if ok else "有不一致")
