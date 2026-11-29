"""第 163、164 条 · 复现。

py verify.py          用仓库里的逐笔结果（results/trades47.csv、trades48.csv）重算统计和判定，和 results/expected47.json、expected48.json 比。约半分钟。
py verify.py --full   从原始数据重算：先运行 py dl_stage1.py、py dl_stage2.py（第二十四轮的 K 线和资金费）、
                      py dl_metrics25.py data/events24.csv（持仓量）、py dl_m1.py（一分钟 K 线），再逐个事件算信号和收益。
结果写到 results/output.txt。"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import run47 as R
def main():
    L, good = [], True
    for rd in (47, 48):
        exp = json.load(open(os.path.join(HERE, "results", "expected%d.json" % rd), encoding="utf-8"))
        T = pd.read_csv(os.path.join(HERE, "results", "trades%d.csv" % rd), parse_dates=["t0"])
        if "--full" in sys.argv:
            ev = pd.read_csv(R.CFG[rd]["events"], parse_dates=["t0"])
            T2 = R.run_events(rd, ev)
            a = T.sort_values(["t0", "symbol", "signal", "hold"]).reset_index(drop=True); b = T2.sort_values(["t0", "symbol", "signal", "hold"]).reset_index(drop=True)
            L.append("第 %d 轮逐笔收益：%d 行，和仓库里的最大差 %.1e" % (rd, len(b), float(np.abs(a.ret.to_numpy() - b.ret.to_numpy()).max()) if len(a) == len(b) else float("inf")))
            T = T2
        out = R.summarize(rd, T)
        md = max(abs(r["t"] - e["t"]) for r, e in zip(out["rules"], exp["rules"]))
        ok = out["verdict"] == exp["verdict"] and abs(out["rc"]["p"] - exp["rc"]["p"]) < 1e-12 and abs(out["rc_cost2"]["p"] - exp["rc_cost2"]["p"]) < 1e-12 and md < 1e-9
        good &= ok
        L += ["第 %d 轮 判定：%s（归档时：%s）" % (rd, out["verdict"], exp["verdict"]),
              "  Reality Check p %.4f（归档时 %.4f），成本翻倍 p %.4f（归档时 %.4f）" % (out["rc"]["p"], exp["rc"]["p"], out["rc_cost2"]["p"], exp["rc_cost2"]["p"]),
              "  t 最高的规则：%s；训练段最好的规则：%s → 2026 年 t %.2f" % (out["best"], out["train_best"], out["train_best_test_t"]),
              "  %d 条规则的 t 和归档时的最大差 %.1e；%s" % (len(out["rules"]), md, "和归档一致" if ok else "和归档不一致")]
    L.append("复现结果：" + ("两轮都和归档一致" if good else "有不一致"))
    open(os.path.join(HERE, "results", "output.txt"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L)); sys.exit(0 if good else 1)
if __name__ == "__main__":
    main()
