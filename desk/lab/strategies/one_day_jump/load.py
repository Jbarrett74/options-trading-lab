# Five years of daily open, high, low, close, volume for the wide list, from the saved Robinhood pulls. python3 load.py FOLDER
import json,glob,os,sys,pandas as pd
R=sys.argv[1]+'/'   # folder with the saved Robinhood pulls
F={}
for p in sorted(glob.glob(R+'*get_equity_historicals*.txt'),key=os.path.getmtime):
    try: d=json.load(open(p))
    except Exception: continue
    for x in d['data']['results']:
        if x.get('interval')!='day' or len(x['bars'])<200: continue
        f=pd.DataFrame([(b['begins_at'][:10],float(b['open_price']),float(b['high_price']),float(b['low_price']),float(b['close_price']),float(b['volume'])) for b in x['bars'] if not b.get('interpolated')],columns=['d','o','h','l','c','v']).set_index('d')
        if f.index[-1]<'2026-12-01': continue
        F[x['symbol']]=f if x['symbol'] not in F or len(f)>=len(F[x['symbol']]) else F[x['symbol']]
print(len(F),'names'); pd.to_pickle(F,'daily.pkl')
import collections; print(collections.Counter(f.index[-1] for f in F.values())); print('short history:',{s:len(f) for s,f in F.items() if len(f)<800})
