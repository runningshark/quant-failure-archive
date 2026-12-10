import json, re, os, collections
rows=json.load(open("catalog_all.json"))
def rd(p):
    b=open(p,"rb").read()
    for enc in ("utf-8","utf-16","cp1251","gbk","latin-1"):
        try: return b.decode(enc)
        except Exception: pass
    return b.decode("latin-1","ignore")
K=dict(
 trade=r"OrderSend\s*\(|\.Buy\s*\(|\.Sell\s*\(|PositionOpen\s*\(|BuyLimit|SellLimit|BuyStop|SellStop|OrderSendAsync|CExpert\b",
 mart=r"martin|lotexponent|lot_?multipl|pipstep|\bgrid|averaging|recovery|\blots?\s*\*=\s*[2-9]",
 icustom=r"\biCustom\s*\(",
 ml=r"neural|perceptron|network|onnx|svm\b|genetic|random\s*forest|lstm|regression\s*tree|kohonen|bayes",
 multi=r"arbitrag|basket|pair\s*trad|multi.?currenc",
 news=r"Calendar(Value|Event)|news",
 objects=r"ObjectGetValueByShift|ObjectGetValueByTime|OBJ_TREND|OBJ_HLINE.*Get",
 wizard=r"CExpert\b|CSignal[A-Z]\w*|ExpertSignal",
 timefilter=r"TimeHour|\.hour\b|MqlDateTime",
 tick=r"SymbolInfoTick|MqlTick|CopyTicks|BookEvent|MarketBook",
)
out=[]; cnt=collections.Counter()
for r in rows:
    code="\n".join(rd(p) for p in r["got"]) if r["got"] else ""
    f={k:bool(re.search(v,code,re.I)) for k,v in K.items()}
    f["empty"]=not code
    if f["empty"]: cat="无源码"
    elif not f["trade"]: cat="不下单(工具/面板)"
    elif f["ml"]: cat="神经网络/机器学习"
    elif f["mart"]: cat="马丁/网格/加仓"
    elif f["multi"]: cat="多品种/对冲"
    elif f["news"]: cat="新闻"
    elif f["objects"]: cat="靠图上画线"
    elif f["icustom"]: cat="要自定义指标"
    elif f["wizard"]: cat="向导模块组合"
    else: cat="候选"
    r.update(cat=cat,flags=f,size=len(code)); cnt[(r["plat"],cat)]+=1; out.append(r)
json.dump(out,open("screen.json","w"),ensure_ascii=False,indent=0)
for k,v in sorted(cnt.items()): print(k,v)
