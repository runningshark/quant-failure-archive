# -*- coding: utf-8 -*-
"""下载 FRED 的纳斯达克综合指数 NASDAQCOM 和 3 个月国债 DTB3（原始数据不随研究公开）。用法：py dl71.py"""
import os, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
for s in ("NASDAQCOM", "DTB3"):
    open(os.path.join(HERE, "data", s + ".csv"), "wb").write(urllib.request.urlopen("https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + s, timeout=120).read()); print(s, "ok")
