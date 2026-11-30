# -*- coding: utf-8 -*-
"""下载 FRED 的 NASDAQCOM、DTB3（不随研究转发）。用法：py dl84.py"""
import os, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
for s in ("NASDAQCOM", "DTB3"): open(os.path.join(HERE, "data", s + ".csv"), "wb").write(urllib.request.urlopen("https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + s, timeout=120).read()); print(s, "ok")
