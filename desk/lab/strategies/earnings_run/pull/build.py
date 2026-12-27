"""plan + ids + bars + stock closes -> one row per report with every price the test needs, and the two data checks."""
import csv,json,os,sys,collections
import pandas as pd, numpy as np
D=os.environ['WORK'].rstrip('/')+'/'; years=sys.argv[1:]
P=json.load(open(D+'raw_close.json')); plan={r['event']:r for r in csv.DictReader(open(D+'plan.csv'))}
rows=[];gaps=collections.Counter();why=[]
for y in years:
    B=collections.defaultdict(dict)
    for r in csv.DictReader(open(D+f'bars_{y}.csv')): B[r['id']][r['date']]=float(r['close'])
    for r in csv.DictReader(open(D+f'ids_{y}.csv')):
        p=plan[r['event']]; o=dict(event=r['event'],symbol=r['symbol'],report=p['report'],timing=p['timing'],day10=p['e10'],day5=p['e5'],before=p['pre'],after=p['post'],expiry=r['expiry'],strike=float(r['strike']))
        for k,d in (('day10',p['e10']),('day5',p['e5']),('before',p['pre']),('after',p['post']),('expiry',r['expiry'])):
            o['stock_'+k]=P[r['symbol']].get(d)
            for t in ('call','put'):
                v=B[r[t+'_id']].get(d); o[f'{t}_{k}']=v
                if v is None and k!='expiry': gaps[k]+=1; why.append((r['event'],r['symbol'],t,k,d,min(B[r[t+'_id']] or ['none']),len(B[r[t+'_id']])))
        rows.append(o)
T=pd.DataFrame(rows).sort_values('event'); T.to_csv(D+'prices_'+'_'.join(years)+'.csv',index=False)
print(len(T),'reports. missing bars by day',dict(gaps)); print(why[:30])
par=(T.call_day10-T.put_day10)-(T.stock_day10-T.strike); T['par']=par/T.stock_day10
print('parity gap, percent of the stock: median %.2f, 5th %.2f, 95th %.2f'%tuple(100*T.par.quantile([.5,.05,.95])),'over 2%:',T[T.par.abs()>.02][['event','symbol','day10','strike','stock_day10','call_day10','put_day10']].to_string(index=False) if (T.par.abs()>.02).any() else 'none')
for t,s in (('call',1),('put',-1)):
    iv=np.maximum(s*(T.stock_expiry-T.strike),0); e=(T[t+'_expiry']-iv).abs(); bad=T[(e>.05)&(e>.01*iv)]
    print(t,'last close away from its value at expiry:',len(bad),'of',int(T[t+'_expiry'].notna().sum())); 
    if len(bad): print(bad.assign(value=iv,err=e)[['event','symbol','expiry','strike','stock_expiry',t+'_expiry','value']].head(14).to_string(index=False))
print('strike away from the stock on day 10: median %.2f%%, worst %.2f%%'%(100*(T.strike/T.stock_day10-1).abs().median(),100*(T.strike/T.stock_day10-1).abs().max()))
# trend: did the stock rise over the 60 sessions before each buy? (splits taken out)
days=sorted(P['SPY']); ix={d:i for i,d in enumerate(days)}; SPLIT={'NFLX':('2025-11-17',10)}
def c(s,d): v=P[s][d]; return v/SPLIT[s][1] if s in SPLIT and d<SPLIT[s][0] else v
for k in ('day10','day5','before'): T['up_'+k]=[int(c(r.symbol,getattr(r,k))>c(r.symbol,days[ix[getattr(r,k)]-60])) for r in T.itertuples()]
T.drop(columns='par').to_csv(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/prices_'+'_'.join(years)+'.csv',index=False)
