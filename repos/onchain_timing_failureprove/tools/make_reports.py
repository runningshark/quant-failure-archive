# -*- coding: utf-8 -*-
"""
生成 reports/ 下 5 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json，不手抄。
用法：  py tools/make_reports.py
合集总仓库 README 里 49–53 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import specs               # noqa: E402

REPO = "onchain_timing_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
E = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
IDS = [s["id"] for s in specs.SPECS]
N_REG, N_CUM = 6, 45                      # 这一轮登记的候选数；累计登记的候选数
M = lambda s: s.replace("-", "−")
pc = lambda x, d=1: "—" if x is None else ("%.*f%%" % (d, 0.0) if round(100 * x, d) == 0 else M("%+.*f%%" % (d, 100 * x)))
pc0 = lambda x: "—" if x is None else M("{:+,.0f}%".format(100 * x))
pu = lambda x, d=1: "—" if x is None else M("%.*f%%" % (d, 100 * x))
nm = lambda x, d=2: "—" if x is None else M("%.*f" % (d, x if round(x, d) != 0 else 0.0))
mult = lambda x: "{:,.0f}".format(1 + x) if 1 + x >= 100 else "%.1f" % (1 + x)
usd = lambda x: "{:,.0f}".format(x)
pv = lambda p: "%.3f" % p if p >= 0.001 else "%.4f" % p
bold = lambda s: "**" + s.replace("（", "**（", 1) if "（" in s else "**" + s + "**"
ym = lambda d: d[:7]
SLUG = {"O1": "mvrv_valuation", "O2": "exchange_balance", "O3": "active_addresses", "O4": "hash_ribbons", "O5": "puell_multiple"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"O1": "日线 · MVRV 估值择时（高于 3.5 离场，低于 1 回场）", "O2": "日线 · 交易所余额下降就持有", "O3": "日线 · 活跃地址上升就持有",
         "O4": "日线 · 哈希率带（矿工投降期间空仓）", "O5": "日线 · Puell 倍数择时（高于 4 离场，低于 0.5 回场）"}
CONCL = {"O1": "确认失败（不显著，14 年只离场 3 次）", "O2": "确认失败（没有信号）", "O3": "确认失败（2020 年以后失效）",
         "O4": "确认失败（没有信号）", "O5": "确认失败（顶部线再也没碰到，2020 年以后没有交易）"}
COMMON = "只做 BTC 现货，满仓或空仓（空仓拿现金，不计利息）。第 t 天收盘时做决定，只用到第 t−1 天为止的指标，仓位从第 t+1 天开始吃收益；每次进出各付 0.10%。"
RULE = {
    "O1": "MVRV = 市值 ÷ 已实现市值（已实现市值：每个币按它最后一次在链上转账时的价格计价，加起来）。开始时满仓；MVRV 升到 3.5 以上就空仓；空仓期间 MVRV 跌到 1.0 以下重新满仓。" + COMMON,
    "O2": "交易所里的 BTC 数量（已识别的交易所地址上的余额）比 30 天前少，就满仓；否则空仓。" + COMMON,
    "O3": "活跃地址数的 30 日均值高于 365 日均值，就满仓；否则空仓。" + COMMON,
    "O4": "哈希率的 30 日均值不低于 60 日均值，就满仓；低于（“矿工投降”）就空仓。" + COMMON,
    "O5": "Puell 倍数 = 当天新发行的币的美元价值 ÷ 它过去 365 天的均值。开始时满仓；Puell 倍数升到 4 以上就空仓；空仓期间跌到 0.5 以下重新满仓。" + COMMON,
}
SRC = {"O1": "Murad Mahmudov、David Puell《Bitcoin Market-Value-to-Realized-Value (MVRV) Ratio》（2018 年 10 月）。",
       "O2": "没有单一出处，是各家链上数据网站通用的读法。例如 CryptoQuant 的使用说明：流入交易所增加多半是看跌，流出增加多半是看涨。",
       "O3": "Glassnode 的“活跃地址动量”（Active Address Momentum），2022 年在它的周报里提出。",
       "O4": "Charles Edwards《Hash Ribbons & Bitcoin Bottoms》（2019 年 10 月）。",
       "O5": "David Puell 2019 年 3 月提出；介绍文章是 cryptopoiesis《The Puell Multiple: A New Barometer of Bitcoin’s Market Cycles》（2019 年 4 月）。"}
CLAIMED = {"O1": "原文给了两条线：高于 3.7 是高估，低于 1 是低估。",
           "O2": "币从交易所流出（余额下降）说明有人提走长期持有，抛压小，看涨；流入（余额上升）说明准备卖，看跌。",
           "O3": "活跃地址的月均值高于年均值，说明链上活动在扩张、网络基本面在改善；低于则是收缩。",
           "O4": "哈希率的 30 日均线跌破 60 日均线是矿工投降；30 日线收复 60 日线、并且价格的 10 日均线回到 20 日均线之上，是买点。作者称它可能是比特币最强的买入信号。",
           "O5": "各家数据网站（Glassnode、CryptoQuant 等）的读法：高于 4 是顶部区（矿工收入远高于过去一年的平均），低于 0.5 是底部区。"}
CLAIMDATA = {"O1": "原文看的是 2018 年以前的比特币历史。没有成本假设，也没有给完整的进出规则。", "O2": "—",
             "O3": "是一张图的读法，不是完整的交易规则。", "O4": "原文回看的是 2019 年以前各次买点之后的涨幅。没有卖出规则。", "O5": "看的是 2019 年以前的历史。没有完整的进出规则。"}


def trips_text(lst, short=False):
    out = []
    for x in lst:
        a = "%s 离场（%s 美元）" % (ym(x["out"]) if short else x["out"], usd(x["p_out"]))
        b = "%s 回场（%s 美元）" % (ym(x["back"]) if short else x["back"], usd(x["p_back"])) if x["back"] else "到期末还没回场"
        out.append(a + "→ " + b)
    return "；".join(out)


def g(i):
    r = E[i]
    st, k, io, sh, va, yr, rc, o_ = r["stats"], r["key"], r["in_out"], r["shift"], r["variants"], r["yearly"], r["recent"], r["other"]
    a, tr, te = st["all"], st["train"], st["test"]
    vl = list(va.values())
    o = dict(alpha=pc(a["alpha"]), t=nm(a["t"]), a_tr=pc(tr["alpha"]), t_tr=nm(tr["t"]), a_te=pc(te["alpha"]), t_te=nm(te["t"]), p=pv(sh["p"]), p_pct=pu(sh["p"]), nshift="{:,}".format(sh["n"]),
             ret=pc(a["ret"]), sharpe=nm(a["sharpe"]), mdd=pu(a["mdd"]), hret=pc(a["hold_ret"]), hsharpe=nm(a["hold_sharpe"]), hmdd=pu(a["hold_mdd"]),
             mult=mult(r["total"]), hmult=mult(r["hold_total"]), cagr=pc(a["cagr"]), hcagr=pc(a["hold_cagr"]), inm=pu(r["in_market"], 0), in_te=pu(k["in_test"], 0),
             sw=r["switches"], sw_tr=k["sw_train"], sw_te=k["sw_test"], beta=nm(a["beta"]),
             in_share=pu(io["in"]["share"], 0), in_ret=pc(io["in"]["ret"]), in_vol=pu(io["in"]["vol"]), out_share=pu(io["out"]["share"], 0), out_ret=pc(io["out"]["ret"]), out_vol=pu(io["out"]["vol"]),
             n_out=r["trips"]["n"], n_good=r["trips"]["good"], n_bad=r["trips"]["n"] - r["trips"]["good"], trips=trips_text(r["trips"]["list"], short=True),
             c2=pc(r["stress"]["成本翻倍"]["alpha"]), c2t=nm(r["stress"]["成本翻倍"]["t"]), lag2=pc(r["stress"]["指标再晚两天"]["alpha"]), zc=pc(r["stress"]["零成本"]["alpha"]),
             vars_="、".join(pc(v["alpha"]) for v in vl), vmax=nm(max(v["t"] for v in vl)), n_vneg=sum(1 for v in vl if v["alpha"] < 0),
             r_total=pc0(rc["total"]), r_hold=pc0(rc["hold_total"]), r_alpha=pc(rc["alpha"]), r_t=nm(rc["t"]), r_in=pu(rc["in_market"], 0),
             start=r["start"], end=r["end"], years="%.1f" % a["years"])
    for y, v in yr.items():
        o["y" + y], o["h" + y], o["in" + y] = pc0(v["ret"]), pc0(v["hold"]), pu(v["in_market"], 0)
        o["yu" + y], o["hu" + y] = pc0(v["ret"]).lstrip("+"), pc0(v["hold"]).lstrip("+")       # 不带正号的写法，用在“涨 …”“赚 …”后面
    for kk, v in zip(("v1", "v2", "v3", "v4"), vl):
        o[kk], o[kk + "t"] = pc(v["alpha"]), nm(v["t"])
    if "peaks" in o_:
        for y, v in o_["peaks"].items():
            o["pk" + y] = "%.2f" % v
        o["last_above"] = o_["last_above"]
    if i == "O1":
        q, sw = o_["orig"], o_["sweep"]
        assert q["trips"][1]["out"].startswith("2017-12") and r["trips"]["list"][1]["out"].startswith("2017-06"), "2017 年离场的月份变了，文字要跟着改"
        assert all(x["alpha"] > 0 for x in sw)
        o.update(o_alpha=pc(q["alpha"]), o_t=nm(q["t"]), o_p=pv(q["p"]), o_ttr=nm(q["t_train"]), o_tte=nm(q["t_test"]), o_mult=mult(q["total"]),
                 o_out17=usd(q["trips"][1]["p_out"]), out17=usd(r["trips"]["list"][1]["p_out"]),
                 sw_tmin=nm(min(x["t"] for x in sw)), sw_tmax=nm(max(x["t"] for x in sw)), sw_amin=pc(min(x["alpha"] for x in sw), 0), sw_amax=pc(max(x["alpha"] for x in sw), 0),
                 sw_lo="、".join("%s" % nm(x["t"]) for x in sw if x["top"] <= 3.6), sw_mid="、".join(nm(x["t"]) for x in sw if 3.7 <= x["top"] <= 3.9), sw_hi="、".join(nm(x["t"]) for x in sw if x["top"] >= 4.0),
                 sw_lo_min=nm(min(x["t"] for x in sw if x["top"] <= 3.6)), sw_lo_max=nm(max(x["t"] for x in sw if x["top"] <= 3.6)),
                 sw_mid_min=nm(min(x["t"] for x in sw if 3.7 <= x["top"] <= 3.9)), sw_mid_max=nm(max(x["t"] for x in sw if 3.7 <= x["top"] <= 3.9)),
                 sw_hi_min=nm(min(x["t"] for x in sw if x["top"] >= 4.0)), sw_hi_max=nm(max(x["t"] for x in sw if x["top"] >= 4.0)))
    if i == "O5":
        o.update(lo2022="%.2f" % o_["lows"]["2022"], lo2021="%.2f" % o_["lows"]["2021"])
        assert o_["lows"]["2021"] < 0.5 and o_["lows"]["2022"] < 0.5
        assert k["sw_test"] == 0, "验证段有交易了，文字要跟着改"
    if i == "O4":
        e = o_["events"]
        o.update(n_rec=e["n_rec"], n_conf=e["n_conf"], n_conf_te=e["n_conf_test"])
        for key in ("rec", "conf", "cross", "anyday"):
            for d in ("90", "180", "365"):
                o["%s%s" % (key, d)], o["%s%su" % (key, d)], o["%s%sn" % (key, d)] = pc0(e[key][d]["median"]), pu(e[key][d]["up"], 0), e[key][d]["n"]
    if i == "O3":
        assert all(yr[y]["ret"] > 0 and yr[y]["hold"] > 0 for y in ("2023", "2024")), "2023、2024 年的正负变了，文字要跟着改"
    if i == "O2":
        assert all(yr[y]["hold"] > 0 for y in ("2013", "2017", "2020"))
        it = r["in_out_test"]
        o.update(te_in_ret=pc(it["in"]["ret"]), te_out_ret=pc(it["out"]["ret"]), te_in_share=pu(it["in"]["share"], 0))
        assert io["in"]["ret"] < io["out"]["ret"] and it["in"]["ret"] < it["out"]["ret"], "O2 的方向变了，文字要跟着改"
    return o


REASONS = {
    "O1": ["**没过门槛，离“待观察”只差一条。** 择时超额年化 {alpha}（t = {t}），门槛是 3.3；训练段 t = {t_tr}，验证段 t = {t_te}。平移检验 p = {p}：把仓位整体前后挪动，有 {p_pct} 的挪法不比真实的差，“待观察”要求不超过 5%。",
           "**14 年只离场 {n_out} 次，其中 {n_bad} 次回场价比离场价高。** {trips}。规则把 1 变成 {mult}，一直持有是 {hmult}。",
           "**超额来自少承担了波动，不是躲开了下跌。** 空仓的日子（占 {out_share}）BTC 平均每天的涨幅折成一年是 {out_ret}，和持有的日子（{in_ret}）差不多；不同的是波动，空仓期间年化 {out_vol}，持有期间 {in_vol}。回归里贝塔只有 {beta}，所以算出来是正的超额，钱却比一直持有少。最大回撤是 {mdd}，一直持有是 {hmdd}。",
           "**结论取决于顶部线差 0.2（登记之外的重算）。** 原文的顶部线是 3.7，登记时写的是 3.5。换成 3.7：择时超额 {o_alpha}，t = {o_t}，平移检验 p = {o_p}，仍然不到 3.3。差别只来自一次交易：2017 年的离场从 6 月（{out17} 美元）变成了 12 月（{o_out17} 美元）。顶部线从 3.0 到 4.2 每隔 0.1 算一遍，3.0–3.6 的 t 在 {sw_lo_min} 到 {sw_lo_max} 之间，3.7–3.9 在 {sw_mid_min} 到 {sw_mid_max} 之间，4.0 以上又回到 {sw_hi_min} 左右（2021 年不再离场）。",
           "**顶部线一轮比一轮够不着。** 每轮牛市 MVRV 的最高值：2013 年 {pk2013}，2017 年 {pk2017}，2021 年 {pk2021}，2024 年 {pk2024}，2025 年 {pk2025}。3.5 最后一次被碰到是 {last_above}。2023 年以后规则一直满仓，2025 年的高点和之后的下跌它都没有任何动作。"],
    "O2": ["**没有信号。** 择时超额年化 {alpha}（t = {t}）；训练段 {a_tr}（t = {t_tr}），验证段 {a_te}（t = {t_te}）；平移检验 p = {p}。",
           "**涨得多的反而是余额上升的日子。** 余额下降、规则持有的日子占 {in_share}，这些日子 BTC 平均每天的涨幅折成一年是 {in_ret}；余额上升、规则空仓的日子占 {out_share}，折成一年是 {out_ret}。只看 2020 年以后也一样：{te_in_ret} 对 {te_out_ret}。差别不显著，但方向和说法相反。",
           "**错过了大部分涨幅。** 规则把 1 变成 {mult}，一直持有是 {hmult}。2013 年它只有 {in2013} 的时间在场（那一年 BTC 涨 {hu2013}），2017 年 {in2017}（BTC 涨 {hu2017}），2020 年 {in2020}（BTC 涨 {hu2020}）。",
           "**变体里有两个好看一些，主规则撑不起来。** 和 7 天前比 {v1}（t = {v1t}），和 90 天前比 {v2}（t = {v2t}），改用净流量 {v3}（t = {v3t}），改用余额占流通量的比例 {v4}（t = {v4t}）。四个都没有到门槛，主规则的 t 只有 {t}。",
           "**换手多。** 进出 {sw} 次；成本翻倍后择时超额剩 {c2}。"],
    "O3": ["**全区间不显著。** 择时超额年化 {alpha}（t = {t}），平移检验 p = {p}。",
           "**2020 年以后没有了。** 训练段 {a_tr}（t = {t_tr}），验证段 {a_te}（t = {t_te}）。",
           "**最近一轮牛市它基本不在场。** 2024 年 BTC 涨 {hu2024}，规则只有 {in2024} 的时间持有，赚 {yu2024}；2023 年 BTC 涨 {hu2023}，规则赚 {yu2023}。2023 年以后合计：规则 {r_total}，一直持有 {r_hold}，持仓时间 {r_in}。这种读法是 2022 年提出的，这一段才是它真正的样本外。",
           "**变体全部为正，但都不显著。** 30 日对 180 日、90 日对 365 日、14 日对 365 日、换成交易笔数，依次是 {vars_}，t 最高 {vmax}。",
           "**钱比一直持有少，回撤一样大。** 规则把 1 变成 {mult}，一直持有是 {hmult}；最大回撤 {mdd} 对 {hmdd}。"],
    "O4": ["**没有信号。** 择时超额年化 {alpha}（t = {t}）；训练段 {a_tr}（t = {t_tr}），验证段 {a_te}（t = {t_te}）；平移检验 p = {p}。",
           "**“投降期”涨得少一些，但不值得躲。** 哈希率 30 日线在 60 日线之下的日子占 {out_share}，这些日子 BTC 平均每天的涨幅折成一年是 {out_ret}，其余日子 {in_ret}。差别不显著；规则把 1 变成 {mult}，一直持有是 {hmult}，最大回撤一样大（{mdd} 对 {hmdd}）。",
           "**变体有正有负。** 30 日对 90 日 {v1}，60 日对 120 日 {v2}，20 日对 60 日 {v3}，加上原文的价格确认 {v4}（t = {v4t}）。",
           "**当成买点看（原文的本意；登记之外，只是描述）。** 2012 年以来 30 日线收复 60 日线一共 {n_rec} 次，之后 90 天涨幅的中位数是 {rec90}、上涨的占 {rec90u}，和任意一天买入（{anyday90}、{anyday90u}）没有差别。再加上价格确认后是 {n_conf} 次，之后 90 天的中位数 {conf90}、上涨的占 {conf90u}（能算的 {conf90n} 次），比任意一天高，也比只看价格均线金叉（{cross90}、{cross90u}）高。拉长到 180 天和 365 天差别就小了（{conf180} 对 {anyday180}，{conf365} 对 {anyday365}）。这些数字没有做显著性检验，窗口之间互相重叠，不能当成结论。"],
    "O5": ["**没过门槛。** 择时超额年化 {alpha}（t = {t}）；训练段 {a_tr}（t = {t_tr}）。",
           "**2020 年以后一次都没动。** Puell 倍数最后一次高于 4 是 {last_above}。每轮牛市的最高值：2013 年 {pk2013}，2017 年 {pk2017}，2021 年 {pk2021}，2024 年 {pk2024}，2025 年 {pk2025}，一轮比一轮低，固定的 4 够不着了。验证段规则全程满仓，和一直持有完全一样，择时超额是 0。",
           "**全部结论来自 {n_out} 次离场。** {trips}。一次回场价比离场价高，一次低。平移检验 p = {p}，但两次交易撑不起任何结论。",
           "**钱比一直持有少。** 规则把 1 变成 {mult}，一直持有是 {hmult}；最大回撤 {mdd} 对 {hmdd}。和 MVRV 那一条一样，超额来自空仓的那段时间波动特别大（{out_vol}，持有期间 {in_vol}），不是那段时间跌了（空仓期间 BTC 平均每天的涨幅折成一年是 {out_ret}）。",
           "**变体。** 顶部线 3、顶部线 5、底部线 0.6、底部线 0.4，依次是 {vars_}，t 最高 {vmax}。"],
}
ONE = {"O1": "登记的版本（高于 3.5 离场、低于 1 回场）择时超额 {alpha}，t {t}，平移检验 p {p}，没过门槛；14 年只离场 {n_out} 次，结论取决于顶部线取多少。",
       "O2": "择时超额 {alpha}，t {t}；验证段 {a_te}。余额下降的日子里 BTC 涨得比余额上升的日子少。",
       "O3": "择时超额 {alpha}，t {t}；训练段 {a_tr}（t {t_tr}），2020 年以后是 {a_te}。",
       "O4": "择时超额 {alpha}，t {t}；验证段 {a_te}；变体有正有负。",
       "O5": "择时超额 {alpha}，t {t}；顶部线 4 在 {last_above} 之后再也没碰到过，2020 年以后这条规则一次都没动。"}
LEFT = {
    "O1": "择时超额一直是正的，顶部线从 3.0 到 4.2 都是（{sw_amin} 到 {sw_amax}），训练段和验证段也都为正。原文的 3.7 事后重算 t = {o_t}、平移检验 p = {o_p}，但那是看了结果之后才用的线，样本只有 3 次离场，而且 2024–2025 这一轮 MVRV 最高只到 {pk2024}，按哪条线都没有信号。要把它当成候选，需要一条不依赖固定数值的规则，另外登记，等新的周期来验证。",
    "O2": "没有。",
    "O3": "没有。训练段的结果（t = {t_tr}）在 2020 年以后没有延续。",
    "O4": "“收复并且价格确认”之后 90 天的涨幅比平时高（中位数 {conf90} 对 {anyday90}），这是事后看到的描述，能算的只有 {conf90n} 次。要当成候选，需要另外登记成一条完整的规则（买入后持有多久、什么时候卖）。",
    "O5": "没有可以交易的东西。底部线 0.5 在 2021 年和 2022 年又被碰到过（最低 {lo2021} 和 {lo2022}），但规则当时本来就满仓，没有动作；“低于 0.5 买入”单独作为买点没有在这里检验。",
}
KEYNUM = {"O1": "择时超额 {alpha}，t **{t}**，平移检验 p {p}；14 年只离场 {n_out} 次，钱比一直持有少（{mult} 倍对 {hmult} 倍）；原文的 3.7 事后重算 t {o_t}，也没过 3.3",
          "O2": "择时超额 {alpha}，t **{t}**；验证段 {a_te}；余额上升的日子 BTC 反而涨得多（{out_ret} 对 {in_ret}）",
          "O3": "择时超额 {alpha}，t **{t}**；训练段 t {t_tr}，验证段 **{a_te}**；2024 年 BTC 涨 {hu2024}，它只有 {in2024} 的时间在场",
          "O4": "择时超额 {alpha}，t **{t}**；验证段 {a_te}；变体有正有负",
          "O5": "择时超额 {alpha}，t **{t}**；顶部线 4 在 {last_above} 之后再没碰到，2020 年以后 **0 次交易**"}
DEFECTS = [
    "数据是 Coin Metrics 社区数据的一份快照，到 2026-05-23 为止（它公开的数据仓库在 2026-05-24 之后没有再更新），比合集里其他条目短半年。",
    "只测了 BTC 现货的满仓 / 空仓。没有测做空、杠杆和别的币；空仓期间的现金没有计利息。",
    "指标统一晚一天使用（第 t 天收盘时只用到第 t−1 天的指标）。再晚两天的结果见 `verify.py` 输出里的“压力测试”。",
    "价格用的是 Coin Metrics 的参考价，不是某一家交易所的成交价；和币安 BTCUSDT 的日收盘价相比，差的中位数约 0.13%。",
    "同一项研究累计登记了 %d 个候选，t 的门槛因此定在 %.1f。" % (N_CUM, specs.HURDLE),
    "这一轮登记了 %d 个候选，另有 1 个（稳定币供应增长）没有被判为失败，属于“待观察”，不在失败档案里，这里不放它的代码和结果。" % N_REG,
]
OWN_DEFECT = {
    "O1": "登记时凭印象把顶部线写成了 3.5，原文是 3.7。登记之后没有改，判定按 3.5；3.7 的结果作为登记之外的参考列在上面。",
    "O2": "交易所余额依赖 Coin Metrics 对交易所地址的识别，这份识别是不断补充的：今天文件里的历史数字和当时能看到的不完全一样，早年覆盖的交易所也少。这一条对结果偏乐观，结论仍然是没有信号。",
    "O3": "这种读法是 2022 年提出的，登记的分界是 2020 年；2023 年以后单独算的结果列在上面。",
    "O4": "原文是一个买点指标，没有卖出规则。这里检验的“投降期间空仓”是从它推出来的做法，不是原文的原样；原文的买点只做了描述，没有做检验。",
    "O5": "验证段规则没有任何动作，所以验证段的择时超额是 0，t 值没有定义。",
}


def numbers(i):
    r, d = E[i], g(i)
    rows = [("择时超额（年化）", "能躲开顶部、接到底部", "%s，t = %s（%s 到 %s）" % (d["alpha"], d["t"], r["start"], r["end"])),
            ("样本外", "—", "2020-01-01 以后：择时超额 %s，t = %s；这一段持仓时间 %s，进出 %d 次" % (d["a_te"], d["t_te"], d["in_te"], d["sw_te"])),
            ("平移检验", "—", "p = %s（%s 种平移）" % (d["p"], d["nshift"])),
            ("累计", "—", "规则把 1 变成 %s（年复利 %s）；一直持有变成 %s（年复利 %s）" % (d["mult"], d["cagr"], d["hmult"], d["hcagr"])),
            ("最大回撤", "—", "规则 %s；一直持有 %s" % (d["mdd"], d["hmdd"])),
            ("夏普", "—", "规则 %s；一直持有 %s" % (d["sharpe"], d["hsharpe"])),
            ("交易次数", "—", "进出 %d 次，持仓时间 %s" % (d["sw"], d["inm"])),
            ("胜率 / 盈亏比", "—", "离场 %d 次，其中回场价比离场价低的 %d 次" % (d["n_out"], d["n_good"]))]
    return "| 项目 | 原声称 | 复核结果 |\n|------|--------|----------|\n" + "\n".join("| %s | %s | %s |" % x for x in rows)


def yearly(i):
    rows = ["| 年份 | 规则 | 一直持有 | 持仓时间 |", "|---|---|---|---|"]
    for y, v in E[i]["yearly"].items():
        rows.append("| %s | %s | %s | %s |" % (y, pc0(v["ret"]), pc0(v["hold"]), pu(v["in_market"], 0)))
    return "\n".join(rows)


def entry_report(i):
    r, d = E[i], g(i)
    L = ["# %d · %s（%s）" % (r["no"], r["name"], i), "",
         "属于 [量化失败合集](%s)。这一条来自第九轮事先登记的研究（链上指标择时），和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
         "## 一句话结论", "", ONE[i].format(**d), "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC[i],
         "- 声称的收益、回撤、样本外区间：" + CLAIMED[i],
         "- 声称使用的数据与成本假设：" + CLAIMDATA[i], "",
         "## 复核方法", "",
         "- 被检验的规则：" + RULE[i],
         "- 数据来源与区间：Coin Metrics 社区数据（CC BY-NC 4.0，见 [data/README.md](../data/README.md)）的比特币日数据。回测区间 %s 到 %s。" % (r["start"], r["end"]),
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第九轮.md》](../事先登记_第九轮.md)，文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)；之后没有改过。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：每次进出各 0.10%。另做成本翻倍、指标再晚两天的压力测试。",
         "- 是否样本外：是。训练段到 2019-12-31，验证段从 2020-01-01 起。",
         "- 判定用的统计量：择时超额，也就是把规则每天的净收益对 BTC 当天的涨跌做回归后的截距。通过标准要求全区间 t ≥ %.1f、两段各自 t ≥ 2、平移检验 p ≤ 0.001。两个量的含义见 [FAILURE_REPORT.md](../FAILURE_REPORT.md) 的“复核方法”。" % specs.HURDLE, "",
         "## 实际数字", "", numbers(i), "", "分年度（规则和一直持有是当年的累计涨跌）：", "", yearly(i), "",
         "## 失败原因", ""]
    L += ["%d. %s" % (k + 1, s.format(**d)) for k, s in enumerate(REASONS[i])]
    miss = [k for k, v in r["checks"].items() if not v]
    L += ["", "按《事先登记_第九轮.md》第 5 节，没有满足的标准：" + "；".join(miss) + "。", "",
          "## 剩下的东西", "", LEFT[i].format(**d), "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py %s" % i, "```", "",
          "归档时的完整输出在 [results/output.txt](../results/output.txt)。", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in [OWN_DEFECT[i]] + DEFECTS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def overview():
    rows = ["| # | 编号 | 策略 | 结论 | 择时超额 | t | 样本外 t | 平移检验 p | 累计（规则 / 持有） | 最大回撤（规则 / 持有） | 档案 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i in IDS:
        r, d = E[i], g(i)
        rows.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s / %s | %s / %s | [详情](%s) |" % (
            r["no"], i, r["name"], CONCL[i], d["alpha"], d["t"], d["t_te"], d["p"], d["mult"], d["hmult"], d["mdd"], d["hmdd"], FILE[i]))
    return "\n".join(rows)


def failure_report():
    D = {i: g(i) for i in IDS}
    d1, d5 = D["O1"], D["O5"]
    L = ["# 第九轮：链上指标择时（登记 %d 个候选，%d 个失败）" % (N_REG, len(IDS)), "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "## 一句话结论", "",
         "MVRV、交易所余额、活跃地址、哈希率带、Puell 倍数：拿来决定“该不该持有比特币”，5 个全部没有通过。估值类的两个（MVRV、Puell 倍数）择时超额是正的，但 14 年只有两三次交易，撑不起结论；另外三个没有信号。", "",
         "## 原始声称", "",
         "- 作者 / 出处：MVRV（Mahmudov、Puell，2018）；Puell 倍数（Puell，2019）；哈希率带（Edwards，2019）；活跃地址动量（Glassnode，2022）；交易所余额是各家数据网站通用的读法。",
         "- 声称的收益、回撤、样本外区间：分别见五份档案。共同点是都靠回看历史图表上的几个顶和底。",
         "- 声称使用的数据与成本假设：都没有给完整的进出规则和成本假设。", "",
         "## 复核方法", "",
         "- 数据来源与区间：Coin Metrics 社区数据（CC BY-NC 4.0，见 [data/README.md](data/README.md)）的比特币日数据，2012-01-01 到 %s。" % specs.DATA_END.date(),
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。测之前把 %d 个候选的规则和通过标准写进[《事先登记_第九轮.md》](事先登记_第九轮.md)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)）。" % N_REG,
         "- 做法：只做 BTC 现货，满仓或空仓。第 t 天收盘时做决定，只用到第 t−1 天为止的指标。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：每次进出各 0.10%。",
         "- 是否样本外：是。这些指标大多是 2017–2019 年提出的，训练段到 2019 年底，验证段从 2020 年起。",
         "- 判定用的统计量是**择时超额**。只做多的规则光看收益没有意义（这段时间比特币自己涨了一万多倍）。做法是把规则每天的净收益对 BTC 当天的涨跌做回归，截距（年化）就是择时超额：扣掉“只是持有了一部分 BTC”之后还剩多少。它为正不等于比一直持有赚得多，只说明按承担的波动算更划算。",
         "- **平移检验**：这类规则几个月甚至几年才换一次仓，t 值可能高估把握。把整条仓位序列相对价格前后挪动（挪 180 天到 N−180 天的每一种，首尾相接），看有多大比例的挪法不比真实的差，这个比例就是 p。",
         "- 门槛：累计 %d 个主检验，Bonferroni 校正后是 3.26，取 t ≥ %.1f；平移检验要求 p ≤ 0.001。" % (N_CUM, specs.HURDLE),
         "- 自检（`selftest.py`）：截短数据后截止日之前每一天的仓位完全不变；不用 pandas、用逐天的循环把 5 条规则的仓位、净收益、择时超额重算一遍，完全一致；平移检验用循环重算，完全一致；把仓位换成和价格无关的随机序列，t 以 0 为中心、标准差约 1，平移检验的 p 大致均匀。", "",
         "## 实际数字", "", overview(), "",
         "## 失败原因", "",
         "1. **估值类指标的样本太少。** MVRV 14 年只离场 {n_out} 次，其中 {n_bad} 次回场价比离场价高；择时超额 t = {t}，平移检验 p = {p}。把顶部线从登记的 3.5 换成原文的 3.7，t 变成 {o_t}，差别只来自 2017 年那一次离场是 6 月还是 12 月。".format(**d1)
         + "Puell 倍数只离场 {n_out} 次，t = {t}。".format(**d5),
         "2. **固定的线一轮比一轮够不着。** 每轮牛市的最高值，MVRV 是 {pk2013}、{pk2017}、{pk2021}、{pk2024}（2013、2017、2021、2024 年），".format(**d1)
         + "Puell 倍数是 {pk2013}、{pk2017}、{pk2021}、{pk2024}。2024–2025 这一轮两个指标都没有碰到顶部线，两条规则全程满仓。".format(**d5),
         "3. **交易所余额、活跃地址、哈希率带：没有信号，或者 2020 年以后没有了。** 择时超额的 t 分别是 %s、%s、%s；验证段的择时超额分别是 %s、%s、%s。" % (
             D["O2"]["t"], D["O3"]["t"], D["O4"]["t"], D["O2"]["a_te"], D["O3"]["a_te"], D["O4"]["a_te"]),
         "4. **择时超额为正，不等于赚得多。** 5 条规则最后的钱都比一直持有少：%s 倍，一直持有是 %s 倍。MVRV 和 Puell 倍数的正超额来自空仓的那段时间波动特别大，不是那段时间跌了。" % (
             "、".join(D[i]["mult"] for i in IDS), d1["hmult"]), "",
         "## 剩下的东西", "", "- " + LEFT["O1"].format(**d1), "- " + LEFT["O4"].format(**D["O4"]),
         "- 这一轮登记的第 6 个候选（稳定币供应增长）没有被判为失败，属于“待观察”，不在失败档案里。", "",
         "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py       # 5 条全部；末尾一行是 “5 / 5 条和归档数字一致”", "py verify.py O1    # 只跑一条", "py selftest.py     # 自检，约 1 分半钟", "```", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in DEFECTS]
    L += ["- " + OWN_DEFECT[i].replace("这一条", "第 %d 条" % E[i]["no"]) if "这一条" in OWN_DEFECT[i] else "- 第 %d 条：%s" % (E[i]["no"], OWN_DEFECT[i]) for i in IDS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**链上指标择时：登记的 %d 个候选里失败的 %d 个**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (N_REG, len(IDS), ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "这 %d 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。检验的问题是：MVRV、交易所余额、活跃地址、哈希率带、Puell 倍数，能不能用来决定该不该持有比特币。" % len(IDS), "", overview(), "",
         "择时超额：规则每天的净收益对 BTC 当天涨跌回归后的截距（年化）。累计：1 块钱从 2012 年初到 2026 年 5 月变成多少。", "",
         "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[事先登记_第九轮.md](事先登记_第九轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)",
         "- 复现：`py verify.py`（需要 pandas、numpy）；单条用 `py verify.py O1`",
         "- 代码：`specs.py`（五条规则、判定）、`engine.py`（读数据、净收益、统计、平移检验）、`selftest.py`（自检）、`tools/make_reports.py`",
         "- 数据：`data/coinmetrics_btc.csv`，Coin Metrics 社区数据的比特币日数据，到 %s 为止；`download_data.py` 可以重新下载" % specs.DATA_END.date(), "",
         "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py", "```", "",
         "## 数据的来源和许可", "",
         "数据来自 [Coin Metrics](https://coinmetrics.io) 的社区数据（<https://github.com/coinmetrics/data>），按 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 许可使用：署名、非商业用途。这里只留了用到的列，数值没有改过；细节见 [data/README.md](data/README.md)。这个仓库和 Coin Metrics 没有关系。", "",
         "不构成任何投资建议。", ""]
    return "\n".join(L)


SHORT = {"O1": "“MVRV 太高是顶，低于 1 是底”。MVRV 是市值除以已实现市值（每个币按最后一次转账时的价格算）。登记的规则：高于 3.5 清仓，跌回 1 以下再买回来；原文的顶部线是 3.7。",
         "O2": "“币从交易所流出是看涨”。规则：交易所里的 BTC 比 30 天前少就持有，否则空仓。",
         "O3": "“链上活跃度上升是看涨”。规则：活跃地址数的 30 日均值高于 365 日均值就持有，否则空仓。",
         "O4": "“矿工投降”。规则：哈希率的 30 日均线在 60 日均线之下的时候空仓，其余时间持有。",
         "O5": "“Puell 倍数高于 4 是顶，低于 0.5 是底”。Puell 倍数是每天新发行的币的美元价值除以它过去一年的均值。规则：高于 4 清仓，跌回 0.5 以下再买回来。"}


def main_section():
    n, first, last = len(IDS), E[IDS[0]]["no"], E[IDS[-1]]["no"]
    L = ["### %d–%d · 第九轮事先登记的研究：链上指标择时（共用一个仓库）" % (first, last), "",
         "前面八轮用的都是交易所里的数据。这一轮测“看链上数据决定该不该持有比特币”的几个流传最广的说法。规则和通过标准同样是事先登记的（[事先登记_第九轮.md](%s事先登记_第九轮.md)）。**登记 %d 个，%d 个失败**；另外 1 个没有被判为失败，不在这里。" % (BLOB, N_REG, n), "",
         "- 累计 %d 个候选，门槛是 t ≥ %.1f。只做 BTC 现货的满仓 / 空仓，指标晚一天使用，每次进出成本 0.10%%，2012-01-01 到 %s，训练段到 2019 年底。" % (N_CUM, specs.HURDLE, specs.DATA_END.date()),
         "- 看的是**择时超额**：规则每天的净收益对 BTC 当天涨跌回归后的截距。只做多的规则光看收益没有意义，这段时间比特币自己涨了一万多倍。另外做了平移检验（把仓位整体前后挪动，看真实的那一种排在哪里），因为这类规则几年才换一次仓。",
         "- 5 条规则最后的钱都比一直持有少。",
         "- 这 %d 条共用一个仓库 [%s](%s)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](%sFAILURE_REPORT.md)。数据是 Coin Metrics 的社区数据（CC BY-NC 4.0）。" % (n, REPO, URL, BLOB), ""]
    for i in IDS:
        d = g(i)
        L += ["### %d · %s" % (E[i]["no"], TITLE[i].split(" · ", 1)[1].split("（")[0]), "", "%s（[档案](%s%s)）" % (SHORT[i], BLOB, FILE[i]), ""]
        L += ["- " + s.format(**d) for s in REASONS[i]]
        if not LEFT[i].startswith("没有"):
            L.append("- 剩下的线索：" + LEFT[i].format(**d))
        L += ["", "```bash"] + CLONE + ["py verify.py %s" % i, "```", ""]
    return "\n".join(L)


def main():
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    assert all(E[i]["verdict"] == "失败" for i in IDS)
    for i in IDS:
        open(os.path.join(ROOT, FILE[i]), "w", encoding="utf-8").write(entry_report(i))
    open(os.path.join(ROOT, "FAILURE_REPORT.md"), "w", encoding="utf-8").write(failure_report())
    open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write(readme())
    json.dump(dict(study="第九轮事先登记：链上指标择时", threshold_t=specs.HURDLE, registered=N_REG, failed=len(IDS), cumulative_registered=N_CUM,
                   data="Coin Metrics Community Data, CC BY-NC 4.0, https://github.com/coinmetrics/data",
                   entries=[dict(no=E[i]["no"], id=i, name=E[i]["name"], verdict=E[i]["verdict"], conclusion=CONCL[i], report=FILE[i]) for i in IDS]),
              open(os.path.join(ROOT, "entry.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    rows = ["| %d | %s | %s | %s | [%s · %s](%s%s) |" % (E[i]["no"], TITLE[i].split("（")[0], bold(CONCL[i]), KEYNUM[i].format(**g(i)), REPO, i, BLOB, FILE[i]) for i in IDS]
    if os.environ.get("MAIN_ROWS"):
        open(os.environ["MAIN_ROWS"], "w", encoding="utf-8").write("\n".join(rows) + "\n")
    if os.environ.get("MAIN_SECTION"):
        open(os.environ["MAIN_SECTION"], "w", encoding="utf-8").write(main_section())
    print("写好了 %d 份 reports、FAILURE_REPORT.md、README.md、entry.json" % len(IDS))


if __name__ == "__main__":
    main()
