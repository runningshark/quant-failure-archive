import numpy as np, pandas as pd, json, sys
MIN=60000
def load(s):
    z=np.load(f"data/{s}.npz"); t=z["t"].copy(); t[t>10**14]//=1000
    return t,z["o"],z["h"],z["l"],z["c"]
def atr_h1(t,h,l,c,n=14):
    d=pd.DataFrame({"h":h,"l":l,"c":c},index=pd.to_datetime(t,unit="ms")); g=d.resample("1h").agg({"h":"max","l":"min","c":"last"}).dropna()
    tr=np.maximum(g.h-g.l,np.maximum((g.h-g.c.shift()).abs(),(g.l-g.c.shift()).abs())); a=tr.ewm(alpha=1/n,adjust=False).mean()
    return (g.index.values.astype("datetime64[ms]").astype(np.int64)+3600000), a.values   # 可用时刻 = 该小时结束
def first_exit(h,l,i,sl,tp,short):
    n=len(h)
    if (h[i]>=sl) if short else (l[i]<=sl): return i,sl
    j=i+1
    while j<n:
        k=min(n,j+20000); hs,ls=h[j:k],l[j:k]
        hit=((hs>=sl)|(ls<=tp)) if short else ((ls<=sl)|(hs>=tp))
        if hit.any():
            m=j+int(np.argmax(hit))
            if short: return m,(sl if h[m]>=sl else tp)
            return m,(sl if l[m]<=sl else tp)
        j=k
    return n-1,None
def run(s,off=0,cost=0.0007,reverse=True):
    t,o,h,l,c=load(s); at,av=atr_h1(t,h,l,c); out=[]
    day0=(t[0]//86400000+1)*86400000; day=day0
    while day<t[-1]-2*86400000:
        rs=day+(600-off*60)*MIN; re=rs+120*MIN; we=rs+1440*MIN
        wd=pd.Timestamp(day,unit="ms").dayofweek
        day+=86400000
        if wd>=5: continue
        a,b,e=np.searchsorted(t,[rs,re,we])
        if b-a<100 or e-b<600: continue
        hi=h[a:b].max(); lo=l[a:b].min(); R=hi-lo
        if R<=0: continue
        for side in ("hi","lo"):
            trig=(h[b:e]>=hi) if side=="hi" else (l[b:e]<=lo)
            if not trig.any(): continue
            i=b+int(np.argmax(trig)); A=av[np.searchsorted(at,t[i],side="right")-1]
            if side=="hi":
                ep=max(hi,o[i]); brk=ep>=hi+2*A; short=not brk
            else:
                ep=min(lo,o[i]); brk=ep<=lo-2*A; short=brk
            if not reverse and not brk: short=not short     # 正着做：碰高点买、碰低点卖
            sl=ep+1.5*R if short else ep-1.5*R; tp=ep-2*R if short else ep+2*R
            m,px=first_exit(h,l,i,sl,tp,short); open_=px is None
            if open_: px=c[m]
            r=((ep-px)/ep if short else (px-ep)/ep)-2*cost
            out.append(dict(t=t[i],side=side,short=short,brk=bool(brk),ep=ep,px=px,R=R/ep,ret=r,win=(px==tp),hold_h=(t[m]-t[i])/3600000,open=open_))
    return pd.DataFrame(out)
def ct(d):
    wk=pd.to_datetime(d.t,unit="ms").dt.strftime("%G-%V"); g=d.groupby(wk.values).ret.agg(["sum","count"]); m=d.ret.mean(); e=g["sum"]-m*g["count"]; G=len(g)
    return m/(np.sqrt((e**2).sum()*G/(G-1))/len(d))
def stats(d):
    h=len(d)//2
    return dict(n=len(d),mean_pct=round(d.ret.mean()*100,4),t=round(ct(d),2),h1=round(d.ret.iloc[:h].mean()*100,4),h2=round(d.ret.iloc[h:].mean()*100,4),win=round(d.win.mean()*100,1),
                hold_h=round(d.hold_h.median(),1),total_pct=round(d.ret.sum()*100,1),brk=int(d.brk.sum()),R_pct=round(d.R.median()*100,2))
if __name__=="__main__":
    res={}
    for num,s in (("405","BTCUSDT"),("406","ETHUSDT")):
        d=run(s); d.to_csv(f"trades_{num}.csv",index=False); res[num]=stats(d); res[num+"_cost2"]=stats(run(s,cost=0.0014))
        for off in (2,3): res[f"{num}_utc+{off}"]=stats(run(s,off=off))
        res[num+"_正着做"]=stats(run(s,reverse=False))
        yr=d.groupby(pd.to_datetime(d.t,unit="ms").dt.year).ret.agg(["count","sum"]); res[num+"_按年合计%"]={int(k):round(v*100,1) for k,v in yr["sum"].items()}
    json.dump(res,open("results113.json","w"),ensure_ascii=False,indent=1)
    for k,v in res.items(): print(k,v)
