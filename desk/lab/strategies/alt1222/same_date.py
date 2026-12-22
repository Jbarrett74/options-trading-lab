"""Today's IWM call prices run through each year's actual IWM moves (scaled by VIX and raw), +50% target. Every year starts where today sits, six sessions before the last session of December."""
import numpy as np, pandas as pd, single, hist, clean
from single import paths, EXP
from single2 import run2
single.VN=18.05
cl=clean.closes("IWM"); ix=cl.index; vix=hist.VIX.reindex(ix).ffill().to_numpy()
last={y:max(i for i in range(len(ix)) if ix[i].year==y and ix[i].month==12) for y in range(2000,2026)}
S6={last[y]-6 for y in last}
for K,e,b,a,S in ((273.,"2026-12-31",.27,.29,265.10),(278.,"2027-01-08",.26,.29,265.10),(282.,"2027-01-15",.27,.29,264.85)):
    cal,stop,H,tg=EXP[e]; P=paths("IWM",cal,H,tg); st=np.array([i for i in range(len(ix)-H) if ix[i]>=pd.Timestamp("2000-01-01") and not np.isnan(vix[i])]); m=np.array([i in S6 for i in st]); y=np.array([ix[i].year for i in st])
    for beta in (0,.3,.5):
        s,R=run2(P,S,K,"C",cal,stop,H,b,a,beta); q=R[("scaled",1.5)][0]; w=R[("raw",1.5)][0]; f=lambda x,mm:f"{int((x[mm]>0).sum())}/{mm.sum()} avg {x[mm].mean():+.1f}"
        print(f"{K:g} call {e[5:]} volshift {beta}: all 26 yrs scaled {f(q,m)} raw {f(w,m)} | 2018-2025 scaled {f(q,m&(y>=2018))} raw {f(w,m&(y>=2018))}")
        if beta==.3: print("   by year",[(int(yy),round(float(v))) for yy,v in zip(y[m],q[m])])
