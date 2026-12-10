# -*- coding: utf-8 -*-
"""复现第 234、235、236、238 条。用法：py verify.py [60 61]（不写就全做）。第 61 轮要先 py dl61.py 下载 Coinbase 小时线（不在仓库里）。"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
EXP = json.load(open(os.path.join(HERE, "results", "expected.json"), encoding="utf-8"))
want = [int(a) for a in sys.argv[1:]] or [60, 61]; bad = 0
def close(a, b): return abs(a - b) <= 1e-6 + 1e-6 * abs(b)
def note(no, i, ok, text):
    global bad; bad += not ok; print("%s 第 %d 条 %s：%s" % ("一致" if ok else "不一致", no, i, text), flush=True)
if 60 in want:
    import specs60 as X
    for sp in X.SPECS:
        r, _ = X.evaluate(sp, quick=True); e = EXP[sp["id"]]
        note(e["no"], sp["id"], r["all"]["n"] == e["n"] and close(r["all"]["mean"], e["mean"]) and close(r["all"]["t"], e["t"]) and close(r["edge"]["mean"], e["edge"]) and close(r["edge"]["t"], e["edge_t"]), "%d 笔，每笔净 R %+.4f（t %.2f），和随手挂单比 %+.4f（t %.2f）" % (r["all"]["n"], r["all"]["mean"], r["all"]["t"], r["edge"]["mean"], r["edge"]["t"]))
if 61 in want:
    if not os.path.exists(os.path.join(HERE, "data", "coinbase1h_BTCUSD.csv")):
        print("第 61 轮：没有 data/coinbase1h_*.csv，跳过（先运行 py dl61.py）")
    else:
        import r61
        for sp in r61.SPECS:
            dec, ret, o = r61.run(sp); e = EXP[sp["id"]]
            note(e["no"], sp["id"], close(o["alpha"], e["alpha"]) and close(o["t"], e["t"]), "择时超额 %+.4f（t %.2f），登记的结果 %+.4f（t %.2f）；Coinbase 的历史数据如果有修订，数字会有很小的出入" % (o["alpha"], o["t"], e["alpha"], e["t"]))
print("全部一致" if bad == 0 else "有 %d 条不一致" % bad)
