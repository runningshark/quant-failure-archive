"""第 131 条 · 复现。

py verify.py          用仓库里的逐笔结果（results/trades35_public.csv）和未公开信号的逐事件收益（results/anon_returns35.csv）
                      重算统计和判定，和 results/expected.json 比。几十秒。
py verify.py --full   先运行 py dl_stage1.py、py dl_stage2.py（第二十四轮的 K 线和资金费，约 800 MB），
                      再从原始 K 线重算已公开信号的逐笔结果，和仓库里的比，然后照上面重算判定。
                      第 31–33 轮的信号还没公开，那部分只能用仓库里的逐事件收益。
结果写到 results/output.txt。"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import run35 as R
def main():
    L = []
    exp = json.load(open(os.path.join(HERE, "results", "expected.json"), encoding="utf-8"))
    TR, A, S = R.load_inputs()
    if "--full" in sys.argv:
        T2 = R.run_trades(S)
        k = ["round", "signal", "symbol", "t0"]
        a = TR.sort_values(k).reset_index(drop=True); b = T2.sort_values(k).reset_index(drop=True)
        same = len(a) == len(b) and (a[k].astype(str).to_numpy() == b[k].astype(str).to_numpy()).all()
        d = max(float(np.abs(a[c].to_numpy() - b[c].to_numpy()).max()) for c in ["X1", "X2", "X3", "X4", "X1_c2", "X2_c2", "X3_c2", "X4_c2"]) if same else float("inf")
        L.append(f"已公开信号的逐笔结果：{len(b)} 行，和仓库里的最大差 {d:.1e}")
        TR = T2
    out = R.summarize(TR, A, S)
    md = max(abs(r["t"] - e["t"]) for r, e in zip(out["combos"], exp["combos"]))
    ok = (out["verdict"] == exp["verdict"] and abs(out["rc"]["p"] - exp["rc"]["p"]) < 1e-12 and abs(out["rc_cost2"]["p"] - exp["rc_cost2"]["p"]) < 1e-12 and md < 1e-9)
    L += [f"判定：{out['verdict']}（归档时：{exp['verdict']}）",
          f"Reality Check：最大 t {out['rc']['tmax']:.2f}，p {out['rc']['p']:.4f}（归档时 {exp['rc']['p']:.4f}）；成本翻倍 p {out['rc_cost2']['p']:.4f}（归档时 {exp['rc_cost2']['p']:.4f}）",
          f"t 最高的组合：{out['best']}；训练段（2025 年及以前）最好的组合：{out['train_best']} → 2026 年每事件 {out['train_best_test_mean']:+.2%}，t {out['train_best_test_t']:.2f}",
          f"{len(out['combos'])} 个组合的 t 和归档时的最大差 {md:.1e}", "复现结果：" + ("和归档一致" if ok else "和归档不一致")]
    open(os.path.join(HERE, "results", "output.txt"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L)); sys.exit(0 if ok else 1)
if __name__ == "__main__":
    main()
