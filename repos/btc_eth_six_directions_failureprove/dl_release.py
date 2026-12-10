# -*- coding: utf-8 -*-
"""CPI、非农的实际公布日：用 ALFRED（圣路易斯联储的历史版本库）查“某一天能看到的最新一期数据是哪个月”，
对每一期数据二分查找它第一次出现的日期，就是公布日。只下载，不算收益。"""
import concurrent.futures as cf, csv, datetime as dt, io, os, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
URL = "https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=%s&cosd=%s&vintage_date=%s"
CACHE = {}

def last_obs(sid, day):
    key = (sid, day)
    if key not in CACHE:
        cosd = (day - dt.timedelta(days=200)).isoformat()
        for k in range(5):
            try:
                txt = urllib.request.urlopen(URL % (sid, cosd, day.isoformat()), timeout=60).read().decode()
                break
            except Exception as e:
                time.sleep(2 + 3 * k)
        else:
            raise RuntimeError((sid, day))
        rows = [r for r in csv.reader(io.StringIO(txt)) if r and r[0][:2] == "20" and len(r) > 1 and r[1] not in ("", ".")]
        CACHE[key] = rows[-1][0] if rows else ""
    return CACHE[key]

def first_seen(args):
    sid, obs = args                                   # obs：数据所属的月份（当月 1 日）
    y, m = obs.year + (obs.month == 12), obs.month % 12 + 1
    lo, hi = dt.date(y, m, 1) - dt.timedelta(days=1), dt.date(y, m, 1) + dt.timedelta(days=110)
    if last_obs(sid, hi) < obs.isoformat():
        return sid, obs, None
    while (hi - lo).days > 1:                         # lo：还看不到；hi：看得到
        mid = lo + (hi - lo) // 2
        if last_obs(sid, mid) >= obs.isoformat(): hi = mid
        else: lo = mid
    return sid, obs, hi

if __name__ == "__main__":
    todo = []
    for sid in ("CPIAUCSL", "PAYEMS"):
        d = dt.date(2020, 2, 1)
        while d <= dt.date(2026, 9, 1):
            todo.append((sid, d)); d = dt.date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    out = []
    with cf.ThreadPoolExecutor(4) as ex:
        for sid, obs, day in ex.map(first_seen, todo):
            out.append((sid, obs.isoformat(), day.isoformat() if day else "")); print(*out[-1], flush=True)
    with open(os.path.join(HERE, "data", "release_dates.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["series", "obs_month", "release_date"]); w.writerows(sorted(out))
