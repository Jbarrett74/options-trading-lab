"""Same test as single.py, but the option's implied vol falls when the ETF rises and rises when it falls (points per 1% move, measured on saved quotes at about 0.5 to 0.8)."""
import sys, json, numpy as np
from single import bs, iv, hac, paths, SPOT, EXP
def run2(P,S0,K,cp,cal,stop,H,bid,ask,beta,mults=(1.5,2,3,None)):
    T=np.array(cal)/365.; mid=(bid+ask)/2; half=(ask-bid)/2; s=iv(mid,S0,K,T[0],cp); res={}
    for lab in ("raw","scaled"):
        sc=1. if lab=="raw" else P["sc"]
        def mk(R):
            m=R*sc; vol=np.clip(s-beta*m*100/100,s*.6,s*2.5); return np.maximum(bs(S0*(1+m),K,T,vol,cp)-half,0)
        B,X,O=mk(P["c"]),mk(P["h"] if cp=="C" else P["l"]),mk(P["o"])
        E=S0*(1+P["c"][:,H]*(1. if lab=="raw" else P["sc"][:,0])); E=np.maximum((E-K) if cp=="C" else (K-E),0)
        for m in mults:
            o=B[:,stop].copy(); hit=np.zeros(len(o),bool)
            if m:
                tp=round(ask*m+1e-9,2)
                for j in range(1,stop+1):
                    a=~hit&(O[:,j]>=tp); o[a]=O[a,j]; hit|=a; b=~hit&(X[:,j]>=tp); o[b]=tp; hit|=b
            res[(lab,m)]=(100*(o-ask)-.08,hit)
        res[(lab,"exp")]=(100*(E-ask)-.04,E>ask)
    return s,res
if __name__=="__main__":
    t=sys.argv[1]; Q=json.load(open(sys.argv[2])); sel=[x.split(":") for x in sys.argv[3].split(",")]   # e.g. 2026-12-31:call:273
    for e,typ,k in sel:
        x=[v for kk,v in Q[f"{t}|{e}|{typ}"].items() if float(kk)==float(k)][0]; cal,stop,H,tg=EXP[e]; cp="C" if typ=="call" else "P"; P=paths(t,cal,H,tg); b,a=float(x["bid"]),float(x["ask"])
        for beta in (0,.5,.8):
            s,r=run2(P,SPOT[t],float(k),cp,cal,stop,H,b,a,beta); txt=f"{t} {e[5:]} {k}{cp} {b}/{a} volshift {beta}"
            for m,nm in ((1.5,"+50%"),(2,"x2"),(3,"x3"),(None,"none"),("exp","expiry")):
                p,_=r[("raw",m)]; q,_=r[("scaled",m)]; L=P["late"]; Y=P["yr"]>2012
                txt+=f" | {nm} raw {p.mean():+5.1f} scaled {q.mean():+5.1f} (t {hac(q,H):+4.1f}) w{100*(q>0).mean():2.0f} dec {q[L].mean():+5.1f} 13+ {q[Y].mean():+5.1f}"
            print(txt)
