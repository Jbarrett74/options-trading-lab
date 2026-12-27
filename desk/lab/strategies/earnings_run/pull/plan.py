import json,csv,math,collections,os
D=os.environ['WORK'].rstrip('/')+'/'   # step 2: expiry and the strikes to try for each report
ev=json.load(open(D+'events.json')); P=json.load(open(D+'raw_close.json'))
days=sorted(P['SPY']); ix={d:i for i,d in enumerate(days)}
import datetime as dt
wk=collections.OrderedDict()
for d in days: wk[dt.date.fromisoformat(d).isocalendar()[:2]]=d      # last session of each week = weekly expiry
exps=list(wk.values())
def near(x,s): return round(round(x/s)*s,2)
rows=[]
for n,r in enumerate(ev,1):
    c=P[r['symbol']][r['e10']]; i=ix[r['pre']]
    ex=next(e for e in exps if ix[e]>=i+3)
    if c<30: k=[near(c,.5),near(c,1)]
    elif c<100: k=[near(c,1),near(c,2.5),near(c,5)]
    elif c<500: k=[near(c,2.5),near(c,1),near(c,5)]
    else: k=[near(c,5),near(c,10),near(c,2.5)]
    k=list(dict.fromkeys(k))
    rows.append([f"E{n:03d}",r['symbol'],r['report'],r['timing'],r['e10'],r['e5'],r['pre'],r['post'],c,ex,ix[ex]-i]+k+['']*(3-len(k)))
with open(D+'plan.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow('event,symbol,report,timing,e10,e5,pre,post,close_e10,expiry,sessions_left_at_exit,k1,k2,k3'.split(',')); w.writerows(rows)
print(len(rows), collections.Counter(r[2][:4] for r in rows), collections.Counter(r[10] for r in rows))
for r in rows[:6]+rows[118:122]+rows[-3:]: print(r)
print(len({(r[1],r[9],r[11]) for r in rows}))
