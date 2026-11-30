import sys, gzip, csv, math
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
ET=ZoneInfo("America/New_York")
days={}
with gzip.open(sys.argv[1],'rt') as f:
    r=csv.reader(f); next(r)
    for ts,o,h,l,c,v in r:
        t=datetime.strptime(ts,"%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).astimezone(ET)
        m=t.hour*60+t.minute
        if m<570 or m>=960: continue
        d=t.date(); o,h,l,c=float(o),float(h),float(l),float(c)
        # intraday high before 13:15 ET for exit-day logic
        x=days.get(d)
        if x is None: days[d]=[o,h,l,c,h if m<795 else 0.0]
        else:
            x[1]=max(x[1],h); x[2]=min(x[2],l); x[3]=c
            if m<795: x[4]=max(x[4],h)
ds=sorted(days); D=[days[d] for d in ds]
print("days",len(ds),ds[0],ds[-1])
closes=[x[3] for x in D]
def rv(i):
    r=[math.log(closes[j]/closes[j-1]) for j in range(i-19,i+1)]
    return (sum(a*a for a in r)/20)**.5*math.sqrt(252)
# Monday entry at open, need high >= open*(1+k) by day 3 (Wed) before 13:15
for k in (0.02,0.034,0.05):
    for label,cond in (("all",lambda i:True),("rv20>25%",lambda i:rv(i-1)>0.25)):
        n=hit=0
        for i in range(21,len(ds)-3):
            if ds[i].weekday()!=0 or ds[i+2].weekday()!=2: continue
            if not cond(i): continue
            n+=1; o=D[i][0]
            mx=max(D[i][1],D[i+1][1],D[i+2][4])
            if mx>=o*(1+k): hit+=1
        print(f"+{k*100:.1f}% by Wed 1:15pm  {label:9s} n={n} hit={hit} rate={hit/n*100:.1f}%")
