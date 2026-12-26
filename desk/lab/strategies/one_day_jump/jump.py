# The 56 rules in desk/specs/one_day_jump_2026-12-25.md. python3 jump.py
import numpy as np, pandas as pd, math, time
from scipy.special import ndtr
t0=time.time(); F=pd.read_pickle('daily.pkl'); F={s:f for s,f in F.items() if len(f)>300 and s not in('SPCX',)}; R=.04; A=dict(o='o',h='h',l='l',c='c',v='v')
P={k:pd.DataFrame({s:f[k] for s,f in F.items()}).sort_index() for k in 'ohlcv'}; P={k:v[(v.index>='2021-12-01')&(v.index<='2026-12-23')] for k,v in P.items()}; O,H,L,C,V=(P[k] for k in 'ohlcv')
r=np.log(C).diff(); sd=(r.rolling(20,min_periods=16).std()+r.rolling(60,min_periods=45).std())/2; z=r/sd.shift(1); iv=sd*252**.5; vr=V/V.shift(1).rolling(20,min_periods=15).mean(); rng=np.log(H/L); m5=(np.log(C).diff(5)/(sd*5**.5)); gap=np.log(O.shift(-1)/C)/sd
hi20=C>=C.rolling(20).max(); lo20=C<=C.rolling(20).min(); hi252=C>=C.rolling(252,min_periods=252).max(); up=r>0; dn=r<0; rk=m5.rank(axis=1,ascending=False); rl=m5.rank(axis=1); ma=C>C.rolling(20).mean()
SG={'up 2 sd':(z>=2,1),'down 2 sd':(z<=-2,-1),'20-day high':(hi20,1),'20-day low':(lo20,-1),'252-day high':(hi252,1),'gap up .75 sd':(gap>=.75,1),'gap down .75 sd':(gap<=-.75,-1),'2x volume, up':((vr>=2)&up,1),'2x volume, down':((vr>=2)&dn,-1),'3 up days':(up&up.shift(1,fill_value=False)&up.shift(2,fill_value=False),1),'3 down days':(dn&dn.shift(1,fill_value=False)&dn.shift(2,fill_value=False),-1),'10 strongest, 5 days':(rk<=10,1),'10 weakest, 5 days':(rl<=10,-1),'narrowest of 7':(rng<=rng.rolling(7).min(),0)}
wild=pd.DataFrame(False,index=C.index,columns=C.columns); a=r.abs()
for s in C.columns:
    q=a[s].dropna(); 
    for i in range(0,len(q),63):
        b=q.iloc[i:i+63]
        if len(b)>20: wild.loc[b.idxmax(),s]=True
def bs(S,K,T,v,cp):
    q=v*np.sqrt(T); d=(np.log(S/K)+(R+v*v/2)*T)/q; D=K*np.exp(-R*T); c=S*ndtr(d)-D*ndtr(d-q); return c if cp>0 else c-S+D
def pnl(cp,hold):   # percent of the price paid, indexed by signal day t
    S0,v=O.shift(-1),iv; T0=10/365; p=bs(S0,S0,T0,v,cp); ask=p*1.02+.0004*0; fee=.0004; tgt=ask*1.5; out=pd.DataFrame(np.nan,index=C.index,columns=C.columns); done=pd.DataFrame(False,index=C.index,columns=C.columns)
    for j in range(1,hold+1):
        T=T0-(j-1)*1.4/365; ext=(H if cp>0 else L).shift(-j); best=bs(ext,S0,T-.15/365,v,cp)*.98; h=(best>=tgt)&~done; out=out.mask(h,tgt); done|=h
        if j==hold: out=out.where(done,bs(C.shift(-j),S0,T-.27/365,v,cp)*.98)
    x=(out-ask-2*fee)/ask*100; ok=O.shift(-1).notna()&C.shift(-hold).notna()&v.notna()&(v>=.08); return x.where(ok)
def hold_wild(hold): w=wild.shift(-1,fill_value=False); 
def stat(d):
    d=d.dropna(); return (len(d),d.mean(),d.mean()/(d.std(ddof=1)/math.sqrt(len(d))) if len(d)>5 else np.nan)
PN={(cp,h):pnl(cp,h) for cp in (1,-1) for h in (1,3)}; W={1:wild.shift(-1,fill_value=False).astype(bool)}; W[3]=W[1]|wild.shift(-2,fill_value=False).astype(bool)|wild.shift(-3,fill_value=False).astype(bool)
des=(C.index>='2022-03-01')&(C.index<='2024-12-30'); hol=(C.index>='2024-12-31')&(C.index<='2026-12-21')
print(C.shape,'names by day, loaded',round(time.time()-t0),'s'); print('\nbuying every name every morning, % of the price paid, average per day (t)')
for (cp,h),x in PN.items():
    for lab,xx in (('report-like days left out',x.mask(W[h])),('kept',x)): print(f"  {'call' if cp>0 else 'put '} held {h}: {lab:26} design {stat(xx.mean(axis=1)[des])[1]:+5.1f} ({stat(xx.mean(axis=1)[des])[2]:+.1f})  holdout {stat(xx.mean(axis=1)[hol])[1]:+5.1f} ({stat(xx.mean(axis=1)[hol])[2]:+.1f})  won {100*(xx[hol]>0).sum().sum()/xx[hol].notna().sum().sum():.0f}%")
print('\nrule | design days, avg %, t, over every-name %, t | holdout same | with report-like days kept: design avg, holdout avg'); ok=[]; rows=[]
for nm,(sg,d) in SG.items():
    for way in (1,-1):
        for h in (1,3):
            if d: cp=d*way; x=PN[(cp,h)].where(sg); base=PN[(cp,h)]; 
            else: cu=PN[(way,h)].where(sg&ma); cd=PN[(-way,h)].where(sg&~ma); x=cu.fillna(cd); base=PN[(way,h)].where(ma).fillna(PN[(-way,h)].where(~ma))
            xc=x.mask(W[h]); bc=base.mask(W[h]).mean(axis=1); day=xc.mean(axis=1); ex=day-bc; k=x.mean(axis=1)
            D,DE,HO,HE=stat(day[des]),stat(ex[des]),stat(day[hol]),stat(ex[hol]); good=D[1]>0 and D[2]>=3 and DE[1]>0 and DE[2]>=3 and HO[1]>0 and HO[2]>=2 and HE[1]>0 and HE[2]>=2 and D[0]>=100 and HO[0]>=100
            rows.append((D[2],f"{nm:21} {'follow' if way>0 else 'fade  '} hold {h} | {D[0]:4} {D[1]:+6.1f} t{D[2]:+5.1f} {DE[1]:+6.1f} t{DE[2]:+5.1f} | {HO[0]:4} {HO[1]:+6.1f} t{HO[2]:+5.1f} {HE[1]:+6.1f} t{HE[2]:+5.1f} | {k[des].mean():+6.1f} {k[hol].mean():+6.1f}"+(' PASS' if good else ''))); ok+=[nm]*int(good)
for _,l in sorted(rows,key=lambda q:-q[0]): print(l)
print(len(rows),'rules, passed:',ok or 'none',f'{time.time()-t0:.0f}s')
