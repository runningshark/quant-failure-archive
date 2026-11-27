# -*- coding: utf-8 -*-
"""
第六轮的事件数据：把币安公告标题拆成币种、把币种对到币安的永续合约、把解锁时间表整理成每天的数字。
这里只处理“发生了什么事、在哪一天”，不碰价格和收益。
"""
import csv
import gzip
import json
import os
import re

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

# ---------------- 币种代码 → 永续合约 ----------------

PREFIX = ("1000000", "1000", "1M")                 # 币安给低价币的合约加的倍数前缀
ALIAS = {"BEAM": ["BEAMX"], "DODO": ["DODOX"], "RAY": ["RAYSOL"], "LUNA": ["LUNA2"], "RON": ["RONIN"]}     # 合约代码和币的代码不一样的
ALIAS_SLUG = {"velodrome-v3": ["VELODROME"]}       # DefiLlama 里代码是 VELO，币安合约叫 VELODROME
MIGRATED = {"POL": ["MATIC"], "S": ["FTM"], "SKY": ["MKR"], "NOM": ["OMNI"]}       # 换过币的：新代码 → 旧代码，旧合约也算这个币
INSIDER = ("insiders", "privateSale")              # 团队、顾问、投资人


def perp_base(p):
    b = p[:-4]
    for pre in PREFIX:
        if b.startswith(pre) and len(b) > len(pre):
            return b[len(pre):]
    return b


def perp_mult(p):
    """合约价格是币价的多少倍（1000SHIBUSDT 是 1000）。"""
    b = p[:-4]
    for pre, m in (("1000000", 1e6), ("1000", 1e3), ("1M", 1e6)):
        if b.startswith(pre) and len(b) > len(pre):
            return m
    return 1.0


def perp_table():
    t = pd.read_csv(os.path.join(DATA, "perp_list.csv"), dtype=str).fillna("")
    t["base"] = t.symbol.map(perp_base)
    return t


_PT = None


def perps_of(ticker, slug=None, migrated=False):
    """一个币种代码对应的永续合约（可能有新旧两个）。"""
    global _PT
    if _PT is None:
        _PT = perp_table().groupby("base").symbol.apply(list).to_dict()
    names = ALIAS_SLUG[slug] if slug in ALIAS_SLUG else [ticker] + ALIAS.get(ticker, []) + (MIGRATED.get(ticker, []) if migrated else [])
    out = []
    for n in names:
        out += _PT.get(n, [])
    return sorted(set(out))


# ---------------- 币安公告 ----------------

def _split(s):
    return [x for x in re.split(r"\s*(?:,|&|\band\b)\s*", s.strip()) if re.fullmatch(r"[A-Z0-9]{1,12}", x)]


def announcements():
    """返回一张表：kind（delist / monitor）、time（公告发布时间，UTC）、token、title。"""
    rows = []
    for r in csv.DictReader(open(os.path.join(DATA, "announcements.csv"), encoding="utf-8")):
        t = r["title"].replace(" ", " ").strip()
        when = pd.Timestamp(int(r["release_ms"]), unit="ms")
        m = re.match(r"^Binance Will Delist (.+?) on (\d{4}-\d{2}-\d{2})$", t)
        if m and r["catalog"] == "161":
            rows += [("delist", when, x, m.group(2), t) for x in _split(m.group(1))]
            continue
        m = re.search(r"Extend the Monitoring Tag to (?:Include )?(.+?)(?:,? (?:and )?Remove | on \d{4}-\d{2}-\d{2}|$)", t)
        if m:
            rows += [("monitor", when, x, "", t) for x in _split(m.group(1))]
    return pd.DataFrame(rows, columns=["kind", "time", "token", "effective", "title"]).sort_values(["time", "token"]).reset_index(drop=True)


# ---------------- 解锁时间表 ----------------

def _series(s):
    if "t0" in s:
        idx = pd.to_datetime(s["t0"] + s["step"] * np.arange(len(s["u"])), unit="s")
    else:
        idx = pd.to_datetime(s["t"], unit="s")
    x = pd.Series(s["u"], index=idx.normalize(), dtype=float)
    return x[~x.index.duplicated(keep="last")]


def unlock_tables(index, extra=100):
    """
    读 data/unlocks.json.gz。对每个查得到代币代码的项目，返回：
      total：每天 0 点为止累计解锁的全部数量（不含“销毁”类）；
      ins：其中团队、顾问、投资人这几类的累计数量。
    两张表的行是日期（index，并往后多留 extra 天，时间表是事先公开的），列是项目的 slug；另外返回每个项目的信息表，
    其中 ins_final 是时间表走完时 ins 的值。
    序列在某一天 0 点的值不含当天的解锁，所以“D 日解锁了多少”= 下一天的值减 D 日的值。
    """
    U = json.load(gzip.open(os.path.join(DATA, "unlocks.json.gz"), "rt", encoding="utf-8"))
    full = pd.date_range(index[0], index[-1] + pd.Timedelta(days=extra), freq="D")
    tot, ins, info = {}, {}, []
    for j in U:
        if not j.get("symbol") or not j.get("series"):
            continue
        cat = {}
        for c, labs in (j.get("categories") or {}).items():
            for lab in labs or []:
                cat[str(lab).strip().lower()] = c
        a = pd.Series(0.0, index=full)
        b = pd.Series(0.0, index=full)
        n_ins, fin = 0, 0.0
        for lab, s in j["series"].items():
            c = cat.get(lab.rstrip("#").strip().lower(), "uncategorized")
            if c == "burned":
                continue
            x = _series(s)
            last = float(x.iloc[-1]) if len(x) else 0.0
            x = x.reindex(x.index.union(full)).ffill().reindex(full).fillna(0.0)        # 时间表开始之前是 0，结束之后保持最后的值
            a = a + x
            if c in INSIDER:
                b = b + x
                n_ins += 1
                fin += last
        sym = j["symbol"].upper()
        tot[j["slug"]], ins[j["slug"]] = a, b
        info.append(dict(slug=j["slug"], name=j.get("name"), symbol=sym, token_id=j.get("token_id"), price_now=j.get("price_now"),
                         n_insider_series=n_ins, ins_final=fin, perps=perps_of(sym, slug=j["slug"], migrated=True),
                         direct=perps_of(sym, slug=j["slug"], migrated=False)))
    return pd.DataFrame(tot), pd.DataFrame(ins), pd.DataFrame(info).set_index("slug")


def needed_perps():
    """事件涉及的全部永续合约：公告里点到名的，加上有解锁时间表的。"""
    A = announcements()
    s = set(p for t in A.token for p in perps_of(t))
    if os.path.exists(os.path.join(DATA, "unlocks.json.gz")):              # 这个文件不随仓库分发，没有就只算公告涉及的
        _, _, info = unlock_tables(pd.date_range("2020-01-01", "2020-01-02", freq="D"))
        s |= set(p for ps in info.perps for p in ps)
    return sorted(s)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "needed":
        n = needed_perps()
        open(os.path.join(DATA, "needed_perps.txt"), "w", encoding="utf-8").write("\n".join(n) + "\n")
        print("data/needed_perps.txt：%d 个合约" % len(n))
    else:
        A = announcements()
        A["has_perp"] = A.token.map(lambda x: len(perps_of(x)) > 0)
        print(A.groupby("kind").agg(announcements=("title", "nunique"), tokens=("token", "count"), with_perp=("has_perp", "sum")))
