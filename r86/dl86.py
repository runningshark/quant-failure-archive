# -*- coding: utf-8 -*-
"""下载 Ken French 数据库的日度因子：动量 UMD（1926-11 起）、三因子里的 HML、五因子里的 RMW（1963-07 起）。原始数据不随研究转发。用法：py dl86.py"""
import io, os, urllib.request, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(os.path.join(HERE, "data"), exist_ok=True); B = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
def get(f, cols, out):
    z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(B + f, timeout=120).read())); t = z.read(z.namelist()[0]).decode("latin-1").splitlines(); hdr = None; rows = []
    for line in t:
        p = [x.strip() for x in line.split(",")]
        if hdr is None and len(p) > 1 and p[0] == "" and any(c in p for c in cols): hdr = p; continue
        if hdr and len(p) == len(hdr) and p[0].isdigit() and len(p[0]) == 8: rows.append([p[0][:4] + "-" + p[0][4:6] + "-" + p[0][6:]] + [p[hdr.index(c)] for c in cols])
        elif hdr and rows and not (p[0].isdigit()): break
    open(os.path.join(HERE, "data", out), "w").write("date," + ",".join(c.lower() for c in cols) + "\n" + "\n".join(",".join(r) for r in rows) + "\n"); print(out, len(rows), rows[0], rows[-1])
get("F-F_Momentum_Factor_daily_CSV.zip", ["Mom"], "umd_daily.csv")
get("F-F_Research_Data_Factors_daily_CSV.zip", ["HML"], "hml_daily.csv")
get("F-F_Research_Data_5_Factors_2x3_daily_CSV.zip", ["RMW"], "rmw_daily.csv")
