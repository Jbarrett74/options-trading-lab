# Record the same 15-minute Bitcoin bet on Kalshi (every second) and Polymarket US (its public copy, refreshed about every 30 seconds, with its own time stamp). Look only, no login. python3 two_ex.py OUTFILE MINUTES
import concurrent.futures as cf, json, sys, time, urllib.request
from datetime import datetime, timezone
out, mins = sys.argv[1], float(sys.argv[2]); K = 'https://api.elections.kalshi.com/trade-api/v2'; P = 'https://gateway.polymarket.us/v1'
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={'Accept': 'application/json', 'User-Agent': 'research'}), timeout=6) as r: d = json.load(r); d['age'] = r.headers.get('age'); return time.time(), d
    except Exception as e: return time.time(), {'error': str(e)[:80]}
def trim(d):
    m = d.get('marketData') or {}; g = lambda k: [[float(x['px']['value']), float(x['qty'])] for x in (m.get(k) or [])[:3]]
    return {'bids': g('bids'), 'offers': g('offers'), 'state': m.get('state'), 'as_of': m.get('transactTime'), 'age': d.get('age')} if m else d
stop = time.time() + 60 * mins; ex = cf.ThreadPoolExecutor(2); cur = None; tick = None; n = 0
with open(out, 'a', buffering=1) as f:
    while time.time() < stop:
        t0 = time.time(); w = int(t0) - int(t0) % 900
        if w != cur:
            _, d = get(K + '/markets?series_ticker=KXBTC15M&status=open&limit=5'); m = [x for x in d.get('markets', []) if x['open_time'] == datetime.fromtimestamp(w, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')]
            if not m: time.sleep(1); continue
            cur, tick, asked = w, m[0]['ticker'], False; slug = datetime.fromtimestamp(w, timezone.utc).strftime('cpc-btc-updown-15m-%Y-%m-%d-%H%Mz'); f.write(json.dumps({'window': w, 'kalshi': tick, 'strike': m[0]['floor_strike'], 'slug': slug}) + '\n')
        if not asked and t0 - w > 90: _, d = get(P + '/market/slug/' + slug); f.write(json.dumps({'window': w, 'poly': (d.get('market') or d).get('assetPriceTerms')}) + '\n'); asked = True
        a = ex.submit(get, f'{K}/markets/{tick}/orderbook?depth=5'); q = ex.submit(get, f'{P}/markets/{slug}/book') if n % 4 == 0 else None; a = a.result(); b = q.result() if q else None; n += 1
        f.write(json.dumps({'t': round(t0, 2), 'w': w, 'ka': round(a[0] - t0, 2), 'pa': round(b[0] - t0, 2) if b else None, 'k': a[1].get('orderbook_fp') or a[1], 'p': trim(b[1]) if b else None}) + '\n'); time.sleep(max(0, 1 - (time.time() - t0)))
