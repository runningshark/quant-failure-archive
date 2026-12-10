import re, json, time, requests, concurrent.futures as cf, sys, os
S=requests.Session(); S.headers["User-Agent"]="Mozilla/5.0 research"
def get(u):
    for k in range(4):
        try:
            r=S.get(u,timeout=40)
            if r.status_code==200: return r.text
        except Exception: pass
        time.sleep(2*(k+1))
    return ""
ids={}
for p in range(1,11):
    t=get("https://www.mql5.com/zh/code/mt4/experts"+("" if p==1 else f"/page{p}"))
    for m in re.finditer(r'href="/zh/code/(\d+)"[^>]*>([^<]{1,120})<',t):
        ids.setdefault(m.group(1),m.group(2).strip())
print("ids",len(ids),flush=True)
def item(i):
    t=get(f"https://www.mql5.com/zh/code/{i}")
    rv=re.search(r'g-rating_v(\d+)',t); rn=re.search(r'g-rating__info[^>]*>\s*\((\d+)\)',t)
    dl=re.search(r'UserDownloads:(\d+)',t); files=sorted(set(re.findall(r'/zh/code/download/\d+/([^"\s]+?\.mq[45h]?)"',t)))
    pub=re.search(r'已发布:\s*([^<]{0,30})',t)
    return dict(id=i,title=ids[i],rating=int(rv.group(1))/10 if rv else None,n_rating=int(rn.group(1)) if rn else 0,downloads=int(dl.group(1)) if dl else None,files=files,pub=pub.group(1).strip() if pub else None)
with cf.ThreadPoolExecutor(6) as ex: rows=list(ex.map(item,list(ids)))
json.dump(rows,open("catalog.json","w"),ensure_ascii=False,indent=0); print("done",len(rows))
