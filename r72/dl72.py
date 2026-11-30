# -*- coding: utf-8 -*-
"""下载 CFTC 金融期货持仓报告（Traders in Financial Futures，只含期货）里 CME 比特币（133741）、CME 以太坊（146021）的全部周数据。
来源：publicreporting.cftc.gov（美国政府公开数据）。用法：py dl72.py"""
import csv, json, os, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
F = ["report_date_as_yyyy_mm_dd", "cftc_contract_market_code", "open_interest_all", "asset_mgr_positions_long", "asset_mgr_positions_short", "lev_money_positions_long", "lev_money_positions_short",
     "dealer_positions_long_all", "dealer_positions_short_all", "other_rept_positions_long", "other_rept_positions_short", "nonrept_positions_long_all", "nonrept_positions_short_all"]
for code, name in (("133741", "cot_cme_btc.csv"), ("146021", "cot_cme_eth.csv")):
    q = urllib.parse.urlencode({"$select": ",".join(F), "$where": "cftc_contract_market_code='%s'" % code, "$order": "report_date_as_yyyy_mm_dd", "$limit": "5000"})
    d = json.loads(urllib.request.urlopen("https://publicreporting.cftc.gov/resource/gpe5-46if.json?" + q, timeout=120).read())
    with open(os.path.join(HERE, "data", name), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["date"] + F[2:])
        for r in d: w.writerow([r["report_date_as_yyyy_mm_dd"][:10]] + [r.get(k, "") for k in F[2:]])
    print(name, len(d), d[0]["report_date_as_yyyy_mm_dd"][:10], d[-1]["report_date_as_yyyy_mm_dd"][:10])
