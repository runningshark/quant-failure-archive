"""第 125 条 · 复现。

py verify.py          用仓库里的逐笔结果（results/trades25.csv）重算统计和判定，和 results/expected.json 比。几秒钟。
py verify.py --full   从原始数据重算：先运行 py dl_stage1.py、py dl_stage2.py（第二十四轮的 K 线和资金费，约 800 MB）
                      和 py dl_metrics25.py data/events24.csv（持仓量、多空比），再逐个事件算信号和收益。
结果写到 results/output.txt。"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import run25 as R
def main():
    L = []
    exp = json.load(open(os.path.join(HERE, "results", "expected.json"), encoding="utf-8"))
    T = pd.read_csv(os.path.join(HERE, "results", "trades25.csv"), parse_dates=["t0"])
    if "--full" in sys.argv:
        ev = pd.read_csv(os.path.join(HERE, "data", "events25.csv"), parse_dates=["t0"])
        T2 = R.run_events(ev)
        a = T.sort_values(["t0", "symbol", "signal", "hold"]).reset_index(drop=True); b = T2.sort_values(["t0", "symbol", "signal", "hold"]).reset_index(drop=True)
        L.append(f"逐笔收益：{len(b)} 行，和仓库里的最大差 {float(np.abs(a.ret.to_numpy() - b.ret.to_numpy()).max()) if len(a) == len(b) else float('inf'):.1e}")
        T = T2
    out = R.summarize(T)
    md = max(abs(r["t"] - e["t"]) for r, e in zip(out["rules"], exp["rules"]))
    ok = out["verdict"] == exp["verdict"] and abs(out["rc"]["p"] - exp["rc"]["p"]) < 1e-12 and abs(out["rc_cost2"]["p"] - exp["rc_cost2"]["p"]) < 1e-12 and md < 1e-9
    L += [f"判定：{out['verdict']}（归档时：{exp['verdict']}）",
          f"Reality Check p {out['rc']['p']:.4f}（归档时 {exp['rc']['p']:.4f}），成本翻倍 p {out['rc_cost2']['p']:.4f}（归档时 {exp['rc_cost2']['p']:.4f}）",
          f"t 最高的规则：{out['best']}；训练段（2025 年及以前）最好的规则：{out['train_best']} → 2026 年 t {out['train_best_test_t']:.2f}",
          f"14 条规则的 t 和归档时的最大差 {md:.1e}", "复现结果：" + ("和归档一致" if ok else "和归档不一致")]
    open(os.path.join(HERE, "results", "output.txt"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L)); sys.exit(0 if ok else 1)
if __name__ == "__main__":
    main()
