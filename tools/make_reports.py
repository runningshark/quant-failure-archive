# -*- coding: utf-8 -*-
"""
生成 reports/ 下 2 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json、results/diagnostics.json
和 results/rules_*.csv，不手抄。
用法：  py tools/make_reports.py        （先跑 py verify.py --update 和 py tools/diagnostics.py）
合集总仓库 README 里 118–119 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "d1_indicator_zoo2_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
REG = "事先登记_第二十一轮.md"
X = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
DG = json.load(open(os.path.join(ROOT, "results", "diagnostics.json"), encoding="utf-8"))
KEYS = ("A", "B")
NO = {k: X[k]["no"] for k in KEYS}
N_CUM, P_PASS = 114, 0.025 / 114
SLUG = {"A": "btc_indicator_zoo2", "B": "alt10_indicator_zoo2"}
FILE = {k: "reports/%d_%s_%s.md" % (NO[k], k, SLUG[k]) for k in KEYS}
TITLE = {"A": "技术指标规则大全第二批（145 条，BTC）", "B": "技术指标规则大全第二批（145 条，每季度 10 个币）"}
SHORT = {"A": "BTC", "B": "每季度 10 个币（永续合约）"}
CONCL = {"A": "确认失败（最好的一条和运气分不出来）", "B": "确认失败（145 条里只有 1 条 t > 2）"}
RULES = {k: list(csv.DictReader(open(os.path.join(ROOT, "results", "rules_%s.csv" % k), encoding="utf-8-sig"))) for k in KEYS}

M = lambda s: s.replace("-", "−")
nm = lambda x, d=2: M("%.*f" % (d, x if round(x, d) != 0 else 0.0))
pc = lambda x, d=1: M("%+.*f%%" % (d, 100 * x))
pu = lambda x, d=1: M("%.*f%%" % (d, 100 * x))
pv = lambda x: nm(x, 3)

# ---------- 结论用到的方向，先核对 ----------
A, B = X["A"], X["B"]
FB = DG["B_funding_bench"]
OS = DG["oversold"]
GR = DG["groups"]
assert A["verdict"] == B["verdict"] == "失败" and A["rc_p"] > 0.05 and B["rc_p"] > 0.05 and FB["verdict"] == "失败" and FB["rc_p"] > 0.05
assert A["train_best"]["t_test"] < 0 and A["train_best"]["name"] == A["best"] and B["train_best"]["name"] == B["best"] and 0 < B["train_best"]["t_test"] < 2
assert OS["A"]["median_t"] < 0 and OS["B"]["median_t"] < 0 and OS["A"]["median_t_other"] > 0 and OS["B"]["median_t_other"] > 0
assert GR["A"]["均线的变种"]["share_ind_pos"] == 1.0 and GR["A"]["趋势状态"]["share_ind_pos"] == 1.0
assert A["delay1"]["max_t"] > A["max_t"] and A["cost0"]["rc_p"] < 0.05 < A["cost2"]["rc_p"]
n_t2 = {k: sum(float(r["t"]) > 2 for r in RULES[k]) for k in KEYS}
assert n_t2["B"] == 1
mcg = [r for r in RULES["B"] if r["family"] == "McGinley 动态线"]
assert all(float(r["t"]) < 0 for r in mcg)
expo = {k: {r["rule"]: float(r["exposure"]) for r in RULES[k]} for k in KEYS}


def g(k):
    E = X[k]
    tb, td, h, bs = E["train_best"], E["top_decile"], E["hold"], E["best_sharpe"]
    fam = E["families"]
    return dict(n=E["rules"], used=E["rules_used"], max_t=nm(E["max_t"]), best=E["best"], best_family=E["best_family"], crit=nm(E["crit95"]), p=pv(E["rc_p"]),
                p0=pv(E["cost0"]["rc_p"]), t0=nm(E["cost0"]["max_t"]), p2=pv(E["cost2"]["rc_p"]), t2=nm(E["cost2"]["max_t"]), pd_=pv(E["delay1"]["rc_p"]), td_=nm(E["delay1"]["max_t"]),
                b5=pv(E["block5"]), b20=pv(E["block20"]), tb=tb["name"], tb_t=nm(tb["t_train"]), tb_test=nm(tb["t_test"]), tb_alpha=pc(tb["alpha_test"]),
                td_n=td["n"], td_t=nm(td["t_test"]), td_alpha=pc(td["alpha_test"]), rho=nm(E["spearman"]), pos=pu(E["share_pos"], 0), t2share=pu(E["share_t2"], 0),
                nt2=n_t2[k], med=nm(E["median_t"]), pos_test=pu(E["share_pos_test"], 0), hold_ret=pc(h["ret"]), hold_sh=nm(h["sharpe"]), hold_mdd=pu(h["mdd"], 0),
                bs=bs["name"], bs_ret=pc(bs["ret"]), bs_sh=nm(bs["sharpe"]), bs_mdd=pu(bs["mdd"], 0), bs_exp=pu(expo[k][bs["name"]], 1), beat=pu(bs["share_beating_hold"], 0),
                start=E["start"], end=E["end"], days="{:,}".format(E["days"]), to_lo="%.0f" % min(f["turnover"] for f in fam), to_hi="%.0f" % max(f["turnover"] for f in fam),
                os_n=OS[k]["n"], os_med=nm(OS[k]["median_t"]), os_pos=pu(OS[k]["share_pos"], 0), ot_n=OS[k]["n_other"], ot_med=nm(OS[k]["median_t_other"]),
                ot_pos=pu(OS[k]["share_pos_other"], 0), ma_med=nm(GR[k]["均线的变种"]["median_t"]), tr_med=nm(GR[k]["趋势状态"]["median_t"]),
                no=NO[k], other=NO["B" if k == "A" else "A"])


D = {k: g(k) for k in KEYS}
TREND19 = set(json.load(open(os.path.join(ROOT, "results", "diagnostics.json"), encoding="utf-8"))["group_members"]["均线的变种"]) | set(DG["group_members"]["趋势状态"])
_tf = sorted((f for f in X["A"]["families"] if f["family"] in TREND19), key=lambda f: f["median_t"])
assert len(TREND19) == 19 == len(_tf) and _tf[0]["family"] == "平均 K 线 Heikin-Ashi" and _tf[1]["median_t"] >= 0.5 and abs(_tf[0]["median_t"]) < 0.05
D["A"].update(t_half=sum(f["median_t"] >= 0.5 for f in _tf))
D["B"].update(fb_t=nm(FB["max_t"]), fb_p=pv(FB["rc_p"]), fb_btc=pu(FB["funding_per_year"]["BTC"], 1), fb_ew=pu(FB["funding_per_year"]["EW"], 1),
              mcg_lo=nm(min(float(r["t"]) for r in mcg)), mcg_hi=nm(max(float(r["t"]) for r in mcg)),
              mcg_e_lo=pu(min(float(r["exposure"]) for r in mcg), 0), mcg_e_hi=pu(max(float(r["exposure"]) for r in mcg), 0))

INDICATORS = ("均线的变种（Hull、DEMA、TEMA、ZLEMA、VWMA、ALMA、McGinley、KAMA）；趋势状态（抛物线 SAR、Aroon、Vortex、TRIX、线性回归、吊灯止损、平均 K 线、鳄鱼线、Elder 脉冲、"
              "UT Bot、SSL 通道、分形）；摆动类（威廉 %R、Stoch RSI、终极振荡器、AO、Fisher 变换、Schaff、Coppock、KST、DPO、RSI(2)、Connors RSI、WaveTrend）；"
              "成交量类（MFI、CMF、A/D 线、蔡金振荡器、强力指数、EMV、Klinger）；波动和突破（Larry Williams 波动突破、Choppiness）")
def rule_common(prefix):
    return ("40 种指标、145 条只做多的日线规则，每条每天收盘给出持有或空仓，从下一天开始计收益：" + INDICATORS +
            "。都是第三轮（合集第 30 条）没有测过的指标。完整清单见[《%s》](%s%s)第 3 节，代码在 [zoo.py](%szoo.py)。" % (REG[:-3], prefix, REG, prefix))
POOL = {"A": "这一组只用 BTC：持有时满仓 BTCUSDT 现货，空仓时拿现金。",
        "B": "每个季度第一天按现货成交额选 10 个币（和第十到二十轮相同，一共 48 个合约，含后来下架的），每条规则在每个币上各自给信号；"
             "币在币池里、并且规则说持有时，占资金的 1/10（U 本位永续合约），其余拿现金。"}
DATA_LINE = {"A": "Binance Vision 的 BTCUSDT 现货日线（开、高、低、收、成交额），2017-08-17 到 2026-10-31，没有缺的日子；检验区间 {start} 到 {end}（{days} 天），前面留给最长的回看期。",
             "B": "Binance Vision 的 48 个 U 本位永续合约日线（开、高、低、收、成交额；月度文件缺的日子用日度文件补）和资金费，2019-09-01 到 2026-10-31；检验区间 {start} 到 {end}（{days} 天）。"}
COST_LINE = {"A": "单边 0.10%，仓位每变一次付一次。现货，不涉及资金费。",
             "B": "单边 0.10%，仓位每变一次付一次；币进出币池造成的买卖同样付；持有的合约每天付资金费（资金费为负时收）。"}
FACTOR = {"A": "对“一直持有 BTC”回归", "B": "对“一直持有 BTC（永续合约）”和“一直持有币池里的 10 个币（等权）”两个因子回归"}
TRADES = {"A": "各种指标的规则平均每年进出 {to_lo} 到 {to_hi} 次（进、出各算一次）", "B": "各种指标的规则平均每年每个币进出 {to_lo} 到 {to_hi} 次（进、出各算一次，币进出币池也算）"}
HOLD = {"A": "一直持有 BTC", "B": "一直持有这 10 个币（等权，按价格算）"}
CLAIM = [
    "- 作者 / 出处：不是某一个人的策略，而是这 40 种指标“按信号买卖”的常见用法（交易教程和 TradingView 上的默认用法）。指标出自不同的作者，比如 Wilder 的抛物线 SAR、Chande 的 Aroon 和 Stoch RSI、"
    "Ehlers 的 Fisher 变换、Bill Williams 的鳄鱼线和分形、Larry Williams 的 %R 和波动突破、Chaikin 的资金流。学术上的对照是 Sullivan、Timmermann、White《Data-Snooping, Technical Trading Rule "
    "Performance, and the Bootstrap》（Journal of Finance，1999），他们用 Reality Check 检验了 7846 条股票技术规则。",
    "- 声称的收益、回撤、样本外区间：按指标的信号买卖，比一直拿着强。每个指标各有各的说法，没有统一的数字。",
    "- 声称使用的数据与成本假设：流行的展示通常是单个币、单组参数、不扣成本、事后挑出来的那一段行情。",
]
REASONS = {
    "A": [
        "**最好的一条经不起“试了 {n} 条”的校正。** 超额 t 最高的是“{best}”，t = {max_t}。如果 {n} 条全都没有择时能力，光靠运气，最大 t 的 95% 分位就有 {crit}。"
        "Reality Check 的 p = {p}，离登记的门槛 0.00022 很远。",
        "**到验证段就没了。** 只看训练段（到 2023-12-31），最好的规则也是“{tb}”（训练段 t {tb_t}），它在验证段的超额是 {tb_alpha}/年，t {tb_test}。"
        "训练段前 10% 的 {td_n} 条规则合在一起，验证段超额 {td_alpha}/年，t {td_t}。",
        "**成本。** 零成本时 p = {p0}（最大 t {t0}）；扣单边 0.10% 后 p = {p}；成本翻倍后 p = {p2}（最大 t {t2}）。",
        "**超卖买入的规则是负的（登记之外的分组）。** “指标在低位时买”的 {os_n} 条规则（%R < −80、RSI(2) < 10、MFI < 20、Connors RSI < 10 等）t 的中位数 {os_med}，"
        "超额为正的只占 {os_pos}；其余 {ot_n} 条 t 的中位数 {ot_med}。",
    ],
    "B": [
        "**最好的一条经不起“试了 {n} 条”的校正。** 超额 t 最高的是“{best}”，t = {max_t}。全靠运气时最大 t 的 95% 分位是 {crit}；Reality Check 的 p = {p}，离门槛 0.00022 很远。",
        "**单独像样的规则几乎没有。** {n} 条里 t > 2 的只有 {nt2} 条，t 的中位数 {med}，超额为正的占 {pos}。",
        "**样本外不够。** 训练段最好的规则就是这条（训练段 t {tb_t}），验证段超额 {tb_alpha}/年，t {tb_test}，没到登记的 2。训练段前 10% 的 {td_n} 条合在一起，验证段 t {td_t}。",
        "**成本和执行。** 零成本 p = {p0}；成本翻倍 p = {p2}（最大 t {t2}）；晚一天执行 p = {pd_}（最大 t {td_}）。",
    ],
}
LEFT = {
    "A": [
        "趋势类作为一类是正的：均线的变种 7 种、趋势状态 12 种，19 种里 {t_half} 种 t 的中位数在 0.5 以上，例外是平均 K 线（两条一正一负，中位数约为 0）；两大类的中位数 {ma_med}、{tr_med}。{n} 条里 t > 2 的有 {nt2} 条（{t2share}）。"
        "规则之间高度相关，这个比例不能当成 {nt2} 个独立的证据。这和第三轮 BTC 那一组（“待观察”，不在失败档案里）的读法一样：作为一类有一点择时能力，单独哪一条都和运气分不出来。",
        "降回撤：{hold}：夏普 {hold_sh}、最大回撤 {hold_mdd}；夏普最高的一条（{bs}）：夏普 {bs_sh}、最大回撤 {bs_mdd}；{n} 条里夏普超过持有的占 {beat}。可以当风控，不能当成稳定的超额来源。",
        "训练段和验证段的 t 在规则之间的秩相关是 {rho}：相对好坏有一些延续，但不够把最好的几条从运气里分出来。",
        "晚一天执行时，最大 t 反而更高（{td_}，p = {pd_}）：t 高的多是慢的趋势规则，收益不集中在信号后的第一天。",
    ],
    "B": [
        "降回撤：{hold}：夏普 {hold_sh}、最大回撤 {hold_mdd}；夏普最高的一条（{bs}）：夏普 {bs_sh}、最大回撤 {bs_mdd}，平均只有 {bs_exp} 的资金在场；{n} 条里夏普超过持有的占 {beat}。",
        "超卖买入的 {os_n} 条规则 t 的中位数 {os_med}（超额为正的占 {os_pos}），其余 {ot_n} 条 {ot_med}，和 BTC 那一组（第 {other} 条）的格局相同，只是弱得多。",
        "McGinley 动态线的 4 条全为负（t 从 {mcg_lo} 到 {mcg_hi}）：它们平均有 {mcg_e_lo} 到 {mcg_e_hi} 的资金在场，等于大部分时间拿着合约付资金费。",
        "训练段和验证段的 t 在规则之间的秩相关是 {rho}。",
    ],
}
DEFECTS = [
    "检验本身偏乐观。把收益和仓位错开几百天再做同样的检验（这时不应该检验出任何东西），40 次里有 5 次 p < 0.05，高于应有的 5%（见 `selftest.py` 第 4 项，第三轮也是 5 次）。"
    "行情有长达数月的涨跌阶段，10 天的块长低估了这种依赖。这里的结论是失败，偏乐观只会让结论更保守。块长换成 5 天和 20 天：BTC 组 p {A_b5}、{A_b20}；10 个币那一组 p {B_b5}、{B_b20}。",
    "假设按收盘价成交。晚一天执行时：BTC 组 p {A_pd_}（最大 t {A_td_}），10 个币那一组 p {B_pd_}（最大 t {B_td_}）。",
    "只做多，不做空，不加杠杆。超额用全区间固定的回归系数计算；仓位随行情变化的规则，这样算出来的超额里可能混有一部分择时以外的东西。",
    "有些指标在不同软件里算法不同。Fisher、Klinger、UT Bot、Coppock、WaveTrend 用的是 TradingView 上的写法，McGinley 用 n 日 EMA 起算，具体都在 `zoo.py`；换一种写法结果会有出入。"
    "`selftest.py` 第 1 项用逐日循环另写了 17 条规则（每一大类都有），只能说明代码和登记的定义一致，不能说明这就是“唯一正确”的版本。",
    "规则清单是凭常见用法和默认参数定的，不是从数据里挑的。没有包括 QQE、Range Filter、Half Trend（算法版本太多），ZigZag 和枢轴反转（要用到之后的 K 线才能确认），"
    "波浪、江恩和主观画线，多个指标的组合、多周期共振、4 小时和周线，这些不在本条的结论之内。",
    "这一批里有不少是第三轮（合集第 30 条）那些指标的近亲：几种均线是普通均线的变种，威廉 %R 和随机指标 KD 几乎是同一个公式，MFI 是带成交量的 RSI，A/D 线和 OBV 类似。"
    "第三轮的结论在登记时是知道的，登记里写明了这一点。",
    "累计 %d 个事先登记的检验，门槛是 0.025 ÷ %d ≈ 0.00022（和第四轮以后的单边门槛一致）；第三轮用的是 0.05 ÷ N。按哪一种，两组的 p 都在 0.05 以上，结论一样。" % (N_CUM, N_CUM),
    "`data/` 里的文件用 `download_data.py --offline` 从原始文件重新合成过一遍，和仓库里的逐个相同（压缩文件比较解压后的内容）；但完整的重新下载（约 7,000 个文件）没有从头到尾重跑过。",
]
OWN_DEFECT = {
    "A": "第 118 条（BTC）：第三轮 BTC 那一组用的是币安公开接口的现货日线、区间到 2026-11-25；这一组用 Binance Vision 的文件，到 2026-10-31，两轮的 BTC 数据来源不同。",
    "B": "第 119 条（10 个币）：两个基准（一直持有 BTC 永续合约、一直持有 10 个币）按价格涨跌算，没有扣资金费，而规则持有合约时付资金费（期间平均每年 BTC {fb_btc}、币池等权 {fb_ew}），"
         "这对规则不利。基准也扣掉资金费再做一遍（登记之外，`tools/diagnostics.py`）：最大 t {fb_t}，p = {fb_p}，仍是失败。每个币按资金的 1/10 计，不计仓位漂移和调回 1/10 的成本，基准同样处理。",
}


def defects():
    dd = {}
    for k in KEYS:
        dd.update({"%s_%s" % (k, a): v for a, v in D[k].items()})
    return [s.format(**dd) for s in DEFECTS]


def fam_table(k):
    rows = ["| 指标 | 条数 | 超额为正 | t 的中位数 | 最好一条 | 它的 t | 类内 p | 训练段 / 验证段 t 中位数 |", "|---|---|---|---|---|---|---|---|"]
    for f in sorted(X[k]["families"], key=lambda f: -f["median_t"]):
        rows.append("| %s | %d | %s | %s | %s | %s | %s | %s / %s |" % (f["family"], f["n"], pu(f["share_pos"], 0), nm(f["median_t"]), f["best"], nm(f["best_t"]), nm(f["p_family"], 3),
                                                             nm(f["median_t_train"]), nm(f["median_t_test"])))
    return "\n".join(rows)


def numbers(k):
    rows = [("全区间收益", "按指标买卖比一直拿着强", HOLD[k] + "：年化 {hold_ret}，夏普 {hold_sh}。夏普最高的规则（{bs}）：年化 {bs_ret}，夏普 {bs_sh}。{n} 条里夏普超过持有的占 {beat}"),
            ("样本外收益", "—", "训练段最好的规则（{tb}）在 2024-01-01 以后：超额 {tb_alpha}/年，t = {tb_test}"),
            ("最大回撤", "—", HOLD[k] + "：{hold_mdd}；夏普最高的规则：{bs_mdd}"),
            ("夏普", "—", "见上"),
            ("交易次数", "—", TRADES[k]),
            ("胜率 / 盈亏比", "—", "不适用：这里检验的是一整批规则，不是某一条"),
            ("最好一条的超额 t", "显著", "{max_t}；全靠运气时最大 t 的 95% 分位 {crit}；Reality Check p = {p}"),
            ("超额为正的规则", "—", "占 {pos}；t > 2 的 {nt2} 条（{t2share}）；t 的中位数 {med}；验证段超额为正的占 {pos_test}")]
    return "| 项目 | 原声称 | 复核结果 |\n|------|--------|----------|\n" + "\n".join("| %s | %s | %s |" % (a, b, c.format(**D[k])) for a, b, c in rows)


def method(k, prefix=""):
    d = D[k]
    return ["- 被检验的规则：" + rule_common(prefix) + POOL[k],
            "- 数据来源与区间：" + DATA_LINE[k].format(**d) + "来源和许可见 [data/README.md](%sdata/README.md)。" % prefix,
            "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写加统计检验。规则清单、统计量和通过标准在计算任何一条规则的收益之前写进了[《%s》](%s%s)，"
            "规则的代码也在那之前写好；两个文件的 SHA-256 记在 [登记哈希.txt](%s登记哈希.txt)（代码当时叫 zoo21.py，公开时改名为 zoo.py，内容没有改）。之后没有增删规则，也没有改参数。" % (
                REG[:-3], prefix, REG, prefix),
            "- 成本假设（手续费、滑点、资金费、借贷利息）：" + COST_LINE[k],
            "- 是否样本外：是。训练段到 2023-12-31，验证段从 2024-01-01 起：只用训练段选出最好的规则，再看它在验证段的表现。",
            ("- 统计量：每条规则的日净收益%s，截距（超额）的 t 值（Newey-West，滞后 10 天）衡量它的择时能力。Reality Check 取 {n} 条规则里 t 的最大值，"
            "用平稳自助法（平均块长 10 天，10,000 次）得到“全都没有择时能力”时这个最大值的分布。通过标准（全部满足）：p < 0.00022（0.025 ÷ 累计 %d 个检验）；"
            "训练段选出的最好规则在验证段超额 t ≥ 2；成本翻倍后 p < 0.05。" % (FACTOR[k], N_CUM)).format(**d)]


def entry_report(k):
    d = D[k]
    one = {"A": "{n} 条指标规则在 BTC 上最好的一条（{best}）超额 t {max_t}，校正“试了 {n} 条”之后 p = {p}，和运气分不出来；它在验证段的超额是 {tb_alpha}/年。",
           "B": "{n} 条指标规则在每季度 10 个币上只有 {nt2} 条 t > 2（{best}，t {max_t}），校正后 p = {p}，和运气分不出来。"}[k]
    L = ["# %d · %s" % (NO[k], TITLE[k]), "",
         "属于 [量化失败合集](%s) 的第 %d 条。第二十一轮事先登记的研究：把第三轮（合集第 30 条）没有测过的 40 种常见指标展开成 145 条日线规则一次测完，再用 Reality Check 校正“试了很多条”。"
         "同一轮的另一组是[第 %d 条](%s)，总览在 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % (ARCHIVE, NO[k], d["other"], FILE["B" if k == "A" else "A"].split("/")[-1]), "",
         "## 一句话结论", "", one.format(**d), "",
         "## 原始声称", ""] + CLAIM + ["", "## 复核方法", ""] + method(k, "../") + ["",
         "## 实际数字", "", numbers(k), "",
         "每一种指标（按 t 的中位数排序；类内 p 是只在这一种指标内部做 Reality Check 的结果，只作描述，不用来判定）：", "", fam_table(k), "",
         "每条规则一行的明细在 [results/rules_%s.csv](../results/rules_%s.csv)。" % (k, k), "",
         "## 失败原因", ""]
    L += ["%d. %s" % (j + 1, s.format(**d)) for j, s in enumerate(REASONS[k])]
    miss = [c for c, v in X[k]["checks"].items() if not v]
    L += ["", "按《%s》第 5 节，没有满足的标准：%s。" % (REG[:-3], "；".join(miss)), "", "## 剩下的东西", ""]
    L += ["- " + s.format(hold=HOLD[k], **d) for s in LEFT[k]]
    L += ["", "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py      # 两组一起，约 20 秒；末尾一行是 “2 / 2 组和归档数字一致”",
                                                      "py selftest.py    # 自检，约 20 秒", "py tools/diagnostics.py   # 登记之外的诊断", "```", "",
                                                      "归档时的完整输出在 [results/output.txt](../results/output.txt)。", "",
                                                      "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in defects()] + ["- " + OWN_DEFECT[k].format(**d)]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def overview():
    rows = ["| # | 组 | 区间 | 最好的一条 | 它的 t | Reality Check p | 95% 分位 | 训练段最好的规则 → 验证段 | 结论 | 档案 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for k in KEYS:
        d = D[k]
        rows.append(("| {no} | %s | {start} 到 {end} | {best} | {max_t} | {p} | {crit} | {tb}：{tb_alpha}/年，t {tb_test} | %s | [详情](%s) |" % (SHORT[k], CONCL[k], FILE[k])).format(**d))
    return "\n".join(rows)


def failure_report():
    a, b = D["A"], D["B"]
    L = ["# 第二十一轮：技术指标规则大全第二批（40 种指标、145 条规则；登记 2 组，2 组失败）", "",
         "属于 [量化失败合集](%s) 的第 %d、%d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, NO["A"], NO["B"]), "",
         "## 一句话结论", "",
         "第三轮没有测过的 40 种常见指标（Hull、KAMA、抛物线 SAR、Aroon、威廉 %R、Stoch RSI、MFI、CMF、UT Bot、Choppiness 等）展开成 145 条日线规则："
         "在 BTC 上最好的一条 t {max_t}（p = {p}），".format(**a) + "在每季度 10 个币上最好的一条 t {max_t}（p = {p}），都和运气分不出来。".format(**b) +
         "超卖买入的 %d 条规则在两组里 t 的中位数都是负的。" % a["os_n"], "",
         "## 原始声称", ""] + CLAIM + ["", "## 复核方法", "",
         "- 被检验的规则：" + rule_common(""),
         "- 两组：**A · BTC**（BTCUSDT 现货，{start} 到 {end}）；".format(**a) + "**B · 每季度 10 个币**（U 本位永续合约，资金费照算，{start} 到 {end}）。".format(**b) + POOL["B"],
         "- 数据：Binance Vision 的官方文件（CC BY-NC-SA 4.0），见 [data/README.md](data/README.md)。",
         "- 复现方式：重写加统计检验。规则清单、统计量和通过标准在计算任何一条规则的收益之前写进了[《%s》](%s)，规则的代码也在那之前写好，SHA-256 记在 [登记哈希.txt](登记哈希.txt)。" % (REG[:-3], REG),
         "- 成本：单边 0.10%，仓位每变一次付一次；B 组币进出币池的买卖同样付，持有的合约付资金费。",
         "- 统计量：每条规则的日净收益对基准回归（A 组对“一直持有 BTC”；B 组对“一直持有 BTC 永续合约”和“一直持有币池里的 10 个币”），截距的 t 值（Newey-West，滞后 10 天）；"
         "Reality Check 取 145 条规则里 t 的最大值，平稳自助法（块长 10 天，10,000 次）。累计 %d 个事先登记的检验，通过要 p < 0.00022，并且训练段（到 2023 年底）选出的最好规则在验证段 t ≥ 2、成本翻倍后 p < 0.05。" % N_CUM,
         "- 自检（`selftest.py`）：17 条规则用逐日循环另写一遍，仓位逐日相同；截短数据后截止日以前的收益和换手完全不变；自助法的块均值另算一遍一致；"
         "错位对照（收益和仓位错开几百天）40 次 p 的中位数 0.53；超额和 t 另用矩阵写法算一遍一致。", "",
         "## 实际数字", "", overview(), "",
         "- BTC：145 条里 {pos} 超额为正，t > 2 的 {nt2} 条，t 的中位数 {med}；成本翻倍 p {p2}，零成本 p {p0}，晚一天执行 p {pd_}。".format(**a),
         "- 10 个币：{pos} 超额为正，t > 2 的 {nt2} 条，t 的中位数 {med}；成本翻倍 p {p2}，零成本 p {p0}，晚一天执行 p {pd_}。".format(**b),
         "- 超卖买入的 {os_n} 条规则（登记之外的分组）：BTC 组 t 中位数 {os_med}，".format(**a) + "10 个币那一组 {os_med}；其余 {ot_n} 条分别是 ".format(**b) +
         "{ot_med} 和 ".format(**a) + "{ot_med}。".format(**b), "",
         "## 失败原因", "",
         "1. **BTC（第 {no} 条）：最好的一条和运气分不出来，到验证段就没了。** 最好的“{best}”t {max_t}，全靠运气时最大 t 的 95% 分位 {crit}，p = {p}；"
         "它也是训练段最好的规则（训练段 t {tb_t}），验证段超额 {tb_alpha}/年（t {tb_test}）。成本翻倍 p {p2}。".format(**a),
         "2. **10 个币（第 {no} 条）：只有 1 条 t > 2。** 最好的“{best}”t {max_t}，95% 分位 {crit}，p = {p}；它在验证段 t {tb_test}，没到 2。成本翻倍 p {p2}，晚一天执行 p {pd_}。".format(**b), "",
         "## 剩下的东西", "",
         "- 和第三轮一样：BTC 上趋势类作为一类是正的（均线的变种、趋势状态的 19 种指标里 {t_half} 种 t 的中位数在 0.5 以上），超卖买入是负的；单独哪一条都和运气分不出来。".format(**a),
         "- 降回撤：BTC 一直持有夏普 {hold_sh}、回撤 {hold_mdd}，夏普最高的规则 {bs_sh}、{bs_mdd}；".format(**a) +
         "10 个币一直持有夏普 {hold_sh}、回撤 {hold_mdd}，夏普最高的规则 {bs_sh}、{bs_mdd}。可以当风控，不能当成稳定的超额来源。".format(**b), "",
         "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py          # 两组一起，约 20 秒；末尾一行是 “2 / 2 组和归档数字一致”",
                                                  "py selftest.py        # 自检，约 20 秒", "py tools/diagnostics.py   # 登记之外的诊断",
                                                  "py download_data.py   # 可选：从 Binance Vision 重新下载、合成 data/（约 7,000 个文件）", "```", "",
                                                  "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in defects()] + ["- " + OWN_DEFECT[k].format(**D[k]) for k in KEYS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**技术指标规则大全第二批**：属于 [量化失败合集 quant-failure-archive](%s) 的第 %d、%d 条（第二十一轮事先登记的研究）。" % (ARCHIVE, NO["A"], NO["B"]), "",
         "第三轮（合集第 30 条）没有测过的 40 种常见指标，展开成 145 条只做多的日线规则，在 BTC 和每季度 10 个币上各测一遍，用 Reality Check 校正“试了 145 条”。两组都失败。", "",
         "| # | 组 | 结论 | 档案 |", "|---|---|---|---|"]
    L += ["| %d | %s | %s | [%s](%s) |" % (NO[k], SHORT[k], CONCL[k], FILE[k].split("/")[-1], FILE[k]) for k in KEYS]
    L += ["",
          "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)",
          "- 测之前写下的规则清单和通过标准：[%s](%s)，它和规则代码的 SHA-256 在 [登记哈希.txt](登记哈希.txt)" % (REG, REG),
          "- 复现：`py verify.py`（需要 pandas、numpy），结果写到 `results/output.txt`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`",
          "- 代码：`zoo.py`（145 条规则）、`specs.py`（读数据、收益、Reality Check、判定）、`selftest.py`、`tools/diagnostics.py`、`tools/make_reports.py`（把归档数字填进档案）",
          "- 数据：`data/`，Binance Vision 的 BTCUSDT 现货日线、48 个 U 本位永续合约的日线和资金费、每季度的币池（来源和许可见 [data/README.md](data/README.md)）；"
          "`download_data.py` 可以重新下载，`build_data.py` 从原始文件合成",
          "- 每条规则一行的明细：`results/rules_A.csv`（BTC）、`results/rules_B.csv`（10 个币）", "",
          "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py", "```", "",
                                "这些都是回测统计，不构成任何投资建议。", ""]
    return "\n".join(L)


def main_rows():
    key = {"A": "最大 t {max_t}，校正“试了 145 条”后 p **{p}**；训练段最好的规则验证段 t **{tb_test}**",
           "B": "最大 t {max_t}，校正后 p **{p}**；145 条里 t > 2 的只有 {nt2} 条"}
    return ["| %d | 日线 · %s | **确认失败**（%s） | %s | [%s · %s](%s) |" % (NO[k], TITLE[k], CONCL[k][5:-1], key[k].format(**D[k]), REPO, k, BLOB + FILE[k]) for k in KEYS]


def main_section():
    a, b = D["A"], D["B"]
    L = ["### %d–%d · 第二十一轮事先登记的研究：技术指标规则大全第二批（共用一个仓库）" % (NO["A"], NO["B"]), "",
         "第三轮（第 30 条）测过 21 类、467 条指标规则；这一轮把它没有的 40 种常见指标（%s）展开成 145 条只做多的日线规则，在 BTC 和每季度 10 个币上各测一遍。"
         "规则清单和通过标准同样是事先登记的（[%s](%s)）。**登记 2 组，2 组失败**。" % (INDICATORS, REG, BLOB + REG), "",
         "- 累计 %d 个事先登记的检验，Reality Check 的门槛 p < 0.00022。Binance Vision 的 BTCUSDT 现货日线和 48 个永续合约的日线、资金费；单边 0.10%%。" % N_CUM,
         "- 和第三轮一样：BTC 上趋势类作为一类是正的，超卖买入的规则是负的（BTC 组 {os_med}，".format(**a) + "10 个币那一组 {os_med}），单独哪一条都和运气分不出来。".format(**b),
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
    json.dump(dict(study="第二十一轮事先登记：技术指标规则大全第二批（40 种指标、145 条日线规则）", threshold_p=P_PASS, registered=2, failed=2, cumulative_registered=N_CUM,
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
