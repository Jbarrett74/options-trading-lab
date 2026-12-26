# Same-moment gaps between Kalshi and Polymarket US, as written in desk/specs/two_exchange_gap_2026-12-25.md. python3 two_ex_read.py RECORDING
import json, sys, collections
from datetime import datetime
KA, PO, meta = {}, {}, collections.defaultdict(dict)
for l in open(sys.argv[1]):
    x = json.loads(l)
    if 'window' in x: meta[x['window']].update(x); continue
    k, p = x['k'], x['p']; w = x['w']
    if k and 'error' not in k:
        y = max(((float(a), float(q)) for a, q in k.get('yes_dollars') or []), default=None); n = max(((float(a), float(q)) for a, q in k.get('no_dollars') or []), default=None)
        KA[int(x['t'])] = (w, (round(1 - n[0], 4), n[1]) if n else None, (round(1 - y[0], 4), y[1]) if y else None)          # price of Yes, price of No
    if p and p.get('as_of') and p.get('state') == 'MARKET_STATE_OPEN':
        s = datetime.fromisoformat(p['as_of'][:26].rstrip('Z') + '+00:00').timestamp(); b = max(map(tuple, p['bids']), default=None); o = min(map(tuple, p['offers']), default=None)
        PO[(w, p['as_of'])] = (s, o, (round(1 - b[0], 4), b[1]) if b else None)
fk = lambda q: .07 * q * (1 - q); med = lambda v: sorted(v)[len(v) // 2] if v else float('nan')
def lock(k, p, rate):   # best of the two ways round: dollars left per contract after fees, contracts, cost before fees
    v = [(1 - a[0] - b[0] - fk(a[0]) - rate * b[0] * (1 - b[0]), min(a[1], b[1]), a[0] + b[0]) for a, b in ((k[1], p[2]), (k[2], p[1])) if a and b]
    return max(v) if v else None
pairs = []
for (w, _), p in sorted(PO.items(), key=lambda q: q[1][0]):
    if not (w <= p[0] < w + 900): continue
    k = [KA.get(int(p[0]) + j) for j in (0, 1, 2, 3, 5, 10)]
    if k[0] and k[0][0] == w: pairs.append((w, p, k))
t = sorted(KA); print(f"{len(t)} seconds of Kalshi over {(t[-1]-t[0])/60:.0f} minutes, {len(pairs)} fair same-second comparisons in {len({p[0] for p in pairs})} windows")
for w, m in sorted(meta.items()):
    a, b = m.get('strike'), ((m.get('poly') or {}).get('priceToBeat') or {}).get('value'); print('  window', m.get('kalshi'), 'start price', a, b, 'same' if b and abs(float(b) - float(a)) < .005 else 'NOT THE SAME OR NOT READ')
print('typical gap between bid and ask: Kalshi %.1fc, Polymarket US %.1fc' % (100 * med([k[0][1][0] + k[0][2][0] - 1 for _, _, k in pairs if k[0][1] and k[0][2]]), 100 * med([p[1][0] + p[2][0] - 1 for _, p, _ in pairs if p[1] and p[2]])))
mid = lambda a, b: (a[0] + 1 - b[0]) / 2
d = [100 * (mid(k[0][1], k[0][2]) - mid(p[1], p[2])) for _, p, k in pairs if k[0][1] and k[0][2] and p[1] and p[2]]; print('Kalshi middle price minus Polymarket middle price: average %+.1fc, typical size %.1fc, largest %.1fc' % (sum(d) / max(1, len(d)), med([abs(v) for v in d]), max(map(abs, d), default=0)))
for lab, rate in (('no fees at all', None), ('API fees', .0695), ('API fees, 70% of Polymarket fee back (ends 12/31)', .0695 * .3), ('app fees', .11)):
    for j, when in ((0, 'same second'), (2, 'Kalshi price 2 seconds later')):
        v = [(1 - x[2], x[1], x[2]) if rate is None else x for x in ((lock(k[j], p, rate or 0) if k[j] and k[j][0] == w else None) for w, p, k in pairs) if x]
        g = [x for x in v if x[0] > 1e-9]; c1 = [x for x in g if x[0] >= .01]; usd = [x[0] * min(x[1], 100 / x[2]) for x in g]
        print(f"  {lab:50} {when:29}: locks in {len(g)} of {len(v)} ({100*len(g)/max(1,len(v)):.0f}%), 1c or more in {len(c1)} ({100*len(c1)/max(1,len(v)):.0f}%), average {100*sum(x[0] for x in g)/max(1,len(g)):.1f}c, typical size on offer {med([x[1] for x in g]):.0f} contracts, ${sum(usd)/max(1,len(usd)):.2f} each at $100 a side")
