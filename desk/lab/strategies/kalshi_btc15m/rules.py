# The 56 rules in desk/specs/kalshi_btc15m_2026-12-25.md, on real Kalshi bid and ask. python3 rules.py FOLDER, where FOLDER holds what dl.py and cb.py saved
import json, math, sys, numpy as np, pandas as pd
from datetime import datetime
from scipy.special import ndtr
D=(sys.argv[1] if len(sys.argv)>1 else '.')+'/'; ts=lambda s:int(datetime.fromisoformat(s.replace('Z','+00:00')).timestamp())
M=pd.DataFrame([json.loads(l) for l in open(D+'live.jsonl')]); M['o']=M.open_time.map(ts); M['e']=M.close_time.map(ts); M=M[M['e']-M['o']==900].drop_duplicates('ticker').sort_values('o').reset_index(drop=True)
C={}
for l in open(D+'candles_live.jsonl'): x=json.loads(l); C[x['ticker']]=x['c']
n=len(M); f=lambda v:np.nan if v in (None,'') else float(v)
bid,ask,bhi,blo,ahi,alo,vol=(np.full((n,16),np.nan) for _ in range(7))
for i,(t,o) in enumerate(zip(M.ticker,M.o)):
    for c in C.get(t,[]):
        m=(c[0]-o)//60
        if 1<=m<=15: bid[i,m],ask[i,m],bhi[i,m],blo[i,m],ahi[i,m],alo[i,m],vol[i,m]=f(c[1]),f(c[2]),f(c[3]),f(c[4]),f(c[5]),f(c[6]),f(c[8])
res=np.where(M.result=='yes',1.0,np.where(M.result=='no',0.0,np.nan)); K=M.floor_strike.astype(float).values; day=pd.to_datetime(M.o,unit='s').dt.tz_localize('UTC').dt.tz_convert('America/New_York').dt.date.astype(str).values
HOLD=(pd.to_datetime(M.o,unit='s')>=pd.Timestamp('2026-12-05 05:00')).values; FEE=lambda p:.07*p*(1-p); step=lambda p:np.where((p>=.1)&(p<.9),.01,.001); mid=(bid+ask)/2
def buy(side,m,harder=False):       # side: +1 yes, -1 no, 0 none. Price paid at the end of minute m
    p=np.where(side>0,ask[:,m],np.where(side<0,1-bid[:,m],np.nan)); p=np.where((p<=0)|(p>=.9995),np.nan,p); return p+step(p)*harder
def settle(side,p): w=np.where(side>0,res,1-res); return w-p-FEE(p)
def stat(x,q,p):
    k=q&np.isfinite(x); y=x[k]
    if len(y)<30: return dict(n=len(y),avg=np.nan,t=np.nan,win=np.nan,roi=np.nan,px=np.nan)
    g=pd.Series(y).groupby(day[k]).agg(['sum','size']); mu=y.mean(); t1=mu/(y.std(ddof=1)/math.sqrt(len(y))); r=g['sum']-mu*g['size']; t2=mu*len(y)/math.sqrt((r**2).sum()*len(g)/(len(g)-1)); t=t1 if abs(t1)<abs(t2) else t2
    return dict(n=len(y),avg=100*mu,t=t,win=(y>0).mean(),roi=100*y.sum()/p[k].sum(),px=p[k].mean())
R=[]
def add(name,side,m,x=None,p=None,xh=None):
    p=buy(side,m) if p is None else p; x=settle(side,p) if x is None else x; xh=settle(side,buy(side,m,True)) if xh is None else xh; R.append((name,stat(x,~HOLD,p),stat(x,HOLD,p),stat(xh,~HOLD,p),stat(xh,HOLD,p)))
