# Coinbase BTC-USD one-minute candles, 2026-11-01 to 2026-12-26 04:30Z, five at a time
import json, time, urllib.request, concurrent.futures as cf
from datetime import datetime, timezone, timedelta
a=datetime(2026,11,1,12,tzinfo=timezone.utc); z=datetime(2026,12,26,4,30,tzinfo=timezone.utc); J=[]
while a<z: J.append(a); a+=timedelta(minutes=300)
def one(s):
    e=s+timedelta(minutes=299); u=f"https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=60&start={s:%Y-%m-%dT%H:%M:%SZ}&end={e:%Y-%m-%dT%H:%M:%SZ}"
    for i in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'research'}),timeout=20) as r: return json.load(r)
        except Exception: time.sleep(1+i)
    return []
t=time.time(); out={}
with cf.ThreadPoolExecutor(5) as p:
    for r in p.map(one,J):
        for x in r: out[x[0]]=x
json.dump(sorted(out.values()),open('coinbase_1m.json','w')); n=int((z-datetime(2026,11,1,12,tzinfo=timezone.utc)).total_seconds()//60); print(len(out),'minutes of',n,f'{time.time()-t:.0f}s')
