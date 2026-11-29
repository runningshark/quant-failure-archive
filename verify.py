"""第 132、133 条 · 复现。

py verify.py          用仓库里的逐笔结果（results/trades36_A.csv、trades36_B.csv）重算统计和判定，和 results/expected.json 比。几秒钟。
py verify.py --full   从原始数据重算：先运行 py dl_stage1.py（日线）和 py dl36.py（1 小时 K 线和资金费，约 500 MB），再逐个事件算收益。约 1 分钟。
结果写到 results/output.txt。"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import run36 as R
def main():
    L = []; ok = True
    exp = json.load(open(os.path.join(HERE, "results", "expected.json"), encoding="utf-8"))
    for g, no in (("A", 132), ("B", 133)):
        T = pd.read_csv(os.path.join(HERE, "results", f"trades36_{g}.csv"), parse_dates=["t0"])
        if "--full" in sys.argv:
            ev = pd.read_csv(os.path.join(HERE, "data", f"events_{g}.csv"), parse_dates=["t0"]); T2 = R.run_events(ev, g)
            a = T.sort_values(["t0", "symbol", "rule"]).reset_index(drop=True); b = T2.sort_values(["t0", "symbol", "rule"]).reset_index(drop=True)
            L.append(f"第 {no} 条逐笔收益：{len(b)} 行，和仓库里的最大差 {float(np.abs(a.ret.to_numpy() - b.ret.to_numpy()).max()) if len(a) == len(b) else float('inf'):.1e}")
            T = T2
        out = R.summarize(T, g); e = exp[g]
        md = max(abs(r["t"] - x["t"]) for r, x in zip(out["rules"], e["rules"]))
        good = out["verdict"] == e["verdict"] and abs(out["rc"]["p"] - e["rc"]["p"]) < 1e-12 and abs(out["rc_cost2"]["p"] - e["rc_cost2"]["p"]) < 1e-12 and md < 1e-9
        ok = ok and good
        L += [f"第 {no} 条（{g} 组）判定：{out['verdict']}（归档时：{e['verdict']}）；Reality Check p {out['rc']['p']:.4f}（归档时 {e['rc']['p']:.4f}），成本翻倍 p {out['rc_cost2']['p']:.4f}（归档时 {e['rc_cost2']['p']:.4f}）",
              f"   t 最高的规则：{out['best']}；训练段（2025 年及以前）最好的规则：{out['train_best']} → 2026 年 t {out['train_best_test_t']:.2f}；各条规则的 t 和归档时的最大差 {md:.1e}"]
    L.append("复现结果：" + ("和归档一致" if ok else "和归档不一致"))
    open(os.path.join(HERE, "results", "output.txt"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L)); sys.exit(0 if ok else 1)
if __name__ == "__main__":
    main()
