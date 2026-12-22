"""The two open IWM positions together: long 278 call (paid 0.59, sell order 0.89, time stop 1/12) and the 253/251 put spread (paid 0.55, sell order 1.10, held to 1/15).
Quotes 12:57pm ET 2026-12-22. Same method as targets278.py: past IWM paths since 2000 scaled by VIX, modeled option prices, implied vol rises when IWM falls (shift 0.3 or 0.5)."""
import numpy as np, pandas as pd, single, hist, clean
from single import bs, iv, paths, EXP
single.VN=17.65; S=265.13; cal,stop,H,tg=EXP["2027-01-15"]; P=paths("IWM",cal,H,tg); T=np.array(cal)/365.
cl=clean.closes("IWM"); ix=cl.index; vix=hist.VIX.reindex(ix).ffill().to_numpy()
st=np.array([i for i in range(len(ix)-H) if ix[i]>=pd.Timestamp("2000-01-01") and not np.isnan(vix[i])]); yr=np.array([ix[i].year for i in st])
last={y:max(i for i in range(len(ix)) if ix[i].year==y and ix[i].month==12) for y in range(2000,2026)}; same=np.isin(st,[last[y]-6 for y in last])
sc,s253,s251=iv(.59,S,278,T[0],"C"),iv(1.335,S,253,T[0],"P"),iv(1.13,S,251,T[0],"P"); NOW=.18   # NOW: what the spread sells for right away (253P bid minus 251P ask)
def first(O,X,E,tp,end):
    o=E[:,end].copy(); h=np.zeros(len(o),bool); d=np.full(len(o),end)
    for j in range(1,end+1):
        a=~h&(O[:,j]>=tp); o[a]=O[a,j]; h|=a; d[a]=j; a=~h&(X[:,j]>=tp); o[a]=tp; h|=a; d[a]=j
    return o,h,d
print(f"IV: 278C {sc:.3f}, 253P {s253:.3f}, 251P {s251:.3f}")
for lab in ("scaled","raw"):
    k=P["sc"] if lab=="scaled" else 1.
    for beta in (.3,.5):
        z=lambda s,v:np.clip(s-beta*v,s*.6,s*2.5)
        call=lambda R:np.maximum(bs(S*(1+R*k),278,T,z(sc,R*k),"C")-.01,0)
        def spr(R): x=S*(1+R*k); return np.clip(bs(x,253,T,z(s253,R*k),"P")-bs(x,251,T,z(s251,R*k),"P")-.025,0,2)
        c,ch,cd=first(call(P["o"]),call(P["h"]),call(P["c"]),.89,stop)
        E=spr(P["c"]); e=S*(1+P["c"]*k)[:,H]; E[:,H]=np.maximum(253-e,0)-np.maximum(251-e,0)
        p,ph,pd_=first(spr(P["o"]),spr(P["l"]),E,1.10,H)
        C,F=100*(c-.59)-.08,100*(p-.55)-.08
        for nm,w in (("all windows",yr>0),("2018 on",yr>=2018),("same date, 26 yrs",same)):
            n=w.sum(); f=lambda m:100*(m&w).sum()/n
            print(f"{lab:6s} shift {beta} {nm:18s} n {n:5d} | call sells at target {f(ch):4.0f}% | spread sells at 1.10 {f(ph):4.0f}% | both hit {f(ch&ph):4.0f}% call only {f(ch&~ph):4.0f}% spread only {f(~ch&ph):4.0f}% neither {f(~ch&~ph):4.0f}% | both lose money {f((C<0)&(F<0)):4.0f}% | avg from entry: call {C[w].mean():+6.1f} spread {F[w].mean():+6.1f} | spread worth from here {100*p[w].mean():5.1f} vs {100*NOW:.0f} if sold now | when the call loses, spread worth {100*p[w&(C<0)].mean():5.1f}")
            A=C+F; Z=C+100*(NOW-.55)-.08
            print(f"        both together from what was paid: ahead {f(A>0):4.0f}%, avg {A[w].mean():+6.1f}, middle {np.median(A[w]):+6.1f}, worst tenth {np.percentile(A[w],10):+6.1f} | spread sold now instead: ahead {f(Z>0):4.0f}%, avg {Z[w].mean():+6.1f}, worst tenth {np.percentile(Z[w],10):+6.1f} | IWM under 252.45 on 1/15 {f(e<252.45):4.0f}%")
            M=100*(c-.59)+100*(p-.21); D=100*(c-.59); W=100*(p-.21)   # from the 1:01pm mids, so the spread's old loss is left out
            print(f"        from here: both up {f(M>0):4.0f}%, avg {M[w].mean():+6.1f} | call alone up {f(D>0):4.0f}%, avg {D[w].mean():+6.1f} | spread alone up {f(W>0):4.0f}%, avg {W[w].mean():+6.1f} | call hits and spread expires worthless {f(ch&(p<=0)):4.0f}%, that is {np.median(M[w&ch&(p<=0)]):+6.1f}")
