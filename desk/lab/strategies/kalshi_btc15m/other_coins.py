# One rule from the Bitcoin test on ETH, SOL, XRP, DOGE and BNB, as fixed in desk/specs/kalshi_other_coins_2026-12-26.md. python3 other_coins.py get FOLDER [PART PARTS] downloads (slow on purpose, resumes), python3 other_coins.py test FOLDER reads
import glob, json, math, os, sys, time, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dl
COINS = ('ETH', 'SOL', 'XRP', 'DOGE', 'BNB'); ts = dl.ts; FEE = lambda p: .07 * p * (1 - p)
def pull(b):       # one bulk call allows 10,000 minute bars, so split when a gap makes the span too long
    r = dl.get('/markets/candlesticks?market_tickers=' + ','.join(m['ticker'] for m in b) + f"&start_ts={ts(b[0]['open_time'])}&end_ts={ts(b[-1]['close_time'])}&period_interval=1")
    if 'markets' in r: return r['markets']
    if len(b) == 1: print('missing', b[0]['ticker'], str(r)[:120], flush=True); return []
    return pull(b[:len(b) // 2]) + pull(b[len(b) // 2:])
def download(d, part=0, parts=1):       # all coins for 11 windows in one call, the most that fits. parts > 1 splits the work over that many slow streams
    dl.PACE = 1.0; t0 = time.time(); live = sorted((m for c in COINS for m in dl.listing(f'/markets?series_ticker=KX{c}15M&status=settled&limit=1000', f'{d}/{c}_live.jsonl')), key=lambda m: (m['open_time'], m['ticker']))
    done = set(candles(d)); wins = sorted({m['open_time'] for m in live}); by = {}
    for m in live: by.setdefault(m['open_time'], []).append(m)
    blocks = [[m for w in wins[i:i + 11] for m in by[w] if m['ticker'] not in done] for i in range(0, len(wins), 11)]; blocks = [b for b in blocks if b][part::parts]; print(len(live), 'markets,', len(done), 'saved before,', len(blocks), 'calls in this stream', flush=True)
    with open(f'{d}/part{part}_candles.jsonl', 'a') as f:
        for n, b in enumerate(blocks):
            for x in pull(b): f.write(json.dumps({'ticker': x.get('market_ticker') or x.get('ticker'), 'c': [[k['end_period_ts'], k['yes_bid'].get('close_dollars'), k['yes_ask'].get('close_dollars'), k.get('volume_fp')] for k in x['candlesticks']]}) + '\n')
            f.flush()
            if n % 25 == 24: print(n + 1, f'{time.time() - t0:.0f}s', flush=True)
    print('stream done', f'{time.time() - t0:.0f}s', flush=True)
def candles(d):
    C = {}
    for p in glob.glob(d + '/*_candles.jsonl'):
        for l in open(p):
            try: x = json.loads(l); C[x['ticker']] = x['c']
            except ValueError: pass          # a line cut off when a stream was stopped
    return C
def load(d):
    rows = []; f = lambda v: np.nan if v in (None, '') else float(v); C = candles(d)
    for c in COINS:
        seen = set()
        for l in open(f'{d}/{c}_live.jsonl'):
            m = json.loads(l); o = ts(m['open_time'])
            if ts(m['close_time']) - o != 900 or m['ticker'] in seen: continue
            seen.add(m['ticker']); q = {(k[0] - o) // 60: k for k in C.get(m['ticker'], [])}; r = {'yes': 1., 'no': 0.}.get(m['result'], np.nan)
            for mn in (5, 10, 13):
                k = q.get(mn)
                if k: b, a = f(k[1]), f(k[2]); rows += [(c, o, mn, a, r, a - b), (c, o, mn, 1 - b, 1 - r, a - b)]
    R = pd.DataFrame(rows, columns=['coin', 'o', 'minute', 'p', 'won', 'gap']); R['day'] = pd.to_datetime(R.o, unit='s').dt.tz_localize('UTC').dt.tz_convert('America/New_York').dt.date.astype(str); return R[(R.p > 0) & (R.p < .9995) & R.won.notna()]
def tval(x, g):
    s = pd.Series(np.asarray(x)).groupby(np.asarray(g)).agg(['sum', 'size']); mu = np.mean(x); return mu * len(x) / math.sqrt(((s['sum'] - mu * s['size']) ** 2).sum() * len(s) / (len(s) - 1)) if len(s) > 1 else np.nan
def line(q, worse=0.):
    p = q.p + worse; x = 100 * (q.won - p - FEE(p)); ts_ = (x.mean() / (x.std(ddof=1) / math.sqrt(len(x))), tval(x, q.o), tval(x, q.day)); return dict(n=len(x), avg=x.mean(), t=min(ts_, key=abs), ts=ts_, win=100 * q.won.mean(), paid=q.p.mean(), lost=int((q.won == 0).sum()), gap=100 * q.gap.median(), windows=q.o.nunique())
say = lambda s: f"{s['n']:5} buys in {s['windows']:4} windows, paid {s['paid']:.3f}, won {s['win']:.1f}%, lost {s['lost']}, average {s['avg']:+.2f}c, t {s['t']:+.1f}, gap {s['gap']:.1f}c"
if __name__ == '__main__':
    if sys.argv[1] == 'get': download(sys.argv[2], *map(int, sys.argv[3:])); sys.exit()
    R = load(sys.argv[2]); cut = pd.Timestamp('2026-12-05 05:00', tz='UTC').timestamp(); print({c: int(g.o.nunique()) for c, g in R[R.minute == 5].groupby('coin')}, 'windows with quotes at minute 5,', R.day.min(), 'to', R.day.max())
    q = R[(R.minute == 5) & (R.p >= .90) & (R.p < .95)]; a, e, l, h = line(q), line(q[q.o < cut]), line(q[q.o >= cut]), line(q, .01)
    print('THE RULE  all     ', say(a), 't per trade, window, day:', [round(v, 2) for v in a['ts']]); print('          before 12/05', say(e)); print('          from 12/05  ', say(l)); print('          paying 1c more', say(h))
    for c, g in q.groupby('coin'): print('         ', c.ljust(12), say(line(g)))
    print('PASS' if a['avg'] > 0 and a['t'] >= 2 and e['avg'] > 0 and l['avg'] > 0 and h['avg'] > 0 else 'FAIL', '\ncontext only:')
    for mn in (5, 10, 13):
        for lo, hi in ((.80, .90), (.90, .95), (.95, .99)): z = R[(R.minute == mn) & (R.p >= lo) & (R.p < hi)]; print(f'  minute {mn:2} ask {lo:.2f} to {hi:.2f}', say(line(z)))