if __name__=='__main__':
    gap=np.r_[1e9,np.diff(M.o)]; print(f'{n} markets, {np.isfinite(ask[:,1]).sum()} with quotes at minute 1, {np.isnan(res).sum()} without a result, {(gap>900).sum()-1} breaks in the run of windows. Yes won {100*np.nanmean(res):.1f}%. Design {(~HOLD).sum()}, holdout {HOLD.sum()}')
    print('typical gap between bid and ask at minutes 1, 5, 10, 14:',[round(float(np.nanmedian((ask-bid)[:,m])),3) for m in (1,5,10,14)],'average',[round(float(np.nanmean((ask-bid)[:,m])),3) for m in (1,5,10,14)])
    con=lambda k:np.r_[[False]*k,[M.o[i]-M.o[i-k]==900*k for i in range(k,n)]]; lag=lambda k:np.r_[[np.nan]*k,res[:-k]]; s=lambda v:np.where(np.isfinite(v),np.sign(v),0)
    d1=np.where(con(1),2*lag(1)-1,0); d2=np.where(con(2)&(lag(1)==lag(2)),2*lag(1)-1,0); d3=np.where(con(3)&(lag(1)==lag(2))&(lag(2)==lag(3)),2*lag(1)-1,0)
    h1=np.where(con(4),s(K-np.r_[[np.nan]*4,K[:-4]]),0); h4=np.where(con(16),s(K-np.r_[[np.nan]*16,K[:-16]]),0); k=pd.Series(K); ma=np.where(con(21),s((k.rolling(8).mean()-k.rolling(21).mean()).values),0)
    for nm,v in (('last window',d1),('two in a row',d2),('three in a row',d3),('last hour',h1),('last four hours',h4),('8 against 21 average',ma)):
        v=np.nan_to_num(v); add('A follow '+nm,v,1); add('A fade '+nm,-v,1)
    for m in (2,4,6,8,10,12): a=np.nan_to_num(np.sign(mid[:,m]-.5)); add(f'B minute {m} side ahead',a,m); add(f'B minute {m} side behind',-a,m)
    for m in (5,10,13):
        for lo,hi in ((.02,.05),(.05,.10),(.10,.20),(.80,.90),(.90,.95),(.95,.99)):
            X=[];XH=[];P=[]
            for sd in (1,-1):
                sd=np.full(n,sd); p=buy(sd,m); q=(p>=lo)&(p<hi); P.append(np.where(q,p,np.nan)); X.append(np.where(q,settle(sd,p),np.nan)); XH.append(np.where(q,settle(sd,buy(sd,m,True)),np.nan))
            pick=np.where(np.isfinite(P[0]),0,1); g=lambda A:np.where(pick==0,A[0],A[1]); add(f'C minute {m} ask {lo:.2f} to {hi:.2f}',None,m,g(X),g(P),g(XH))
    for m in (3,5):
        for tp in (.10,.20):
            a=np.nan_to_num(np.sign(mid[:,m]-.5)); out=[]
            for hard in (False,True):
                p=buy(a,m,hard); x=settle(a,p); done=np.zeros(n,bool)
                for j in range(m+1,15):
                    b=np.where(a>0,bid[:,j],1-ask[:,j]); b=np.where((b>0)&(b<1),b,np.nan); b=b-step(b)*hard; h=~done&np.isfinite(b)&np.isfinite(p)&((b>=p+tp-1e-9)|(b<=p-.20+1e-9)); x=np.where(h,b-p-FEE(p)-FEE(b),x); done|=h
                out.append(x)
            add(f'D minute {m} side ahead, sell +{100*tp:.0f}c or -20c',a,m,out[0],None,out[1])
    for lim in (.40,.45,.48):
        out=[]
        for hard in (False,True):
            z=lim-(.02 if hard else .01)+1e-9; fy=(alo[:,2:15]<=z).any(1); fn=(bhi[:,2:15]>=1-z).any(1); out.append(np.where(fy|fn,fy*(res-lim)+fn*(1-res-lim),np.nan)); 
        add(f'E both sides resting at {lim:.2f}',np.ones(n),1,out[0],np.full(n,lim),out[1])
    cb={int(x[0]):float(x[4]) for x in json.load(open(D+'coinbase_1m.json'))}; o=M.o.values; px=np.array([[cb.get(int(a)+60*j-60,np.nan) for j in range(-59,16)] for a in o]); lr=np.diff(np.log(px),axis=1); av={int(x[0]):sum(map(float,x[1:5]))/4 for x in json.load(open(D+'coinbase_1m.json'))}; base=np.array([av.get(int(q)-60,np.nan) for q in o])   # start price: the minute before the window opened, averaged like the contract does. Price at the end of minute j is column 59+j
    for th in (.03,.05,.10):
        for late in (0,1):
            side,P,PH=np.zeros(n),np.full(n,np.nan),np.full(n,np.nan)
            for m in range(2,14):
                sg=np.nanstd(lr[:,m-1:58+m],axis=1); left=np.maximum(15-m-.5,.2); fair=ndtr(np.log(px[:,59+m]/base)/(sg*np.sqrt(left)))
                for sd in (1,-1):
                    v=np.full(n,sd); now_=buy(v,m); fv=fair if sd>0 else 1-fair; h=(side==0)&np.isfinite(now_)&(fv-now_-FEE(now_)>=th); fill=buy(v,m+late); side=np.where(h,sd,side); P=np.where(h,fill,P); PH=np.where(h,buy(v,m+late,True),PH)
            add(f'F fair value beats price by {100*th:.0f}c, '+('filled a minute later' if late else 'no delay'),side,1,settle(side,P),P,settle(side,PH))
    rng=np.random.default_rng(1); add('G random side at minute 1',rng.choice([-1,1],n),1)
    print('\nrule | design: trades, average cents a contract, t, won, return on money | holdout: same | harder version: design, holdout'); ok=[]
    for nm,a,b,c,e in R:
        good=a['avg']>0 and a['t']>=3 and b['avg']>0 and b['t']>=2 and c['avg']>0 and e['avg']>0 and a['n']>=200 and b['n']>=200; ok+=[nm]*int(good)
        print(f"{nm:48} | {a['n']:5} {a['avg']:+6.2f} t{a['t']:+5.1f} {100*a['win']:3.0f}% {a['roi']:+6.1f}% | {b['n']:5} {b['avg']:+6.2f} t{b['t']:+5.1f} {100*b['win']:3.0f}% {b['roi']:+6.1f}% | {c['avg']:+6.2f} {e['avg']:+6.2f}"+(' PASS' if good else ''))
    print(len(R),'rules, passed:',ok or 'none')
    print('\nprice table, both sides pooled, end of minutes 3, 7, 11: ask paid, how often it won, average after the fee, trades')
    for per,q in (('design',~HOLD),('holdout',HOLD)):
        P=np.concatenate([buy(np.full(n,sd),m)[q] for m in (3,7,11) for sd in (1,-1)]); W=np.concatenate([(res if sd>0 else 1-res)[q] for m in (3,7,11) for sd in (1,-1)]); 
        for lo,hi in ((0,.05),(.05,.1),(.1,.2),(.2,.3),(.3,.4),(.4,.5),(.5,.6),(.6,.7),(.7,.8),(.8,.9),(.9,.95),(.95,1)):
            z=(P>=lo)&(P<hi)&np.isfinite(W); print(f"  {per:8} {lo:.2f}-{hi:.2f} paid {P[z].mean():.3f} won {W[z].mean():.3f} after fee {100*(W[z]-P[z]-FEE(P[z])).mean():+5.2f}c n {z.sum()}")
