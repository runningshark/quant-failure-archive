# -*- coding: utf-8 -*-
"""下载 Ken French 数据库：49 个行业和 12 个行业组合的日度收益（市值加权），以及无风险利率。不随研究转发。用法：py dl101.py"""
import io, os, urllib.request, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); os.makedirs(D, exist_ok=True); B = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
def get(f, out):
    z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(B + f, timeout=180).read())); lines = z.read(z.namelist()[0]).decode("latin-1").splitlines(); hdr = None; rows = []
    for line in lines:
        p = [x.strip() for x in line.split(",")]
        if hdr is None and len(p) > 3 and p[0] == "": hdr = ["date"] + p[1:]; continue
        if hdr is not None:
            if len(p) == len(hdr) and p[0].isdigit() and len(p[0]) == 8: rows.append(["%s-%s-%s" % (p[0][:4], p[0][4:6], p[0][6:])] + p[1:])
            elif rows: break                                   # 只要第一段（市值加权）
    open(os.path.join(D, out), "w").write(",".join(hdr) + "\n" + "\n".join(",".join(r) for r in rows) + "\n"); print(out, len(rows), rows[0][0], rows[-1][0], len(hdr) - 1)
get("49_Industry_Portfolios_daily_CSV.zip", "ind49_daily.csv")
get("12_Industry_Portfolios_daily_CSV.zip", "ind12_daily.csv")
get("F-F_Research_Data_Factors_daily_CSV.zip", "ff3_daily.csv")
