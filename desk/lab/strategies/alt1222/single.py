"""Single long calls and puts: past result per contract under different exits, using today's quotes. Usage: python3 single.py TICKER quotes.json maxask
Modeled option prices (Black-Scholes at each strike's own implied vol). Buy at the ask, sell at mid minus half the current bid/ask. $0.04 fee each way.
A resting sell order fills at the open if already past the target, otherwise at the target when the day's high (calls) or low (puts) reaches it."""
import sys, json, numpy as np, pandas as pd, hist, clean
from scipy.stats import norm
VN=float(sys.argv[4]) if len(sys.argv)>4 else 18.07
SPOT={"SPY":725.31,"IWM":265.10,"QQQ":664.34}
if len(sys.argv)>5: SPOT[sys.argv[1]]=float(sys.argv[5])
EXP={"2026-12-31":([9,8,7,3,2,1,0],5,6,"dec31"),"2027-01-08":([17,16,15,11,10,9,8,4,3,2,1,0],10,11,"jan5"),"2027-01-15":([24,23,22,18,17,16,15,11,10,9,8,7,4,3,2,1,0],13,16,"jan10")}
def bs(S,K,T,s,cp,r=.036):
    T=np.maximum(T,1e-6); d=(np.log(S/K)+(r+s*s/2)*T)/(s*np.sqrt(T)); c=S*norm.cdf(d)-K*np.exp(-r*T)*norm.cdf(d-s*np.sqrt(T))
    return c if cp=="C" else c-S+K*np.exp(-r*T)
def iv(p,S,K,T,cp):
    a,b=.02,2.
    for _ in range(60):
        m=(a+b)/2
        if bs(S,K,T,m,cp)>p: b=m
        else: a=m
    return m
def hac(x,lag):
    n=len(x); d=x-x.mean(); v=(d@d)/n
    for k in range(1,lag+1): v+=2*(1-k/(lag+1))*(d[k:]@d[:-k])/n
    return x.mean()/np.sqrt(v/n) if v>0 else 0.
def paths(t,cal,H,tg):
    raw=pd.read_csv(hist.R+f"desk/lab/data/{t.lower()}_daily.csv",parse_dates=["date"]).set_index("date").sort_index()
    cl=clean.closes(t); ix=cl.index; c=cl.to_numpy(); f=lambda col:(raw[col]/raw.close).clip(.9,1.1).to_numpy()*c
    vix=hist.VIX.reindex(ix).ffill().to_numpy(); st=np.array([i for i in range(len(c)-H) if ix[i]>=pd.Timestamp("2000-01-01") and not np.isnan(vix[i])])
    seas=set(clean.seasonal(t,tg).s); late=np.array([ix[i] in seas for i in st]); yr=np.array([ix[i].year for i in st])
    g=lambda a:a[st[:,None]+np.arange(H+1)]/c[st][:,None]-1
    return dict(c=g(c),h=g(f("high")),l=g(f("low")),o=g(f("open")),sc=(VN/vix[st])[:,None],late=late,yr=yr)
def run(P,S0,K,cp,cal,stop,H,bid,ask,mults=(1.5,2,3,None)):
    T=np.array(cal)/365.; mid=(bid+ask)/2; half=(ask-bid)/2; s=iv(mid,S0,K,T[0],cp); out=[]
    for lab in ("raw","scaled"):
        sc=1. if lab=="raw" else P["sc"]; mk=lambda R:np.maximum(bs(S0*(1+R*sc),K,T,s,cp)-half,0)
        B,X,O=mk(P["c"]),mk(P["h"] if cp=="C" else P["l"]),mk(P["o"])
        E=S0*(1+P["c"][:,H]*(1. if lab=="raw" else P["sc"][:,0])); E=np.maximum((E-K) if cp=="C" else (K-E),0)
        for m in mults:
            o=B[:,stop].copy(); hit=np.zeros(len(o),bool)
            if m:
                tp=round(ask*m+1e-9,2)
                for j in range(1,stop+1):
                    a=~hit&(O[:,j]>=tp); o[a]=O[a,j]; hit|=a; b=~hit&(X[:,j]>=tp); o[b]=tp; hit|=b
            p=100*(o-ask)-.08; out.append((lab,m,p,hit))
        out.append((lab,"exp",100*(E-ask)-.04,E>ask))
    return s,out
if __name__=="__main__":
    t=sys.argv[1]; Q=json.load(open(sys.argv[2])); mx=float(sys.argv[3])
    for key,v in sorted(Q.items()):
        tk,e,typ=key.split("|")
        if tk!=t or e not in EXP: continue
        cal,stop,H,tg=EXP[e]; cp="C" if typ=="call" else "P"; P=paths(t,cal,H,tg)
        rows=[(float(k),float(x["bid"]),float(x["ask"])) for k,x in v.items() if .12<=float(x["ask"])<=mx]
        for K,b,a in sorted(rows):
            s,out=run(P,SPOT[t],K,cp,cal,stop,H,b,a); r={(l,m):(p,h) for l,m,p,h in out}
            txt=f"{t} {e[5:]} {K:g}{cp} {b:.2f}/{a:.2f} iv {100*s:4.1f} move {100*(K/SPOT[t]-1):+5.1f}%"
            for m,nm in ((1.5,"+50%"),(2,"x2"),(3,"x3"),(None,"none"),("exp","expiry")):
                p,h=r[("raw",m)]; q,h2=r[("scaled",m)]; txt+=f" | {nm} {p.mean():+6.1f}/{q.mean():+6.1f} w{100*(p>0).mean():2.0f}/{100*(q>0).mean():2.0f} dec{p[P['late']].mean():+6.1f}/{q[P['late']].mean():+6.1f} 13+{q[P['yr']>2012].mean():+5.1f}"
            print(txt)
