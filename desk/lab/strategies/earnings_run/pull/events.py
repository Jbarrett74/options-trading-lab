import json,gzip,glob,os,collections
import numpy as np
OUT=os.environ['WORK'].rstrip('/')+'/'   # step 1: 240 reports with their four dates, from the saved calendar and daily price pulls
ev={}
for l in gzip.open('/home/user/options-trading-lab/data/archive/robinhood/2026-12-27.jsonl.gz','rt'):
    r=json.loads(l)
    if r['tool']!='get_earnings_calendar': continue
    o=r['output']; o=json.loads(o) if isinstance(o,str) else o
    for x in o['data']['results']:
        ev[(x['symbol'],x['report']['date'])]=(x['report']['timing'],x['report']['verified'],x['eps']['actual'],x['eps']['estimate'])
U='AMZN AAPL META NVDA MSFT BAC GOOGL NFLX MU GE JPM INTC BA WFC C T XOM CMCSA JNJ V DIS HD WMT CSCO AVGO VZ IBM GS ORCL PYPL'.split()
f=max(glob.glob('/root/.claude/projects/-home-user-options-trading-lab/*/tool-results/mcp-Robinhood_Trading-get_equity_historicals-*.txt'),key=os.path.getmtime)
P={q['symbol']:{b['begins_at'][:10]:float(b['close_price']) for b in q['bars'] if not b.get('interpolated')} for q in json.load(open(f))['data']['results']}
days=sorted(P['SPY']); ix={d:i for i,d in enumerate(days)}
rows=[]; miss=[]
for (s,d),(t,v,a,e) in sorted(ev.items(),key=lambda z:(z[0][1],z[0][0])):
    if s not in U or a is None or d<'2025-01-01': continue
    i=ix.get(d)
    if i is None: miss.append((s,d,t)); continue
    pre=i-1 if t=='am' else i
    if pre-10<0 or pre+1>=len(days): miss.append((s,d,t,'edge')); continue
    rows.append(dict(symbol=s,report=d,timing=t,verified=v,e10=days[pre-10],e5=days[pre-5],pre=days[pre],post=days[pre+1],pre2=days[pre-1],post2=days[min(pre+2,len(days)-1)]))
c=collections.Counter((r['symbol'],r['report'][:4]) for r in rows)
print(len(rows),'missing',miss); print({k:v for k,v in c.items() if v!=4}); print(collections.Counter(r['timing'] for r in rows), collections.Counter(r['verified'] for r in rows))
# timing check: the biggest move should be pre to post
R=lambda s,a,b: abs(np.log(P[s][b]/P[s][a]))
x=np.array([[R(r['symbol'],r['pre2'],r['pre']),R(r['symbol'],r['pre'],r['post']),R(r['symbol'],r['post'],r['post2'])] for r in rows])
print('average abs move: day before, report day, day after', (100*x.mean(0)).round(2)); 
bad=[(r['symbol'],r['report'],r['timing'],*(100*y).round(1)) for r,y in zip(rows,x) if y[1]<max(y[0],y[2])*0.4 and max(y[0],y[2])>.04]; print('suspicious',bad)
json.dump(rows,open(OUT+'events.json','w')); json.dump(P,open(OUT+'raw_close.json','w'))
sp=[(s,days[i],round(P[s][days[i]]/P[s][days[i-1]],3)) for s in U for i in range(1,len(days)) if days[i] in P[s] and days[i-1] in P[s] and not .7<P[s][days[i]]/P[s][days[i-1]]<1.4]; print('splits or huge moves',sp)
