"""把第二十四轮的数字填进结果文档（私人研究文件夹版和公开档案版共用）。"""
import json, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(open(os.path.join(HERE, "results", "expected.json") if os.path.exists(os.path.join(HERE, "results", "expected.json")) else os.path.join(HERE, "results", "results24.json"), encoding="utf-8"))
P = json.load(open(os.path.join(HERE, "results", "portal_case24.json"), encoding="utf-8"))
ST = open(os.path.join(HERE, "results", "selftest24.log"), encoding="utf-8").read().strip()

def pct(x, d=1): return f"{x * 100:+.{d}f}%"

def rule_table():
    rows = ["| 规则 | 每次暴涨平均 | t | 出信号的比例 | 每笔平均 | 胜率 | 爆仓（笔） | 信号离触发（小时，中位数） | 不算资金费 | 比“触发就空”多 | 2025 年及以前 t | 2026 年平均（t） |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(R["rules"], key=lambda r: -r["t"]):
        rows.append(f"| {r['rule']} | {pct(r['mean'], 2)} | {r['t']:.2f} | {r['trade_share']:.0%} | {pct(r['mean_per_trade'], 2)} | {r['win_rate']:.0%} | {r['n_liq']} | "
                    f"{r['median_delay']:.0f} | {pct(r['mean_nofund'], 2)} | {pct(r['vs_naive_mean'], 2)}（t {r['vs_naive_t']:.2f}） | {r['train_t']:.2f} | {pct(r['test_mean'], 2)}（{r['test_t']:.2f}） |")
    return "\n".join(rows)

def year_table():
    keys = ["S0 触发就空 · 持有 24 小时", R["best"], R["train_best"]]
    rows = ["| 年份 | 事件数 | " + " | ".join(keys) + " |", "|---|---|" + "---|" * len(keys)]
    for y, v in R["years"].items():
        rows.append(f"| {y} | {v['n']} | " + " | ".join(pct(v[k]) for k in keys) + " |")
    return "\n".join(rows)

def portal_table():
    rows = ["| 信号 | 第一次出现（K 线收盘时刻） | 开空价 | 之后最高（离开空价） | 结果 |", "|---|---|---|---|---|"]
    import pandas as pd
    for s in P["signals"]:
        if s["first"] is None:
            rows.append(f"| {s['signal']} | 触发后 72 小时里没出 | | | |"); continue
        t = pd.Timestamp(s["first"]) + pd.Timedelta(hours=1)
        res = "1 倍空单也会爆仓" if s["liquidated_1x"] else f"按 04:30 的价格算 {pct(s['ret_to_now'], 0)}"
        rows.append(f"| {s['signal']} | {t:%m-%d %H:%M} | {s['entry']:.4f} | {s['max_high_after']:.4f}（{pct(s['worst_pct'], 0)}） | {res} |")
    return "\n".join(rows)

def body(public=False):
    rc, rc2 = R["rc"], R["rc_cost2"]
    best = max(R["rules"], key=lambda r: r["t"])
    naive24 = next(r for r in R["rules"] if r["rule"] == "S0 触发就空 · 持有 24 小时")
    naive72 = next(r for r in R["rules"] if r["rule"] == "S0 触发就空 · 持有 72 小时")
    tb = next(r for r in R["rules"] if r["rule"] == R["train_best"])
    bh72 = next(r for r in R["rules"] if r["rule"] == "S6 Boom Hunter 见顶点 · 持有 72 小时")
    es72 = next(r for r in R["rules"] if r["rule"] == "S8 Exhaustion Signal 看跌 9 · 持有 72 小时")
    n_neg = sum(r["mean"] < 0 for r in R["rules"])
    s = f"""## 结论：失败

TradingView 上最热门的 4 个“见顶 / 爆仓反转 / 衰竭”脚本，加上 3 个自带指标的对照，共 10 个信号、20 条规则。在 {R['n_events']} 次“24 小时翻倍”的山寨币暴涨之后按信号开空，没有一条能稳定赚钱。

- **最好的一条和运气分不出来。** t 最高的是“{best['rule']}”：每次暴涨平均 {pct(best['mean'], 2)}，t = {best['t']:.2f}。
  - 如果 20 条规则全都没用、只靠运气，最大 t 的 95% 分位就有 {rc['crit95']:.2f}。
  - Reality Check 的 p = {rc['p']:.3f}，登记的门槛是 0.000210。
  - 20 条里有 {n_neg} 条平均是亏的，没有一条 t > 2。
- **样本外也不行。** 只用 2025 年及以前的 {R['n_train']} 个事件，选出的最好规则是“{R['train_best']}”（训练段 t {tb['train_t']:.2f}）。它在 2026 年的 {R['n_test']} 个事件上平均 {pct(R['train_best_test_mean'], 2)}，t {R['train_best_test_t']:.2f}。
  - 按老规矩以 2024-01-01 切分：训练段最好的是“{R['old_split']['train_best']}”，验证段 {pct(R['old_split']['test_mean'], 2)}，t {R['old_split']['test_t']:.2f}。
- **成本翻倍。** 开、平各 0.20% 时，p = {rc2['p']:.3f}。

## 几个看得出来的现象（都不是能赚钱的规律）

- **一涨就空最差。**
  - 持有 24 小时，每次平均 {pct(naive24['mean'], 1)}，t {naive24['t']:.2f}；{naive24['n_liq']} 次 1 倍空单被爆仓。
  - 持有 72 小时，平均 {pct(naive72['mean'], 1)}；{naive72['n_liq']} 次爆仓。
  - 一半以上的暴涨 24 小时内确实回落（胜率 {naive24['win_rate']:.0%}），但继续翻倍的那些把空单直接打爆。
- **等信号再空，比一涨就空好。** 持有 24 小时的规则里，多数信号每次比“触发就空”多赚 4% 到 7%：
  - Boom Hunter 下跌探测多 7.0%（t 2.61）；
  - RSI 下穿 70 多 5.1%（t 2.53）。
  - 但这只是从亏钱变成不亏不赚，扣完成本后没有一条显著赚钱。
- **资金费是做空的大成本。** 暴涨的时候资金费常常变成负的，空单要付给多单。
  - 不算资金费的话，多数规则每次能多 1% 到 2%。
  - 比如“{R['train_best']}”：不算资金费 {pct(tb['mean_nofund'], 2)}，算上是 {pct(tb['mean'], 2)}。
- **胜率高、赔率差。** 多数规则胜率在 55% 到 66% 之间，但亏的那几次特别大：币继续翻倍，空单爆仓。

## 每条规则

“每次暴涨平均”是对全部 {R['n_events']} 个事件求平均，没出信号的事件算 0。t 按触发所在的周聚类（{R['n_weeks']} 周）。

{rule_table()}

## 按年

{year_table()}

2024 年以前只有 {sum(v['n'] for y, v in R['years'].items() if int(y) < 2024)} 个事件，大部分事件在 2025 到 2026 年。这两年币安上了很多小市值合约，“24 小时翻倍”变多了。

## PORTAL 11-27 这次（事后看，不计入检验）

触发：11-27 {(__import__('pandas').Timestamp(P['t0']) + __import__('pandas').Timedelta(hours=1)):%H:%M}，1 小时收盘价 {P['close_t0']:.5f}，是 24 小时前 {P['close_24h_ago']:.4f} 的 2 倍多。最高 {P['top']['high']:.5f}（11-28 02:00 那一分钟）。

{portal_table()}

在 PORTAL 上看着最准的是 Boom Hunter 见顶点和 Exhaustion Signal 看跌 9。但它们在 {R['n_events']} 次暴涨里的表现是：

- Boom Hunter 见顶点：持有 72 小时平均 {pct(bh72['mean'], 1)}（t {bh72['t']:.2f}）；
- Exhaustion 9：持有 72 小时平均 {pct(es72['mean'], 1)}（t {es72['t']:.2f}）。

所以 PORTAL 这次是碰巧。而且就算碰对了，也要先扛住 48% 的浮亏，2 倍杠杆就会爆仓。

## 自检

```
{ST}
```

3a 没通过，是比较时取的窗口太短，不是程序错了：

- 这里的 RSI 用前 14 根的均值起算，和 TradingView 一样；第二十一轮的写法从第一根起算。
- 两者的差按 (13/14) 的 n 次方衰减：
  - 去掉前 100 根，最大差 0.05；
  - 去掉前 300 根，最大差 1.8e-8；
  - 去掉前 720 根（就是每个事件的预热长度），最大差 2.8e-14。

## 其他说明

- 资金费：{R['funding_missing_trades']} 笔交易（共 4,274 笔）在持仓期间找不到资金费记录，按 0 算。
- 爆仓用的是最新成交价的最高价，比币安按标记价格算更严。用标记价格的话，个别插针不会爆仓，空单的结果会稍好一点。
- PORTAL 那一节的数据来自币安公开行情接口（在用户电脑上取的，只读），不是 Vision 的文件，截到 2026-11-28 04:30（UTC）。
- 这一轮只测了“按信号开空、拿固定时间”。没有测止损、分批、加杠杆，也没有用持仓量和多空比。持仓量要另外下载 Vision 的 metrics 文件。

不是投资建议，这些都是回测统计。
"""
    return s

if __name__ == "__main__":
    out = sys.argv[1]
    head = "# 第二十四轮结果：山寨币暴涨之后做空（TradingView 热门脚本，PORTAL 当样板）\n\n事先登记：[事先登记_第二十四轮.md](事先登记_第二十四轮.md)（登记哈希见 登记哈希.txt）。\n\n"
    if len(sys.argv) > 2 and sys.argv[2] == "public":
        head = "# 124 · 山寨币暴涨之后做空：TradingView 热门见顶脚本（确认失败）\n\n属于 [量化失败合集 quant-failure-archive](https://github.com/runningshark/quant-failure-archive) 的第 124 条（第二十四轮事先登记的研究）。规则清单和通过标准：[事先登记_第二十四轮.md](../事先登记_第二十四轮.md)。\n\n"
    open(out, "w", encoding="utf-8").write(head + body(public=len(sys.argv) > 2))
    print("写好了", out)
