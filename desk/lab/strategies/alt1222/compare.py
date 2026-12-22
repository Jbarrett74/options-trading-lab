"""The call and the put closest to the $30 cap for SPY, QQQ, IWM at three expirations: +50% target, time stop the session before the named exit, every start since 2000."""
import sys, numpy as np, single
from single import paths, EXP
from single2 import run2
single.VN=18.05
import csv, os
HERE=os.path.dirname(os.path.abspath(__file__))
C={(r["ticker"],r["expiry"],r["type"],float(r["strike"])):(float(r["bid"]),float(r["ask"]),float(r["spot"])) for r in csv.DictReader(open(os.path.join(HERE,"singles_quotes.csv")))}
T=sys.argv[1].split(","); out=[]
for t in T:
    for e in ("2026-12-31","2027-01-08","2027-01-15"):
        cal,stop,H,tg=EXP[e]; P=paths(t,cal,H,tg)
        for ty in ("call","put"):
            c=[(v[1],k[3],v[0],v[2]) for k,v in C.items() if k[:3]==(t,e,ty) and .20<=v[1]<=.29 and v[0]>0 and (k[3]>v[2] if ty=="call" else k[3]<v[2])]
            if not c: print(t,e,ty,"not found"); continue
            a,K,b,S=max(c,key=lambda z:(z[0],-abs(z[1]-z[3]))); r=[]
            for beta in (0,.3,.5):
                s,R=run2(P,S,K,"C" if ty=="call" else "P",cal,stop,H,b,a,beta); q=R[("scaled",1.5)][0]; r.append((q.mean(),100*(q>0).mean(),q[P["late"]].mean()))
            print(f"{t} {e[5:]} {K:g} {ty} {b:.2f}/{a:.2f} ({100*(K/S-1):+.1f}%) iv {100*s:.0f} | +50% avg {r[0][0]:+.1f} {r[1][0]:+.1f} {r[2][0]:+.1f} | wins {r[0][1]:.0f} {r[1][1]:.0f} {r[2][1]:.0f}% | late Dec {r[0][2]:+.1f} {r[1][2]:+.1f} {r[2][2]:+.1f}")
