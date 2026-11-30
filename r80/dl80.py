# -*- coding: utf-8 -*-
"""下载 FRED 的 VIXCLS、VXVCLS（芝加哥期权交易所编制，不随研究转发）。用法：py dl80.py"""
import os, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
for s in ("VIXCLS", "VXVCLS"): open(os.path.join(HERE, "data", s + ".csv"), "wb").write(urllib.request.urlopen("https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + s, timeout=120).read()); print(s, "ok")
