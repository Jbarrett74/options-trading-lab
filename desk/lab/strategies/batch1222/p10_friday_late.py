"""P10 (Friday late buying), design stage and data check. Spec: desk/specs/batch_2026-12-22.md, amendment (commit bf57f9d)."""
import sys, math, numpy as np, pandas as pd
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import batch1222 as P
E,B,SPY=P.E,P.B,P.SPY; t=B.tstat
rows=[]
for d in P.SS:
    if not P.START<=d<=P.END: continue
    b=E.intraday(d)
    if b is None or len(b)==0: continue
    p=E.spot_at("SPY",d,"15:30"); last=float(b.c.iloc[-1] if hasattr(b,"c") else b["c"][-1]); lm=int(b.m.iloc[-1])
    rows.append((d,d.weekday(),p,last,lm,float(SPY.loc[d,"close"])))
x=pd.DataFrame(rows,columns="d wd p last lm close".split())
x["r_daily"]=(x.close/x.p-1)*1e4; x["r_1m"]=(x["last"]/x.p-1)*1e4; x["gap"]=(x.close/x["last"]-1)*1e4
print("last bar minute counts",x.lm.value_counts().head(3).to_dict())
print("15:30 to close, basis points, by weekday (Mon=0): n, mean via daily close, t, mean via last 1-min price, t, median gap between the files")
for w,g in x.groupby("wd"): print(w,len(g),round(g.r_daily.mean(),2),round(t(g.r_daily),2),round(g.r_1m.mean(),2),round(t(g.r_1m),2),round(g.gap.median(),2),"mean gap",round(g.gap.mean(),2),"max abs gap",round(g.gap.abs().max(),1))
F=[d for d,_ in P.fri]
a=P.run([(d,"bull_call") for d in F],None,"15:30"); m=P.run([(d,"bear_put") for d in F],None,"15:30")
pm=a.merge(m,on="entry",suffixes=("","_m")); ex=(pm.pnl-pm.pnl_m)/2
n=len(a); base=(a.pnl.mean()+m.pnl.mean())/2
print(f"P10 design: n {n} mean {a.pnl.mean():+.2f} median {a.pnl.median():+.2f} win {(a.pnl>0).mean():.1%} t {t(a.pnl.values):.2f} x1.5 {a.pnl15.mean():+.2f} | both-direction base {base:+.2f}, mirror {m.pnl.mean():+.2f}, excess {ex.mean():+.2f} t {t(ex.values):.2f}")
# same trades settled on the last 1-minute price instead of the daily close
L=x.set_index("d"); f=L["last"]/L["close"]
a=a[[d in f.index for d in a.entry]]  # drop Fridays with no regular 1-minute bars
sv=[E.settle_value([(int(z.split("x")[0]),float(z.split("x")[1][:-1]),z[-1]) for z in l.split(";")],s*f[d]) for l,s,d in zip(a.legs,a.S_T,a.entry)]
p2=(np.array(sv)-a.debit.values)*100-0.08; print(f"same trades settled on the last 1-min price: n {len(a)} mean {p2.mean():+.2f} t {t(p2):.2f}")
yr=a.assign(y=[d.year for d in a.entry]).groupby("y").pnl.mean().round(1).to_dict(); print("by year",yr)
