"""Past results of a spread bought at today's price under different exits. Usage: python3 exits.py IWM|SPY742|SPY733|QQQ
Every past start day since 2000, plus the 26 late-December starts. Option prices are modeled (Black-Scholes at today's strike vols, 12:19pm ET 2026-12-22).
A resting sell order fills at the open if the open is already past the target, otherwise at the target when the day's high (calls) or low (puts) reaches it."""
import sys, numpy as np, pandas as pd, hist, clean
from scipy.stats import norm
VN=18.07; HALF=.02
def bs(S,K,T,s,cp,r=.036):
    T=np.maximum(T,1e-6); d=(np.log(S/K)+(r+s*s/2)*T)/(s*np.sqrt(T)); c=S*norm.cdf(d)-K*np.exp(-r*T)*norm.cdf(d-s*np.sqrt(T))
    return c if cp=="C" else c-S+K*np.exp(-r*T)
def hac(x,lag):
    n=len(x); d=x-x.mean(); v=(d@d)/n
    for k in range(1,lag+1): v+=2*(1-k/(lag+1))*(d[k:]@d[:-k])/n
    return x.mean()/np.sqrt(v/n) if v>0 else 0.0
d115=[24,23,22,18,17,16,15,11,10,9,8,7,4,3,2,1,0]; d108=[17,16,15,11,10,9,8,4,3,2,1,0]; d1231=[9,8,7,3,2,1,0]
# name, ticker, spot, right, long strike, short strike, long vol, short vol, limit, calendar days left, stop session, expiry session, season target
C={"IWM":("IWM 276/278C 1/15, out 1/12","IWM",264.99,"C",276,278,.1470,.1474,.29,d115,13,16,"jan10"),
   "SPY742":("SPY 742/743C 1/8, out 1/7","SPY",725.17,"C",742,743,.1200,.1190,.27,d108,10,11,"jan5"),
   "SPY733":("SPY 733/734C 1/8, out 1/7","SPY",725.17,"C",733,734,.1320,.1302,.50,d108,10,11,"jan5"),
   "QQQ":("QQQ 656/655P 12/31, out 12/30","QQQ",664.30,"P",656,655,.2172,.2190,.28,d1231,5,6,"dec31")}
name,t,S0,cp,K1,K2,i1,i2,lim,cal,stop,H,tg=C[sys.argv[1]]; w=abs(K2-K1)
raw=pd.read_csv(hist.R+f"desk/lab/data/{t.lower()}_daily.csv",parse_dates=["date"]).set_index("date").sort_index()
cl=clean.closes(t); ix=cl.index; c=cl.to_numpy(); f=lambda col:(raw[col]/raw.close).clip(.9,1.1).to_numpy()*c
ex,op=f("high" if cp=="C" else "low"),f("open"); vix=hist.VIX.reindex(ix).ffill().to_numpy()
st=np.array([i for i in range(len(c)-H) if ix[i]>=pd.Timestamp("2000-01-01") and not np.isnan(vix[i])])
seas=set(clean.seasonal(t,tg).s); late=np.array([ix[i] in seas for i in st]); yr=np.array([ix[i].year for i in st]); n=len(st)
g=lambda a:a[st[:,None]+np.arange(H+1)]/c[st][:,None]-1; T=np.array(cal)/365.
mk=lambda S:np.clip(bs(S,K1,T,i1,cp)-bs(S,K2,T,i2,cp),0,w)
print(f"{name}, cost {lim}, model price at entry {float(mk(np.full((1,H+1),S0))[0,0]):.3f}, starts {n}, late-December starts {late.sum()}")
for lab,sc in (("raw",1.0),("scaled",(VN/vix[st])[:,None])):
    R=g(c); Sx=S0*(1+R[:,H]*(sc if np.isscalar(sc) else sc[:,0])); E=np.clip((Sx-K1) if cp=="C" else (K1-Sx),0,w)
    B,BX,BO=[np.maximum(mk(S0*(1+g(a)*sc))-HALF,0) for a in (c,ex,op)]; base=None
    for m in (1.5,3,4,5,None):
        out=B[:,stop].copy(); hit=np.zeros(n,bool)
        if m:
            tp=round(lim*m+1e-9,2)
            if tp>=w-.02: continue
            for j in range(1,stop+1):
                o=~hit&(BO[:,j]>=tp); out[o]=BO[o,j]; hit|=o
                h=~hit&(BX[:,j]>=tp); out[h]=tp; hit|=h
        p=100*(out-lim)-.16; base=p if base is None else base; q=p[late]
        print(f"  {lab:6s} target {f'{tp:.2f}' if m else 'none':>5s}  all days avg {p.mean():+6.2f} (t {hac(p,H):+5.2f}) win {100*(p>0).mean():2.0f}% hit {100*hit.mean():2.0f}% | since 2013 {p[yr>2012].mean():+6.2f} | late Dec avg {q.mean():+6.2f} win {(q>0).sum():2d}/{late.sum()} | against the +50% target {(p-base).mean():+6.2f} (t {hac(p-base,H):+5.2f})")
    p=100*(E-lim)-.08; q=p[late]
    print(f"  {lab:6s} hold to expiry all days avg {p.mean():+6.2f} (t {hac(p,H):+5.2f}) win {100*(p>0).mean():2.0f}% | since 2013 {p[yr>2012].mean():+6.2f} | late Dec avg {q.mean():+6.2f} win {(q>0).sum():2d}/{late.sum()}")
    if t=="IWM":
        z=lambda m:100*np.mean((Sx[m]>253)&(Sx[m]<276)); a=np.ones(n,bool)
        print(f"  {lab:6s} IWM between 253 and 276 at expiry (this spread and the held 253/251 put spread both lose): all days {z(a):.0f}%, late December {z(late):.0f}%")
