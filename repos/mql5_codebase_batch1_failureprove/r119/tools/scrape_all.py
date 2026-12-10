import re, json, time, requests, concurrent.futures as cf, os, sys
S=requests.Session(); S.headers["User-Agent"]="Mozilla/5.0 research"
def get(u, binary=False):
    for k in range(5):
        try:
            r=S.get(u,timeout=60)
            if r.status_code==200: return r.content if binary else r.text
            if r.status_code==404: return None
        except Exception: pass
        time.sleep(2*(k+1))
    return None
def listing(plat, pages):
    ids={}
    for p in range(1,pages+1):
        t=get(f"https://www.mql5.com/zh/code/{plat}/experts"+("" if p==1 else f"/page{p}")) or ""
        for m in re.finditer(r'href="/zh/code/(\d+)"[^>]*>([^<]{1,160})<',t): ids.setdefault(m.group(1),m.group(2).strip())
    return ids
def item(a):
    plat,i,title=a
    t=get(f"https://www.mql5.com/zh/code/{i}") or ""
    rv=re.search(r'g-rating_v(\d+)',t); rn=re.search(r'g-rating__info[^>]*>\s*\((\d+)\)',t)
    dl=re.search(r'UserDownloads:(\d+)',t)
    files=sorted(set(re.findall(r'/zh/code/download/\d+/([^"\s]+?\.mq[45h]?)"',t)))
    pub=re.search(r'已发布:\s*([^<]{0,30})',t)
    desc=re.search(r'<meta name="description" content="([^"]{0,400})',t)
    d=f"src{plat[-1]}"; got=[]
    for f in files:
        p=f"{d}/{i}_{f}"
        if not os.path.exists(p):
            b=get(f"https://www.mql5.com/zh/code/download/{i}/{f}",binary=True)
            if b: open(p,"wb").write(b)
        if os.path.exists(p): got.append(p)
    return dict(plat=plat,id=i,title=title,rating=int(rv.group(1))/10 if rv else None,n_rating=int(rn.group(1)) if rn else 0,
                downloads=int(dl.group(1)) if dl else None,files=files,got=got,pub=pub.group(1).strip() if pub else None,
                desc=desc.group(1) if desc else "")
rows=[]
for plat,pages in (("mt4",10),("mt5",int(sys.argv[1]))):
    ids=listing(plat,pages); print(plat,"ids",len(ids),flush=True)
    with cf.ThreadPoolExecutor(6) as ex: rows+=list(ex.map(item,[(plat,i,t) for i,t in ids.items()]))
    print(plat,"done",flush=True)
json.dump(rows,open("catalog_all.json","w"),ensure_ascii=False,indent=0)
print("total",len(rows),"with src",sum(1 for r in rows if r["got"]))
