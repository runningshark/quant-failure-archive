# -*- coding: utf-8 -*-
"""复现用的最小数据模块：只保留 engine.py 需要的两个时间格式函数。原项目里这个文件还负责从币安下载 K 线。"""
from datetime import datetime, timezone


def day(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d")


def stamp(ms, interval):
    f = "%Y-%m-%d" if interval == "1d" else "%Y-%m-%d %H:%M"
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime(f)


def funding(symbol, ttl=0):
    """复现用：从 data/ 读资金费率快照（原项目里这个函数从币安合约接口下载）。"""
    import gzip
    import json
    import os
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with gzip.open(os.path.join(here, "data", symbol + "_funding.json.gz"), "rt") as f:
        return json.load(f)
