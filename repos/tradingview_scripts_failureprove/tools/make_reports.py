# -*- coding: utf-8 -*-
"""
生成 reports/ 下 2 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json 和 results/rules_*.csv，不手抄。
用法：  py tools/make_reports.py        （先跑 py verify.py --update）
合集总仓库 README 里 120–121 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "tradingview_scripts_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
REG = "事先登记_第二十二轮.md"
X = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
KEYS = ("A", "B")
NO = {k: X[k]["no"] for k in KEYS}
N_CUM = 116
SLUG = {"A": "btc_tradingview_scripts", "B": "alt10_tradingview_scripts"}
FILE = {k: "reports/%d_%s_%s.md" % (NO[k], k, SLUG[k]) for k in KEYS}
TITLE = {"A": "TradingView 社区热门脚本（36 条，BTC）", "B": "TradingView 社区热门脚本（36 条，每季度 10 个币）"}
SHORT = {"A": "BTC", "B": "每季度 10 个币（永续合约）"}
CONCL = {"A": "确认失败（最好的一条和运气分不出来）", "B": "确认失败（没有一条 t > 2）"}
RULES = {k: list(csv.DictReader(open(os.path.join(ROOT, "results", "rules_%s.csv" % k), encoding="utf-8-sig"))) for k in KEYS}
FB = X["B_funding_bench"]

M = lambda s: s.replace("-", "−")
nm = lambda x, d=2: M("%.*f" % (d, x if round(x, d) != 0 else 0.0))
pc = lambda x, d=1: M("%+.*f%%" % (d, 100 * x))
pu = lambda x, d=1: M("%.*f%%" % (d, 100 * x))
pv = lambda x: nm(x, 3)
FAM = {k: {f["family"]: f for f in X[k]["families"]} for k in KEYS}
TREND = ["AlphaTrend [KivancOzbilgic]", "MavilimW [KivancOzbilgic]", "Hull Suite [InSilico]", "Pivot Point SuperTrend [LonesomeTheBlue]", "Squeeze Momentum [LazyBear]",
         "Coral Trend [LazyBear]", "Range Filter", "Waddah Attar Explosion [LazyBear]", "Trend Magic"]
VIX = "Williams Vix Fix [ChrisMoody]"

# ---------- 结论用到的方向，先核对 ----------
A, B = X["A"], X["B"]
assert A["verdict"] == B["verdict"] == "失败" == FB["verdict"] and A["rc_p"] > 0.05 and B["rc_p"] > 0.05 and FB["rc_p"] > 0.05
assert A["train_best"]["name"] == A["best"] and 0 < A["train_best"]["t_test"] < 1 and B["train_best"]["t_test"] < 0.5
n_t2 = {k: sum(float(r["t"]) > 2 for r in RULES[k]) for k in KEYS}
assert n_t2["B"] == 0 and n_t2["A"] == 3
assert all(FAM[k][VIX]["share_pos"] == 0 for k in KEYS) and all(FAM["A"][f]["median_t"] > 1 for f in TREND)
sq = {r["rule"]: float(r["t"]) for r in RULES["A"] if "挤压释放" in r["rule"]}
assert len(sq) == 2


def g(k):
    E = X[k]
    tb, td, h, bs = E["train_best"], E["top_decile"], E["hold"], E["best_sharpe"]
    fam = E["families"]
    return dict(n=E["rules"], max_t=nm(E["max_t"]), best=E["best"], crit=nm(E["crit95"]), p=pv(E["rc_p"]),
                p0=pv(E["cost0"]["rc_p"]), t0=nm(E["cost0"]["max_t"]), p2=pv(E["cost2"]["rc_p"]), t2=nm(E["cost2"]["max_t"]), pd_=pv(E["delay1"]["rc_p"]), td_=nm(E["delay1"]["max_t"]),
                b5=pv(E["block5"]), b20=pv(E["block20"]), tb=tb["name"], tb_t=nm(tb["t_train"]), tb_test=nm(tb["t_test"]), tb_alpha=pc(tb["alpha_test"]),
                td_n=td["n"], td_t=nm(td["t_test"]), td_alpha=pc(td["alpha_test"]), rho=nm(E["spearman"]), pos=pu(E["share_pos"], 0), nt2=n_t2[k], med=nm(E["median_t"]),
                pos_test=pu(E["share_pos_test"], 0), hold_ret=pc(h["ret"]), hold_sh=nm(h["sharpe"]), hold_mdd=pu(h["mdd"], 0), bs=bs["name"], bs_ret=pc(bs["ret"]),
                bs_sh=nm(bs["sharpe"]), bs_mdd=pu(bs["mdd"], 0), beat=pu(bs["share_beating_hold"], 0), start=E["start"], end=E["end"], days="{:,}".format(E["days"]),
                to_lo="%.0f" % min(f["turnover"] for f in fam), to_hi="%.0f" % max(f["turnover"] for f in fam),
                vix_med=nm(FAM[k][VIX]["median_t"]), no=NO[k], other=NO["B" if k == "A" else "A"])


D = {k: g(k) for k in KEYS}
D["A"].update(sq15=nm(sq["挤压释放且动量 > 0 买、动量 < 0 卖，布林带 1.5 倍（脚本页面上的代码）"]), sq20=nm(sq["挤压释放且动量 > 0 买、动量 < 0 卖，布林带 2 倍（作者修正后）"]),
              trend_lo=nm(min(FAM["A"][f]["median_t"] for f in TREND)), trend_hi=nm(max(FAM["A"][f]["median_t"] for f in TREND)),
              ht=nm(FAM["A"]["HalfTrend [everget]"]["median_t"]), ot=nm(FAM["A"]["OTT [KivancOzbilgic]"]["median_t"]), qq=nm(FAM["A"]["QQE"]["median_t"]))
D["B"].update(fb_t=nm(FB["max_t"]), fb_p=pv(FB["rc_p"]))

SCRIPTS = ("Squeeze Momentum、Coral Trend、Waddah Attar Explosion（LazyBear），AlphaTrend、OTT、Tillson T3、MavilimW（KivancOzbilgic），HalfTrend（everget），"
           "Range Filter（DonovanWall 原作、guikroth 版），Hull Suite（InSilico），Williams Vix Fix（ChrisMoody），Pivot Point SuperTrend（LonesomeTheBlue），QQE，Trend Magic")


def rule_common(prefix):
    return ("14 种指标、36 条只做多的日线规则，每条每天收盘给出持有或空仓，从下一天开始计收益：" + SCRIPTS +
            "。都是 TradingView 社区里流传最广、第三轮（合集第 30 条）和第二十一轮（第 118–119 条）没有测过的开源脚本；每个用脚本作者的默认参数，"
            "按原脚本（Pine Script）的算法重写，有的加一两个常见变体。完整清单见[《%s》](%s%s)第 3 节，代码在 [zoo.py](%szoo.py)（通用函数在 [zoo21.py](%szoo21.py)，和第二十一轮相同）。" % (
                REG[:-3], prefix, REG, prefix, prefix))


POOL = {"A": "这一组只用 BTC：持有时满仓 BTCUSDT 现货，空仓时拿现金。",
        "B": "每个季度第一天按现货成交额选 10 个币（和第十到二十一轮相同，一共 48 个合约，含后来下架的），每条规则在每个币上各自给信号；"
             "币在币池里、并且规则说持有时，占资金的 1/10（U 本位永续合约），其余拿现金。"}
DATA_LINE = {"A": "Binance Vision 的 BTCUSDT 现货日线（开、高、低、收、成交额），2017-08-17 到 2026-10-31；检验区间 {start} 到 {end}（{days} 天）。",
             "B": "Binance Vision 的 48 个 U 本位永续合约日线（开、高、低、收、成交额）和资金费，2019-09-01 到 2026-10-31；检验区间 {start} 到 {end}（{days} 天）。"}
COST_LINE = {"A": "单边 0.10%，仓位每变一次付一次。现货，不涉及资金费。",
             "B": "单边 0.10%，仓位每变一次付一次；币进出币池造成的买卖同样付；持有的合约每天付资金费（资金费为负时收）。"}
FACTOR = {"A": "对“一直持有 BTC”回归", "B": "对“一直持有 BTC（永续合约）”和“一直持有币池里的 10 个币（等权）”两个因子回归（两个基准按价格涨跌算，不扣资金费，登记里写明了）"}
TRADES = {"A": "各种指标的规则平均每年进出 {to_lo} 到 {to_hi} 次（进、出各算一次）", "B": "各种指标的规则平均每年每个币进出 {to_lo} 到 {to_hi} 次（进、出各算一次，币进出币池也算）"}
HOLD = {"A": "一直持有 BTC", "B": "一直持有这 10 个币（等权，按价格算）"}
CLAIM = [
    "- 作者 / 出处：TradingView 社区的开源脚本：LazyBear（Squeeze Momentum、Coral Trend、Waddah Attar Explosion）、KivancOzbilgic（AlphaTrend、OTT、Tillson T3、MavilimW）、"
    "everget（HalfTrend）、DonovanWall 和 guikroth（Range Filter）、InSilico（Hull Suite）、ChrisMoody（Williams Vix Fix）、LonesomeTheBlue（Pivot Point SuperTrend），以及 QQE、Trend Magic 的常见版本。"
    "这些脚本在社区和教程里流传很广（比如 Coral Trend 的 MT4/MT5 移植版说原脚本有 1 万多人收藏）。",
    "- 声称的收益、回撤、样本外区间：按脚本的买卖信号做，比一直拿着强。脚本页面一般只有带买卖箭头的图，没有统一的数字。",
    "- 声称使用的数据与成本假设：脚本页面的图通常是单个品种、单组参数、不扣成本、挑过的那一段行情。",
]
REASONS = {
    "A": [
        "**最好的一条经不起“试了 {n} 条”的校正。** 超额 t 最高的是“{best}”，t = {max_t}。如果 {n} 条全都没有择时能力，光靠运气，最大 t 的 95% 分位就有 {crit}。"
        "Reality Check 的 p = {p}，离登记的门槛 0.000216 很远。",
        "**到验证段就没了。** 只看训练段（到 2023-12-31），最好的规则也是这一条（训练段 t {tb_t}），它在验证段的超额是 {tb_alpha}/年，t {tb_test}。"
        "训练段前 10% 的 {td_n} 条规则合在一起，验证段 t {td_t}；训练段和验证段的 t 在规则之间的秩相关是 {rho}。",
        "**成本。** 零成本时 p = {p0}（最大 t {t0}）；扣单边 0.10% 后 p = {p}；成本翻倍后 p = {p2}（最大 t {t2}）。",
        "**抄底的规则是负的。** Williams Vix Fix 的“恐慌柱买入”3 条全为负（t 中位数 {vix_med}）。",
    ],
    "B": [
        "**最好的一条经不起“试了 {n} 条”的校正。** 超额 t 最高的是“{best}”，t = {max_t}。全靠运气时最大 t 的 95% 分位是 {crit}；Reality Check 的 p = {p}。",
        "**没有一条单独像样。** {n} 条里 t > 2 的一条都没有，t 的中位数 {med}，超额为正的占 {pos}。",
        "**样本外。** 训练段最好的规则是“{tb}”（训练段 t {tb_t}），验证段超额 {tb_alpha}/年，t {tb_test}。",
        "**成本和执行。** 零成本 p = {p0}；成本翻倍 p = {p2}；晚一天执行 p = {pd_}。两个基准也扣掉资金费（登记的另外报告项）：最大 t {fb_t}，p = {fb_p}。",
    ],
}
LEFT = {
    "A": [
        "顺势的脚本作为一类是正的：AlphaTrend、MavilimW、Hull Suite、Pivot Point SuperTrend、Squeeze Momentum、Coral Trend、Range Filter、Waddah Attar、Trend Magic 这 9 种，"
        "t 的中位数在 {trend_lo} 到 {trend_hi} 之间；QQE {qq}、HalfTrend {ht}、OTT {ot} 基本没有。这和第三、二十一轮的读法一样：作为一类有一点择时能力，单独哪一条都和运气分不出来。",
        "降回撤：{hold}：夏普 {hold_sh}、最大回撤 {hold_mdd}；夏普最高的一条（{bs}）：夏普 {bs_sh}、最大回撤 {bs_mdd}；{n} 条里夏普超过持有的占 {beat}。可以当风控，不能当成稳定的超额来源。",
        "Squeeze Momentum 的 TradingView 页面代码有个笔误（布林带倍数写成了 1.5），这个版本的“挤压释放买入”t {sq15}，作者修正后的 2 倍版本 t {sq20}。差别在噪音以内。",
    ],
    "B": [
        "降回撤：{hold}：夏普 {hold_sh}、最大回撤 {hold_mdd}；夏普最高的一条（{bs}）：夏普 {bs_sh}、最大回撤 {bs_mdd}；{n} 条里夏普超过持有的占 {beat}。",
        "Williams Vix Fix 的“恐慌柱买入”在 10 个币上同样全为负（t 中位数 {vix_med}），和 BTC 那一组（第 {other} 条）的格局相同。",
        "训练段和验证段的 t 在规则之间的秩相关是 {rho}。",
    ],
}
DEFECTS = [
    "错位对照：把收益和仓位错开几百天再做同样的检验（这时不应该检验出任何东西），40 次里有 3 次 p < 0.05，p 的中位数 0.64（见 `selftest.py` 第 4 项），没有看到检验明显偏乐观。"
    "块长换成 5 天和 20 天：BTC 组 p {A_b5}、{A_b20}；10 个币那一组 p {B_b5}、{B_b20}。",
    "假设按收盘价成交。晚一天执行时：BTC 组 p {A_pd_}（最大 t {A_td_}），10 个币那一组 p {B_pd_}（最大 t {B_td_}）。",
    "只做多，不做空，不加杠杆。超额用全区间固定的回归系数计算；仓位随行情变化的规则，这样算出来的超额里可能混有一部分择时以外的东西。",
    "重写的版本和 TradingView 上的有几处小差别：EMA、RMA 用第一天的值起算（Pine 用前 n 天的简单平均起算），只影响每段数据开头的几十天；"
    "Trend Magic 在 CCI 有值以前，这里的线没有值（Pine 里是 0），从第 20 天起完全相同；T3 的源用收盘价（有的版本用 (H+L+2C)/4）；Pivot Point SuperTrend 的枢轴点并列也算。"
    "`selftest.py` 第 1 项用不依赖 pandas 的逐日循环另写了 15 条规则（14 种指标各一条以上），只能说明代码和登记的定义一致，不能说明和 TradingView 上的图逐根相同。",
    "脚本是凭它们在社区、教程和移植版本里的流传程度挑的，不是按 TradingView 的某个排行榜。没有包括：Lorentzian Classification（机器学习，这一轮来不及按原样重写）、"
    "Nadaraya-Watson Envelope（默认模式会重绘）、SMC 和流动性一类（合集第 54–59 条测过几种）、付费和只给编译版本的脚本、把好几个指标拼在一起的（QQE MOD、SSL Hybrid 等），这些不在本条的结论之内。",
    "有几种和前面测过的规则相近，登记时写明了：Squeeze Momentum 和合集第 11 条（日线布林带收缩突破）；QQE 和第三轮的 RSI 类；Trend Magic 和第三轮的 CCI 类；AlphaTrend 和第二十一轮的 MFI；"
    "Hull Suite 和第二十一轮的“收盘 > HMA”（这里看的是 HMA 的方向）；Williams Vix Fix 和第三轮的“急跌接多”；Pivot Point SuperTrend 和第三轮的 SuperTrend。第三、二十一轮的结论在登记时是知道的。",
    "累计 %d 个事先登记的检验，门槛是 0.025 ÷ %d ≈ 0.000216。两组的 p 都在 0.05 以上，按哪种多重检验校正结论都一样。" % (N_CUM, N_CUM),
    "`data/` 里的文件和第 118–119 条的仓库（d1_indicator_zoo2_failureprove）逐个相同，那边用 `download_data.py --offline` 从原始文件重新合成核对过；完整的重新下载（约 7,000 个文件）没有从头到尾重跑过。",
]
OWN_DEFECT = {
    "A": "第 120 条（BTC）：AlphaTrend 用的 MFI 按成交额（USDT）算，TradingView 上用的是成交量（币的个数），数值会有一点差别。",
    "B": "第 121 条（10 个币）：两个基准按价格涨跌算、不扣资金费，而规则持有合约时付资金费，这对规则不利。基准也扣掉资金费（登记的另外报告项）：最大 t {fb_t}，p = {fb_p}，仍是失败。"
         "每个币按资金的 1/10 计，不计仓位漂移和调回 1/10 的成本，基准同样处理。",
}


def defects():
    dd = {}
    for k in KEYS:
        dd.update({"%s_%s" % (k, a): v for a, v in D[k].items()})
    return [s.format(**dd) for s in DEFECTS]


def fam_table(k):
    rows = ["| 脚本 | 条数 | 超额为正 | t 的中位数 | 最好一条 | 它的 t | 类内 p | 训练段 / 验证段 t 中位数 |", "|---|---|---|---|---|---|---|---|"]
    for f in sorted(X[k]["families"], key=lambda f: -f["median_t"]):
        rows.append("| %s | %d | %s | %s | %s | %s | %s | %s / %s |" % (f["family"], f["n"], pu(f["share_pos"], 0), nm(f["median_t"]), f["best"], nm(f["best_t"]), nm(f["p_family"], 3),
                                                             nm(f["median_t_train"]), nm(f["median_t_test"])))
    return "\n".join(rows)


def numbers(k):
    rows = [("全区间收益", "按脚本的信号买卖比一直拿着强", HOLD[k] + "：年化 {hold_ret}，夏普 {hold_sh}。夏普最高的规则（{bs}）：年化 {bs_ret}，夏普 {bs_sh}。{n} 条里夏普超过持有的占 {beat}"),
            ("样本外收益", "—", "训练段最好的规则（{tb}）在 2024-01-01 以后：超额 {tb_alpha}/年，t = {tb_test}"),
            ("最大回撤", "—", HOLD[k] + "：{hold_mdd}；夏普最高的规则：{bs_mdd}"),
            ("夏普", "—", "见上"),
            ("交易次数", "—", TRADES[k]),
            ("胜率 / 盈亏比", "—", "不适用：这里检验的是一整批规则，不是某一条"),
            ("最好一条的超额 t", "显著", "{max_t}；全靠运气时最大 t 的 95% 分位 {crit}；Reality Check p = {p}"),
            ("超额为正的规则", "—", "占 {pos}；t > 2 的 {nt2} 条；t 的中位数 {med}；验证段超额为正的占 {pos_test}")]
    return "| 项目 | 原声称 | 复核结果 |\n|------|--------|----------|\n" + "\n".join("| %s | %s | %s |" % (a, b, c.format(**D[k])) for a, b, c in rows)


def method(k, prefix=""):
    d = D[k]
    return ["- 被检验的规则：" + rule_common(prefix) + POOL[k],
            "- 数据来源与区间：" + DATA_LINE[k].format(**d) + "来源和许可见 [data/README.md](%sdata/README.md)。" % prefix,
            "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写加统计检验。规则清单、统计量和通过标准在计算任何一条规则的收益之前写进了[《%s》](%s%s)，"
            "规则的代码也在那之前写好；三个文件的 SHA-256 记在 [登记哈希.txt](%s登记哈希.txt)（代码当时叫 zoo22.py，公开时改名为 zoo.py，内容没有改）。之后没有增删规则，也没有改参数。" % (
                REG[:-3], prefix, REG, prefix),
            "- 成本假设（手续费、滑点、资金费、借贷利息）：" + COST_LINE[k],
            "- 是否样本外：是。训练段到 2023-12-31，验证段从 2024-01-01 起：只用训练段选出最好的规则，再看它在验证段的表现。",
            ("- 统计量：每条规则的日净收益%s，截距（超额）的 t 值（Newey-West，滞后 10 天）衡量它的择时能力。Reality Check 取 {n} 条规则里 t 的最大值，"
             "用平稳自助法（平均块长 10 天，10,000 次）得到“全都没有择时能力”时这个最大值的分布。通过标准（全部满足）：p < 0.025 ÷ 累计 %d 个检验 ≈ 0.000216；"
             "训练段选出的最好规则在验证段超额 t ≥ 2；成本翻倍后 p < 0.05。" % (FACTOR[k], N_CUM)).format(**d)]


def entry_report(k):
    d = D[k]
    one = {"A": "TradingView 社区的 14 个热门脚本、{n} 条规则，在 BTC 上最好的一条（{best}）超额 t {max_t}，校正“试了 {n} 条”之后 p = {p}，和运气分不出来；它在验证段 t 只有 {tb_test}。",
           "B": "TradingView 社区的 14 个热门脚本、{n} 条规则，在每季度 10 个币上没有一条 t > 2，最好的一条 t {max_t}，校正后 p = {p}。"}[k]
    L = ["# %d · %s" % (NO[k], TITLE[k]), "",
         "属于 [量化失败合集](%s) 的第 %d 条。第二十二轮事先登记的研究：把 TradingView 社区里流传最广、前两批没有测过的 14 个开源脚本按原算法重写、用默认参数，一次测完，再用 Reality Check 校正“试了很多条”。"
         "同一轮的另一组是[第 %d 条](%s)，总览在 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % (ARCHIVE, NO[k], d["other"], FILE["B" if k == "A" else "A"].split("/")[-1]), "",
         "## 一句话结论", "", one.format(**d), "",
         "## 原始声称", ""] + CLAIM + ["", "## 复核方法", ""] + method(k, "../") + ["",
         "## 实际数字", "", numbers(k), "",
         "每一种脚本（按 t 的中位数排序；类内 p 是只在这一种内部做 Reality Check 的结果，只作描述，不用来判定）：", "", fam_table(k), "",
         "每条规则一行的明细在 [results/rules_%s.csv](../results/rules_%s.csv)。" % (k, k), "",
         "## 失败原因", ""]
    L += ["%d. %s" % (j + 1, s.format(**d)) for j, s in enumerate(REASONS[k])]
    miss = [c for c, v in X[k]["checks"].items() if not v]
    L += ["", "按《%s》第 5 节，没有满足的标准：%s。" % (REG[:-3], "；".join(miss)), "", "## 剩下的东西", ""]
    L += ["- " + s.format(hold=HOLD[k], **d) for s in LEFT[k]]
    L += ["", "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py      # 两组一起，约 15 秒；末尾一行是 “2 / 2 组和归档数字一致”",
                                                      "py selftest.py    # 自检，约 15 秒", "```", "",
                                                      "归档时的完整输出在 [results/output.txt](../results/output.txt)。", "",
                                                      "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in defects()] + ["- " + OWN_DEFECT[k].format(**d)]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def overview():
    rows = ["| # | 组 | 区间 | 最好的一条 | 它的 t | Reality Check p | 95% 分位 | 训练段最好的规则 → 验证段 | 结论 | 档案 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for k in KEYS:
        rows.append(("| {no} | %s | {start} 到 {end} | {best} | {max_t} | {p} | {crit} | {tb}：{tb_alpha}/年，t {tb_test} | %s | [详情](%s) |" % (SHORT[k], CONCL[k], FILE[k])).format(**D[k]))
    return "\n".join(rows)


def failure_report():
    a, b = D["A"], D["B"]
    L = ["# 第二十二轮：TradingView 社区热门脚本（14 种指标、36 条规则；登记 2 组，2 组失败）", "",
         "属于 [量化失败合集](%s) 的第 %d、%d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, NO["A"], NO["B"]), "",
         "## 一句话结论", "",
         "TradingView 社区里流传最广的 14 个开源脚本（Squeeze Momentum、AlphaTrend、HalfTrend、Range Filter、QQE、OTT、Hull Suite 等），用默认参数测了 36 条日线规则："
         "在 BTC 上最好的一条 t {max_t}（p = {p}），".format(**a) + "在每季度 10 个币上最好的一条 t {max_t}（p = {p}），都和运气分不出来。".format(**b), "",
         "## 原始声称", ""] + CLAIM + ["", "## 复核方法", "",
         "- 被检验的规则：" + rule_common(""),
         "- 两组：**A · BTC**（BTCUSDT 现货，{start} 到 {end}）；".format(**a) + "**B · 每季度 10 个币**（U 本位永续合约，资金费照算，{start} 到 {end}）。".format(**b) + POOL["B"],
         "- 数据：Binance Vision 的官方文件（CC BY-NC-SA 4.0），和第 118–119 条相同，见 [data/README.md](data/README.md)。",
         "- 复现方式：重写加统计检验。规则清单、统计量和通过标准在计算任何一条规则的收益之前写进了[《%s》](%s)，规则的代码也在那之前写好，SHA-256 记在 [登记哈希.txt](登记哈希.txt)。" % (REG[:-3], REG),
         "- 成本：单边 0.10%，仓位每变一次付一次；B 组币进出币池的买卖同样付，持有的合约付资金费。",
         "- 统计量：每条规则的日净收益对基准回归（A 组对“一直持有 BTC”；B 组对“一直持有 BTC 永续合约”和“一直持有币池里的 10 个币”，按价格算），截距的 t 值（Newey-West，滞后 10 天）；"
         "Reality Check 取 36 条规则里 t 的最大值，平稳自助法（块长 10 天，10,000 次）。累计 %d 个事先登记的检验，通过要 p < 0.000216，并且训练段（到 2023 年底）选出的最好规则在验证段 t ≥ 2、成本翻倍后 p < 0.05。" % N_CUM,
         "- 自检（`selftest.py`）：15 条规则用不依赖 pandas 的逐日循环另写一遍，仓位逐日相同；截短数据后截止日以前的收益和换手完全不变；自助法的块均值另算一遍一致；"
         "错位对照 40 次 p 的中位数 0.64；超额和 t 另用矩阵写法算一遍一致。", "",
         "## 实际数字", "", overview(), "",
         "- BTC：36 条里 {pos} 超额为正，t > 2 的 {nt2} 条，t 的中位数 {med}；成本翻倍 p {p2}，零成本 p {p0}，晚一天执行 p {pd_}。".format(**a),
         "- 10 个币：{pos} 超额为正，t > 2 的 {nt2} 条，t 的中位数 {med}；成本翻倍 p {p2}，零成本 p {p0}，晚一天执行 p {pd_}；基准也扣资金费时 p {fb_p}。".format(**b), "",
         "## 失败原因", "",
         "1. **BTC（第 {no} 条）：最好的一条和运气分不出来，到验证段就没了。** 最好的“{best}”t {max_t}，全靠运气时最大 t 的 95% 分位 {crit}，p = {p}；"
         "它也是训练段最好的规则（训练段 t {tb_t}），验证段 t {tb_test}。成本翻倍 p {p2}。".format(**a),
         "2. **10 个币（第 {no} 条）：没有一条 t > 2。** 最好的“{best}”t {max_t}，95% 分位 {crit}，p = {p}；训练段最好的规则在验证段 t {tb_test}。".format(**b), "",
         "## 剩下的东西", "",
         "- 和第三、二十一轮一样：BTC 上顺势的脚本作为一类是正的（9 种 t 的中位数在 {trend_lo} 到 {trend_hi} 之间），抄底的 Williams Vix Fix 是负的；单独哪一条都和运气分不出来。".format(**a),
         "- 降回撤：BTC 一直持有夏普 {hold_sh}、回撤 {hold_mdd}，夏普最高的规则 {bs_sh}、{bs_mdd}；".format(**a) +
         "10 个币一直持有夏普 {hold_sh}、回撤 {hold_mdd}，夏普最高的规则 {bs_sh}、{bs_mdd}。可以当风控，不能当成稳定的超额来源。".format(**b), "",
         "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py          # 两组一起，约 15 秒；末尾一行是 “2 / 2 组和归档数字一致”",
                                                  "py selftest.py        # 自检，约 15 秒", "py download_data.py   # 可选：从 Binance Vision 重新下载、合成 data/（约 7,000 个文件）", "```", "",
                                                  "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in defects()] + ["- " + OWN_DEFECT[k].format(**D[k]) for k in KEYS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**TradingView 社区热门脚本**：属于 [量化失败合集 quant-failure-archive](%s) 的第 %d、%d 条（第二十二轮事先登记的研究）。" % (ARCHIVE, NO["A"], NO["B"]), "",
         "TradingView 社区里流传最广的 14 个开源脚本，用默认参数、按原算法重写成 36 条只做多的日线规则，在 BTC 和每季度 10 个币上各测一遍，用 Reality Check 校正“试了 36 条”。两组都失败。", "",
         "| # | 组 | 结论 | 档案 |", "|---|---|---|---|"]
    L += ["| %d | %s | %s | [%s](%s) |" % (NO[k], SHORT[k], CONCL[k], FILE[k].split("/")[-1], FILE[k]) for k in KEYS]
    L += ["",
          "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)",
          "- 测之前写下的规则清单和通过标准：[%s](%s)，它和规则代码的 SHA-256 在 [登记哈希.txt](登记哈希.txt)" % (REG, REG),
          "- 复现：`py verify.py`（需要 pandas、numpy），结果写到 `results/output.txt`；自检 `py selftest.py`",
          "- 代码：`zoo.py`（36 条规则）、`zoo21.py`（通用函数，和第 118–119 条相同）、`specs.py`（读数据、收益、Reality Check、判定）、`selftest.py`、`tools/make_reports.py`（把归档数字填进档案）",
          "- 数据：`data/`，和第 118–119 条的仓库相同（来源和许可见 [data/README.md](data/README.md)）；`download_data.py` 可以重新下载，`build_data.py` 从原始文件合成",
          "- 每条规则一行的明细：`results/rules_A.csv`（BTC）、`results/rules_B.csv`（10 个币）", "",
          "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py", "```", "",
                                "这些脚本的作者是 TradingView 上各自的发布者，这里只是按公开的算法重写、做统计检验；这个仓库和 TradingView、这些作者都没有关系。", "",
                                "这些都是回测统计，不构成任何投资建议。", ""]
    return "\n".join(L)


def main_rows():
    key = {"A": "最大 t {max_t}，校正“试了 36 条”后 p **{p}**；训练段最好的规则验证段 t **{tb_test}**",
           "B": "最大 t {max_t}，校正后 p **{p}**；36 条里没有一条 t > 2"}
    return ["| %d | 日线 · %s | **确认失败**（%s） | %s | [%s · %s](%s) |" % (NO[k], TITLE[k], CONCL[k][5:-1], key[k].format(**D[k]), REPO, k, BLOB + FILE[k]) for k in KEYS]


def main_section():
    a, b = D["A"], D["B"]
    L = ["### %d–%d · 第二十二轮事先登记的研究：TradingView 社区热门脚本（共用一个仓库）" % (NO["A"], NO["B"]), "",
         "TradingView 社区里流传最广、前两批指标大全（第 30 条、第 118–119 条）没有测过的 14 个开源脚本（%s），用默认参数、按原算法重写成 36 条只做多的日线规则，在 BTC 和每季度 10 个币上各测一遍。"
         "规则清单和通过标准同样是事先登记的（[%s](%s)）。**登记 2 组，2 组失败**。" % (SCRIPTS, REG, BLOB + REG), "",
         "- 累计 %d 个事先登记的检验，Reality Check 的门槛 p < 0.000216。数据和第 118–119 条相同（Binance Vision）；单边 0.10%%。" % N_CUM,
         "- 和前两批一样：BTC 上顺势的脚本作为一类是正的，抄底的 Williams Vix Fix 是负的，单独哪一条都和运气分不出来；10 个币上没有一条 t > 2。",
         "- 这 2 条共用一个仓库 [%s](%s)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](%sFAILURE_REPORT.md)。数据许可见仓库的 data/README.md。" % (REPO, URL, BLOB), ""]
    for k in KEYS:
        d = D[k]
        L += ["### %d · %s" % (NO[k], TITLE[k]), "",
              (POOL[k] + "（[档案](%s)）") % (BLOB + FILE[k]), ""]
        L += ["- " + s.format(**d) for s in REASONS[k]]
        L += ["- 剩下的线索：" + LEFT[k][0].format(hold=HOLD[k], **d)]
        L += ["", "```bash"] + CLONE + ["py verify.py", "```", ""]
    return "\n".join(L)


def main():
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    for k in KEYS:
        open(os.path.join(ROOT, FILE[k]), "w", encoding="utf-8").write(entry_report(k))
    open(os.path.join(ROOT, "FAILURE_REPORT.md"), "w", encoding="utf-8").write(failure_report())
    open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write(readme())
    json.dump(dict(study="第二十二轮事先登记：TradingView 社区热门脚本（14 种指标、36 条日线规则）", threshold_p=0.025 / N_CUM, registered=2, failed=2, cumulative_registered=N_CUM,
                   data="Binance Vision (CC BY-NC-SA 4.0)",
                   entries=[dict(no=NO[k], id=k, name=TITLE[k], verdict=X[k]["verdict"], conclusion=CONCL[k], rules=X[k]["rules"], max_t=X[k]["max_t"], rc_p=X[k]["rc_p"],
                                 data_end=X[k]["end"], report=FILE[k]) for k in KEYS]),
              open(os.path.join(ROOT, "entry.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if os.environ.get("MAIN_ROWS"):
        open(os.environ["MAIN_ROWS"], "w", encoding="utf-8").write("\n".join(main_rows()) + "\n")
    if os.environ.get("MAIN_SECTION"):
        open(os.environ["MAIN_SECTION"], "w", encoding="utf-8").write(main_section())
    print("写好了 %s、FAILURE_REPORT.md、README.md、entry.json" % "、".join(FILE[k] for k in KEYS))


if __name__ == "__main__":
    main()
