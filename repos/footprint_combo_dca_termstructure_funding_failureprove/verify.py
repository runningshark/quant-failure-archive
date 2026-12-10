# -*- coding: utf-8 -*-
"""复现第 239–250 条。用法：py verify.py [62 63 64 65 66]（不写就全做）。第 62 轮要先 py dl62.py 下载 1 分钟线。"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
EXP = json.load(open(os.path.join(HERE, "results", "expected.json"), encoding="utf-8"))
want = [int(a) for a in sys.argv[1:]] or [62, 63, 64, 65, 66]; bad = 0
def close(a, b): return abs(a - b) <= 1e-6 + 1e-6 * abs(b)
def note(no, i, ok, text):
    global bad; bad += not ok; print("%s 第 %d 条 %s：%s" % ("一致" if ok else "不一致", no, i, text), flush=True)
if 62 in want or 63 in want:
    import specs62 as X
    have = os.path.exists(os.path.join(HERE, "data", "m1_BTCUSDT.npz"))
    for sp in X.SPECS:
        if sp["rd"] not in want: continue
        if sp["rd"] == 62 and not have: print("第 62 轮：没有 data/m1_*.npz，跳过（先运行 py dl62.py）"); continue
        r, _ = X.evaluate(sp, quick=True); e = EXP[sp["id"]]
        note(e["no"], sp["id"], r["all"]["n"] == e["n"] and close(r["all"]["mean"], e["mean"]) and close(r["edge"]["mean"], e["edge"]) and close(r["edge"]["t"], e["edge_t"]), "%d 笔，每笔净 R %+.4f，和随手进场比 %+.4f（t %.2f）" % (r["all"]["n"], r["all"]["mean"], r["edge"]["mean"], r["edge"]["t"]))
if 64 in want:
    import r64
    for sp in r64.SPECS:
        r, x, und, d = r64.bot(sp["sym"]); o = r64.stats(r, und); e = EXP[sp["id"]]
        note(e["no"], sp["id"], len(d) == e["deals"] and close(o["alpha"], e["alpha"]) and close(o["mdd"], e["mdd"]), "%d 轮，超额 %+.4f（t %.2f），最大回撤 %+.3f" % (len(d), o["alpha"], o["t"], o["mdd"]))
if 65 in want:
    import r65
    for sp in r65.SPECS:
        r, und, on, w = r65.run(sp["cur"]); o = r65.stats(r, und); e = EXP[sp["id"]]
        note(e["no"], sp["id"], int(on.sum()) == e["weeks_on"] and close(o["mean"], e["mean"]) and close(o["t"], e["t"]), "做 %d 周，年化 %+.4f（t %.2f）" % (int(on.sum()), o["mean"], o["t"]))
if 66 in want:
    import r66
    for sp in r66.SPECS:
        r, side, df = r66.run(sp["cur"]); o = r66.stats(r); e = EXP[sp["id"]]
        note(e["no"], sp["id"], close(o["mean"], e["mean"]) and close(o["t"], e["t"]) and close(o["mean_test"], e["mean_test"]), "年化 %+.4f（t %.2f），验证段 %+.4f" % (o["mean"], o["t"], o["mean_test"]))
print("全部一致" if bad == 0 else "有 %d 条不一致" % bad)
