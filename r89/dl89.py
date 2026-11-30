# -*- coding: utf-8 -*-
"""下载第八十九轮的数据（都不随研究转发）：Ken French 日度市场收益、AQR 的 BAB 因子日度（美国）、美联储历年议息会议日期。用法：py dl89.py"""
import io, os, re, html, urllib.request, zipfile, datetime as dt
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); os.makedirs(D, exist_ok=True)
UA = {"User-Agent": "research-script/1.0"}
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=180).read()
# 1. Ken French 三因子日度：市场 = Mkt-RF + RF
z = zipfile.ZipFile(io.BytesIO(get("https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip"))); out = ["date,mkt_rf,rf"]
for line in z.read(z.namelist()[0]).decode("latin-1").splitlines():
    p = [x.strip() for x in line.split(",")]
    if len(p) >= 5 and p[0].isdigit() and len(p[0]) == 8: out.append("%s-%s-%s,%s,%s" % (p[0][:4], p[0][4:6], p[0][6:], p[1], p[4]))
open(os.path.join(D, "ff_daily.csv"), "w").write("\n".join(out) + "\n"); print("ff_daily", len(out) - 1)
# 2. AQR Betting Against Beta，日度，美国
x = pd.read_excel(io.BytesIO(get("https://www.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/Betting-Against-Beta-Equity-Factors-Daily.xlsx")), sheet_name="BAB Factors", header=None)
h = x.index[x.iloc[:, 0].astype(str).str.upper().str.strip() == "DATE"][0]; x.columns = x.iloc[h]; x = x.iloc[h + 1:]; x = x[pd.to_datetime(x["DATE"], errors="coerce").notna()]
b = pd.DataFrame(dict(date=pd.to_datetime(x["DATE"]).dt.strftime("%Y-%m-%d"), bab=pd.to_numeric(x["USA"], errors="coerce"))).dropna(); b.to_csv(os.path.join(D, "aqr_bab_usa_daily.csv"), index=False); print("bab", len(b), b.iloc[0].tolist(), b.iloc[-1].tolist())
# 3. 议息会议（只要按计划开的会，声明在会议最后一天公布）
M = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"], 1)}
def last_day(y, mon, days):
    mon = mon.split("/")[-1].strip().lower()[:3]; d = int(re.findall(r"\d+", days)[-1]); return dt.date(y, {k[:3]: v for k, v in M.items()}[mon], d)
dates = []
for y in range(1994, 2021):
    t = get("https://www.federalreserve.gov/monetarypolicy/fomchistorical%d.htm" % y).decode("utf-8", "ignore")
    for hd in re.findall(r"<h5[^>]*>(.*?)</h5>", t, re.S):
        s = html.unescape(re.sub("<[^>]+>", "", hd)).strip()
        if not s.endswith("Meeting - %d" % y) or "(" in s: continue          # 去掉 unscheduled、cancelled、notation vote、conference call
        s = s[: -len(" Meeting - %d" % y)]; mon = re.findall(r"[A-Za-z]+", s)[-1]; dates.append(last_day(y, mon, s))
t = get("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm").decode("utf-8", "ignore")
parts = re.split(r"(\d{4}) FOMC Meetings", t)
for i in range(1, len(parts), 2):
    y = int(parts[i])
    if y < 2021: continue
    for mon, d in re.findall(r'fomc-meeting__month[^>]*><strong>([^<]+)</strong>.*?fomc-meeting__date[^>]*>([^<]+)<', parts[i + 1], re.S):
        if "unscheduled" in d.lower() or "notation" in d.lower() or "cancel" in d.lower(): continue
        try: dates.append(last_day(y, mon.strip(), d.strip()))
        except Exception as e: print("跳过", y, mon, d)
dates = sorted(set(dates)); dates = [d for i, d in enumerate(dates) if not (i + 1 < len(dates) and (dates[i + 1] - d).days <= 2)]   # 2003-09-15、16 分成两次列出，声明在 16 日；相隔 2 天以内的只留后一个
pd.DataFrame(dict(date=[str(x) for x in dates])).to_csv(os.path.join(D, "fomc_scheduled.csv"), index=False); print("fomc", len(dates), dates[0], dates[-1])
