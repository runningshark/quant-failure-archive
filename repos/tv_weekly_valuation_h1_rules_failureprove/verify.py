# -*- coding: utf-8 -*-
"""复现第 201、204、205、208、209、213–233 条。用法：py verify.py [56 57 58 59]（不写就全做）
第 57、58、59 轮从 data/ 里的数据重算；第 56 轮要先 py dl56.py 下载 Coinbase 日线（不在仓库里）。"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
EXP = json.load(open(os.path.join(HERE, "results", "expected.json"), encoding="utf-8"))
want = [int(a) for a in sys.argv[1:]] or [56, 57, 58, 59]
bad = 0
def close(a, b): return abs(a - b) <= 1e-6 + 1e-6 * abs(b)
def note(no, i, ok, text):
    global bad; bad += not ok; print("%s 第 %d 条 %s：%s" % ("一致" if ok else "不一致", no, i, text), flush=True)
if 56 in want:
    if not os.path.exists(os.path.join(HERE, "data", "coinbase_BTCUSD.csv")):
        print("第 56 轮：没有 data/coinbase_BTCUSD.csv，跳过（先运行 py dl56.py）")
    else:
        import r56
        for sp in r56.SPECS:
            dec, ret = r56.positions(sp["kind"], **sp["kw"]); o = r56.stats(dec, ret, r56.COST); e = EXP[sp["id"]]
            note(e["no"], sp["id"], close(o["alpha"], e["alpha"]) and close(o["t"], e["t"]), "择时超额 %+.4f（t %.2f），登记的结果 %+.4f（t %.2f）；Coinbase 的历史日线如果有修订，数字会有很小的出入" % (o["alpha"], o["t"], e["alpha"], e["t"]))
if 57 in want or 58 in want:
    import specs57 as X
    for sp in X.SPECS:
        if sp["rd"] not in want: continue
        r, _ = X.evaluate(sp); e = EXP[sp["id"]]
        note(e["no"], sp["id"], close(r["all"]["alpha"], e["alpha"]) and close(r["all"]["t"], e["t"]) and close(r["shift"]["p"], e["shift_p"]) and r["verdict"] == "失败", "择时超额 %+.4f（t %.2f），平移检验 p %.4f，%s" % (r["all"]["alpha"], r["all"]["t"], r["shift"]["p"], r["verdict"]))
if 59 in want:
    import specs59 as X
    for sp in X.SPECS:
        r, _ = X.evaluate(sp, quick=True); e = EXP[sp["id"]]
        ok = r["all"]["n"] == e["n"] and close(r["all"]["mean"], e["mean"]) and close(r["all"]["t"], e["t"]) and close(r["edge"]["mean"], e["edge"]) and close(r["edge"]["t"], e["edge_t"])
        note(e["no"], sp["id"], ok, "%d 笔，每笔净 R %+.4f（t %.2f），和随手进场比 %+.4f（t %.2f）" % (r["all"]["n"], r["all"]["mean"], r["all"]["t"], r["edge"]["mean"], r["edge"]["t"]))
print("全部一致" if bad == 0 else "有 %d 条不一致" % bad)
