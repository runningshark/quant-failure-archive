"""第 124 条 · 复现。

py verify.py          用仓库里的逐笔结果（results/trades24.csv）重算统计和判定，和 results/expected.json 比。几秒钟。
py verify.py --full   从原始 K 线重算（先运行 py dl_stage1.py 和 py dl_stage2.py 下载币安 Vision 的文件，约 800 MB），
                      重新找事件、逐个事件算信号和收益，再和仓库里的 data/events.csv、results/trades24.csv、results/expected.json 比。
结果写到 results/output.txt。"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run24 as R

def close(a, b, tol=1e-9):
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))

def main():
    lines = []
    exp = json.load(open(os.path.join(HERE, "results", "expected.json"), encoding="utf-8"))
    T = pd.read_csv(os.path.join(HERE, "results", "trades24.csv"), parse_dates=["t0"])
    if "--full" in sys.argv:
        import events24 as E
        ev, drop = E.find_events()
        ev0 = pd.read_csv(os.path.join(HERE, "data", "events.csv"), parse_dates=["t0"])
        same_ev = len(ev) == len(ev0) and (ev.symbol.values == ev0.symbol.values).all() and (ev.t0.values == ev0.t0.values).all()
        lines.append(f"事件：重新找到 {len(ev)} 个，和仓库里的 {len(ev0)} 个{'一致' if same_ev else '不一致'}")
        T2 = R.run_events(ev)
        a = T.sort_values(["t0", "symbol", "signal", "hold"]).reset_index(drop=True)
        b = T2.sort_values(["t0", "symbol", "signal", "hold"]).reset_index(drop=True)
        d = float(np.nanmax(np.abs(a.ret.to_numpy() - b.ret.to_numpy()))) if len(a) == len(b) else float("inf")
        lines.append(f"逐笔收益：{len(b)} 行，和仓库里的最大差 {d:.1e}")
        T = T2
    out = R.summarize(T)
    ok = out["verdict"] == exp["verdict"] and close(out["rc"]["p"], exp["rc"]["p"]) and close(out["rc_cost2"]["p"], exp["rc_cost2"]["p"])
    md = max(abs(r["t"] - e["t"]) for r, e in zip(out["rules"], exp["rules"]))
    ok &= md < 1e-9
    lines += [f"判定：{out['verdict']}（归档时：{exp['verdict']}）",
              f"Reality Check p {out['rc']['p']:.4f}（归档时 {exp['rc']['p']:.4f}），成本翻倍 p {out['rc_cost2']['p']:.4f}（归档时 {exp['rc_cost2']['p']:.4f}）",
              f"t 最高的规则：{out['best']}；训练段（2025 年及以前）最好的规则：{out['train_best']} → 2026 年 t {out['train_best_test_t']:.2f}",
              f"20 条规则的 t 和归档时的最大差 {md:.1e}",
              "复现结果：" + ("和归档一致" if ok else "和归档不一致")]
    open(os.path.join(HERE, "results", "output.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
