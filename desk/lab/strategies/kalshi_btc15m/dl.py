# Download settled Kalshi 15-minute Bitcoin markets and their 1-minute bid/ask candles. Slow on purpose (about 3 calls a second), resumes where it stopped. No analysis here.
import json, os, random, sys, time, urllib.request, urllib.error
from datetime import datetime
K='https://api.elections.kalshi.com/trade-api/v2'; last=[0.0]; PACE=.55
def get(p, tries=200):         # the public budget is shared with everyone behind the same address, so be patient
    for i in range(tries):
        time.sleep(max(0,PACE-(time.time()-last[0]))); last[0]=time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(K+p, headers={'Accept':'application/json'}), timeout=40) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            b=e.read()[:200].decode('utf8','replace')
            if e.code==429: time.sleep(random.uniform(.8,1.6)); continue
            if e.code in (500,502,503,504): time.sleep(2*(i+1)); continue
            return {'http':e.code,'body':b}
        except Exception as e: time.sleep(2*(i+1))
    return {'http':'gave up'}
def ts(s): return int(datetime.fromisoformat(s.replace('Z','+00:00')).timestamp())
def listing(path, out, key='markets', maxpages=80):
    if os.path.exists(out): return [json.loads(l) for l in open(out)]
    cur='' ; rows=[]
    for _ in range(maxpages):
        r=get(path+(f'&cursor={cur}' if cur else '')); 
        if key not in r: raise SystemExit(f'listing refused, nothing saved: {r}')
        rows+=r[key]; cur=r.get('cursor')
        if not cur or not r[key]: break
    keep=('ticker','open_time','close_time','result','floor_strike','expiration_value','volume_fp','open_interest_fp','last_price_dollars')
    with open(out,'w') as f:
        for m in rows: f.write(json.dumps({k:m.get(k) for k in keep})+'\n')
    return rows
if __name__=='__main__':
    t0=time.time(); live=listing('/markets?series_ticker=KXBTC15M&status=settled&limit=1000','live.jsonl'); print('live',len(live),live[-1]['open_time'],live[0]['open_time'],f'{time.time()-t0:.0f}s',flush=True)
    old=[]
    live.sort(key=lambda m:m['open_time']); done=set()
    if os.path.exists('candles_live.jsonl'):
        for l in open('candles_live.jsonl'): done.add(json.loads(l)['ticker'])
    todo=[m for m in live if m['ticker'] not in done]; f=open('candles_live.jsonl','a')
    for i in range(0,len(todo),1):
        b=todo[i:i+1]; r=get('/markets/candlesticks?market_tickers='+','.join(m['ticker'] for m in b)+f"&start_ts={ts(b[0]['open_time'])}&end_ts={ts(b[-1]['close_time'])}&period_interval=1")
        if 'markets' not in r: print('batch',i,str(r)[:200],flush=True); continue
        for x in r['markets']: f.write(json.dumps({'ticker':x.get('market_ticker') or x.get('ticker'),'c':[[c['end_period_ts'],c['yes_bid'].get('close_dollars'),c['yes_ask'].get('close_dollars'),c['yes_bid'].get('high_dollars'),c['yes_bid'].get('low_dollars'),c['yes_ask'].get('high_dollars'),c['yes_ask'].get('low_dollars'),c['price'].get('close_dollars'),c.get('volume_fp')] for c in x['candlesticks']]})+'\n')
        f.flush()
    print('candles done',sum(1 for _ in open('candles_live.jsonl')),f'{time.time()-t0:.0f}s',flush=True)
