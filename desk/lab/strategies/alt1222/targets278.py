"""IWM 1/15 278 call at the 12:50pm ET quotes (2026-12-22), bought at 0.59. Sell target of 1.5x, 2x or 3x the price, by period and by year, plus the IWM price each target needs."""
import numpy as np, pandas as pd, single, hist, clean
from single import bs, iv, paths, EXP
from datetime import date
single.VN=17.65; S=265.185; cal,stop,H,tg=EXP["2027-01-15"]; P=paths("IWM",cal,H,tg); T=np.array(cal)/365.; K,lim=278,.59
cl=clean.closes("IWM"); ix=cl.index; vix=hist.VIX.reindex(ix).ffill().to_numpy(); st=np.array([i for i in range(len(ix)-H) if ix[i]>=pd.Timestamp("2000-01-01") and not np.isnan(vix[i])]); yr=np.array([ix[i].year for i in st]); mo=np.array([ix[i].month for i in st])
s=iv(.58,S,K,T[0],"C"); half=.01; R={}
for mult in (1.5,2,3):
    for beta in (.3,.5):
        def mk(X):
            v=X*P["sc"]; return np.maximum(bs(S*(1+v),K,T,np.clip(s-beta*v,s*.6,s*2.5),"C")-half,0)
        B,X,O=mk(P["c"]),mk(P["h"]),mk(P["o"]); o=B[:,stop].copy(); h=np.zeros(len(o),bool); tp=round(lim*mult+1e-9,2)
        for j in range(1,stop+1):
            q=~h&(O[:,j]>=tp); o[q]=O[q,j]; h|=q; q=~h&(X[:,j]>=tp); o[q]=tp; h|=q
        R[mult,beta]=100*(o-lim)-.08
for nm,w in (("2000-2008",yr<=2008),("2009-2017",(yr>=2009)&(yr<=2017)),("2018-2026",yr>=2018),("all",yr>0),("Dec 10 to Jan 5 starts",((mo==12)&(np.array([ix[i].day for i in st])>=10))|((mo==1)&(np.array([ix[i].day for i in st])<=5)))):
    print(f"{nm:24s} n {w.sum():5d} | "+" | ".join(f"x{k[0]:g} shift {k[1]}: {v[w].mean():+5.1f} win {100*(v[w]>0).mean():.0f}%" for k,v in R.items()))
by=[(R[3,.5][yr==y].mean()-R[1.5,.5][yr==y].mean()) for y in range(2000,2027)]; print("years where x3 beat x1.5 (shift 0.5):",sum(d>0 for d in by),"of",len(by)); by=[(R[3,.3][yr==y].mean()-R[1.5,.3][yr==y].mean()) for y in range(2000,2027)]; print("same at shift 0.3:",sum(d>0 for d in by),"of",len(by))
for tp in (.89,1.77):
    line=[]
    for d in (date(2026,12,23),date(2026,12,28),date(2026,12,31),date(2027,1,5),date(2027,1,8),date(2027,1,12)):
        t=((date(2027,1,15)-d).days)/365; lo,hi=S,S+40
        for _ in range(60):
            z=(lo+hi)/2; v=(z/S-1); lo,hi=(z,hi) if bs(z,K,t,max(s-.3*v,s*.6),"C")-half<tp else (lo,z)
        line.append(f"{d:%m/%d} {hi:.1f}")
    print("IWM needed for",tp,line)
