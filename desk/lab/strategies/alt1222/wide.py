"""Every single call and put with an ask of 0.30 to 0.59 (fits the $60 per-trade limit): +50% target, same time stops as before. Average $ and % of price for all starts since 2000 and for the 26 same-date starts.
Run: python3 wide.py IWM 2027-01-15 .20 .59"""
import sys, csv, numpy as np, pandas as pd, single, hist, clean
from single import bs, iv, paths, EXP
single.VN=18.05   # VIX when the quotes in singles_quotes.csv were taken (12:08pm ET, 2026-12-22)
t,e=sys.argv[1:3]; lo,hi=float(sys.argv[3]),float(sys.argv[4])
C=[(r["type"],float(r["strike"]),float(r["bid"]),float(r["ask"]),float(r["spot"])) for r in csv.DictReader(open("/home/user/options-trading-lab/desk/lab/strategies/alt1222/singles_quotes.csv")) if r["ticker"]==t and r["expiry"]==e and lo<=float(r["ask"])<=hi and float(r["bid"])>0]
cal,stop,H,tg=EXP[e]; P=paths(t,cal,H,tg); cl=clean.closes(t); ix=cl.index; vix=hist.VIX.reindex(ix).ffill().to_numpy()
st=np.array([i for i in range(len(ix)-H) if ix[i]>=pd.Timestamp("2000-01-01") and not np.isnan(vix[i])]); last={y:max(i for i in range(len(ix)) if ix[i].year==y and ix[i].month==12) for y in range(2000,2026)}
m=np.isin(st,[last[y]-6 for y in last]); T=np.array(cal)/365.
for ty,K,b,a,S in sorted(C):
    if (ty=="call")!=(K>S): continue
    cp="C" if ty=="call" else "P"; mid=(a+b)/2; half=(a-b)/2; s=iv(mid,S,K,T[0],cp); tp=round(a*1.5+1e-9,2); out=[]
    for beta in (0,.3,.5):
        def mk(R):
            v=R*P["sc"]; return np.maximum(bs(S*(1+v),K,T,np.clip(s-beta*v,s*.6,s*2.5),cp)-half,0)
        B,X,O=mk(P["c"]),mk(P["h"] if cp=="C" else P["l"]),mk(P["o"]); o=B[:,stop].copy(); h=np.zeros(len(o),bool)
        for j in range(1,stop+1):
            q=~h&(O[:,j]>=tp); o[q]=O[q,j]; h|=q; q=~h&(X[:,j]>=tp); o[q]=tp; h|=q
        p=100*(o-a)-.08; out.append((p.mean(),100*(p>0).mean(),p[m].mean(),int((p[m]>0).sum())))
    c=100*a; print(f"{t} {e[5:]} {K:g} {ty} {b:.2f}/{a:.2f} ({100*(K/S-1):+.1f}%) iv {100*s:.0f} | avg $ "+" ".join(f"{x[0]:+.1f}" for x in out)+" | % of price "+" ".join(f"{100*x[0]/c:+.0f}" for x in out)+" | wins "+" ".join(f"{x[1]:.0f}" for x in out)+" | same date avg "+" ".join(f"{x[2]:+.1f}" for x in out)+" wins "+" ".join(str(x[3]) for x in out)+"/26")
