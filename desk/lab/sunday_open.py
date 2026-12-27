"""Does an early price (Sunday evening, or Monday 8-9am ET) point the same way as the Monday open?

A count on past prices, not a trading rule. Used in desk/notes/2026-12-27_nvda.md.
Usage: python3 -I desk/lab/sunday_open.py DAILY.json HOURLY.json
  DAILY.json   Robinhood get_equity_historicals, interval day, bounds regular, from 2019-01-01, NVDA and QQQ
  HOURLY.json  the same tool, interval hour, bounds all_day_trading, from 2026-06-05, NVDA and QQQ
"""
import json,sys,statistics as st
from datetime import datetime,timedelta,date
from zoneinfo import ZoneInfo
ET=ZoneInfo('America/New_York')
def load(p):
    out={}
    for r in json.load(open(p))['data']['results']:
        k='bars' if 'bars' in r else 'historicals'
        out[r['symbol']]=[x for x in r[k] if not x.get('interpolated')]
    return out
day=load(sys.argv[1]); hr=load(sys.argv[2])
f=float
def med(v): return st.median(v) if v else float('nan')
for s in ('NVDA','QQQ'):
    dd=[(date.fromisoformat(x['begins_at'][:10]),f(x['open_price']),f(x['close_price'])) for x in day[s]]
    print('\n=====',s,'daily',len(dd),dd[0][0],dd[-1])
    h={}
    for x in hr[s]:
        t=datetime.fromisoformat(x['begins_at'].replace('Z','+00:00')).astimezone(ET); h[(t.date(),t.hour)]=(f(x['open_price']),f(x['close_price']),x['session'],x['volume'])
    rows=[]
    for (d0,o0,c0),(d1,o1,c1) in zip(dd,dd[1:]):
        if (d1-d0).days<3 or d1<date(2026,6,8): continue
        eve=d1-timedelta(days=1)
        a=h.get((eve,20)); b=h.get((d1,8)); w=h.get((eve,17)) or h.get((eve,18))
        rows.append((d1,c0,w,a,b,o1,c1))
    print('weekends with hourly data',len(rows))
    def agree(idx,mn):
        z=[(r[idx][1]/r[1]-1,r[5]/r[1]-1) for r in rows if r[idx]]
        z=[q for q in z if abs(q[0])>=mn and q[1]!=0]
        return sum((p>0)==(g>0) for p,g in z),len(z),med([abs(g-p)*100 for p,g in z])
    for nm,i in (('Sunday 8-9pm',3),('Monday 8-9am',4)):
        for mn in (0,0.003): print(nm,'min move',mn,'same direction as the open: %d of %d, median miss %.2f pct points'%agree(i,mn))
    print('finished weekends that had Sunday daytime trading:')
    for r in rows:
        if r[2]: print(' ',r[0],'close %.2f'%r[1],'Sun ~6pm %.2f (%+.2f%%)'%(r[2][1],100*(r[2][1]/r[1]-1)),'Sun 9pm',r[3] and '%.2f'%r[3][1],'Mon 9am',r[4] and '%.2f'%r[4][1],'open %.2f (%+.2f%%)'%(r[5],100*(r[5]/r[1]-1)),'close %.2f'%r[6])
    al=[(d1,o1/c0-1,c1/o1-1,c1/c0-1) for (d0,o0,c0),(d1,o1,c1) in zip(dd,dd[1:]) if (d1-d0).days>=3]
    for lo,nm in ((date(2019,1,1),'since 2019'),(date(2026,1,1),'2026'),(date(2026,10,1),'since Oct 2026')):
        q=[x for x in al if x[0]>=lo]
        print(nm,'first sessions after a weekend',len(q),'| median abs gap %.2f%%'%med([abs(x[1])*100 for x in q]),'| median abs full-day move %.2f%%'%med([abs(x[3])*100 for x in q]))
        g=[x for x in q if 0.003<=x[1]<=0.012]
        if g: print('   opened up 0.3 to 1.2%%: %d, closed above the open %d, median open-to-close %+.2f%%, mean %+.2f%%, closed above prior close %d'%(len(g),sum(x[2]>0 for x in g),100*med([x[2] for x in g]),100*st.mean([x[2] for x in g]),sum(x[3]>0 for x in g)))
    allg=[(o1/c0-1,c1/o1-1) for (d0,o0,c0),(d1,o1,c1) in zip(dd,dd[1:])]
    g=[x for x in allg if 0.003<=x[0]<=0.012]; print('any weekday since 2019, opened up 0.3 to 1.2%%: %d, closed above the open %d (%.0f%%), mean %+.2f%% | all days closed above open %.0f%%'%(len(g),sum(x[1]>0 for x in g),100*sum(x[1]>0 for x in g)/len(g),100*st.mean([x[1] for x in g]),100*sum(x[1]>0 for x in allg)/len(allg)))
    rec=[abs(c1/c0-1)*100 for (d0,o0,c0),(d1,o1,c1) in zip(dd,dd[1:])][-20:]; print('last 20 sessions, median abs day move %.2f%%'%med(rec)); print('last sessions',[(str(x[0]),x[1],x[2]) for x in dd[-8:]])
