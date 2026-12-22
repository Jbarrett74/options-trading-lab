"""Value of a 276/278-style IWM call spread when past moves are rescaled by IWM's own recent volatility instead of VIX."""
import sys; import numpy as np, pandas as pd, hist, clean
extra=[float(x) for x in sys.argv[1:]]      # closes after 2026-12-11
c=clean.closes("IWM"); idx=list(c.index)
d=pd.bdate_range(idx[-1],periods=len(extra)+1)[1:]
c2=pd.concat([c,pd.Series(extra,index=d)]) if extra else c
lr=np.log(c2).diff()
S0,h,K1,K2=265.02,16,276,278
val=lambda r:np.clip(S0*(1+r)-K1,0,K2-K1)*100
for w in (10,20,60):
    rv=lr.rolling(w).std()*np.sqrt(252)*100
    now=rv.iloc[-1]; r=c.shift(-h)/c-1
    x=pd.DataFrame(dict(r=r,rv=rv.reindex(c.index),vix=hist.VIX.reindex(c.index).ffill())).dropna(); x=x[x.index>="2000-01-01"]
    v=val(x.r*now/x.rv); m=val(x.r*np.minimum(now/x.rv,3))
    s=clean.seasonal("IWM","jan10"); s["rv"]=[rv.asof(t) for t in s.s]; vs=val(s.r*now/s.rv)
    # days whose own RV/VIX ratio was as low as now
    q=x.rv/x.vix; qn=now/17.83; near=x[(q>qn*.85)&(q<qn*1.15)]; vn=val(near.r*17.83/near.vix)
    print(f"RV{w} now {now:.1f}% (median {x.rv.median():.1f}) RV/VIX now {qn:.2f} (median {q.median():.2f}, pct {100*(q<qn).mean():.0f}) | all days scaled by RV ${v.mean():.1f} paid {100*(v>0).mean():.0f}% full {100*(v>=199).mean():.0f}% | past Januaries ${vs.mean():.1f} paid {(vs>0).sum()}/26, halves {vs[vs.index<=2012].mean():.1f}/{vs[vs.index>2012].mean():.1f} | days with similar RV/VIX n {len(near)} value ${vn.mean():.1f} paid {100*(vn>0).mean():.0f}%")
