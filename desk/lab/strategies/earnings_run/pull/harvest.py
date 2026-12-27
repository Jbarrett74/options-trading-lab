"""Bookkeeping for the option price harvest. Reads tool answers straight from the session logs, so no id is ever typed by hand.
  python3 harvest.py ids 2025     -> lists the next contract lookups still needed (symbol, expiry, strike)
  python3 harvest.py bars 2025    -> lists the next price calls still needed (10 ids each, with dates)
  python3 harvest.py status 2025  -> counts
Writes ids_YEAR.csv and bars_YEAR.csv to the folder in WORK on every run.
An agent makes the calls it lists. Answers over 100,000 characters are saved to a file by the tool, so 10 contracts with 270 days
of prices cost about 500 tokens. 120 reports took 2.5 minutes and about 175,000 tokens of a small model."""
import sys,json,csv,glob,os,re,datetime as dt,collections
D=os.environ['WORK'].rstrip('/')+'/'
LOG='/root/.claude/projects/-home-user-options-trading-lab/'
mode,year=sys.argv[1],sys.argv[2]
plan=[r for r in csv.DictReader(open(D+'plan.csv')) if r['report'][:4]==year]
since=dt.datetime(2026,12,27,18,0,tzinfo=dt.timezone.utc).timestamp()
use={}; ins={}; tried=set(); bars={}; seen=set()
def strikekey(s): return f"{float(s):.2f}"
def eat_hist(txt):
    try: d=json.loads(txt)
    except Exception: return
    for x in d.get('data',{}).get('results',[]):
        i=x['instrument_id']; seen.add(i)
        for b in x['bars']:
            if not b.get('interpolated'): bars.setdefault(i,{})[b['begins_at'][:10]]=b['close_price']
for f in glob.glob(LOG+'**/*.jsonl',recursive=True):
    if os.path.getmtime(f)<since: continue
    for l in open(f,errors='replace'):
        if 'get_option_instruments' not in l and 'get_option_historicals' not in l and 'tool_result' not in l: continue
        try: d=json.loads(l)
        except Exception: continue
        m=d.get('message',{}); c=m.get('content') if isinstance(m,dict) else None
        if not isinstance(c,list): continue
        for x in c:
            if x.get('type')=='tool_use' and x.get('name','').endswith(('get_option_instruments','get_option_historicals')):
                use[x['id']]=(x['name'].split('__')[-1],x['input'],d.get('timestamp',''))
            elif x.get('type')=='tool_result' and x.get('tool_use_id') in use:
                n,inp,ts=use[x['tool_use_id']]
                t=x.get('content'); t=t if isinstance(t,str) else ''.join(y.get('text','') for y in (t or []) if isinstance(y,dict))
                if n=='get_option_instruments':
                    try: o=json.loads(t)
                    except Exception: continue
                    if inp.get('strike_price'):
                        for e in (inp.get('expiration_dates') or '').split(','): tried.add((inp.get('chain_symbol'),e.strip(),strikekey(inp['strike_price'])))
                    for q in o.get('data',{}).get('instruments',[]):
                        ins[(q['chain_symbol'],q['expiration_date'],strikekey(q['strike_price']),q['type'])]=q['id']
                else:
                    g=re.search(r'saved to (/\S+?\.txt)',t)
                    if g and os.path.exists(g.group(1)): eat_hist(open(g.group(1)).read())
                    elif not g: eat_hist(t)
need=[];rows=[];dead=[]
for r in plan:
    ks=[k for k in (r['k1'],r['k2'],r['k3']) if k]; hit=None
    for k in ks:
        key=(r['symbol'],r['expiry'],strikekey(k))
        if key+('call',) in ins and key+('put',) in ins: hit=k; break
    if hit: rows.append([r['event'],r['symbol'],r['expiry'],hit,ins[(r['symbol'],r['expiry'],strikekey(hit),'call')],ins[(r['symbol'],r['expiry'],strikekey(hit),'put')]]); continue
    left=[k for k in ks if (r['symbol'],r['expiry'],strikekey(k)) not in tried]
    (need if left else dead).append((r['event'],r['symbol'],r['expiry'],left[0] if left else ks))
with open(D+f'ids_{year}.csv','w',newline='') as f: w=csv.writer(f); w.writerow('event,symbol,expiry,strike,call_id,put_id'.split(',')); w.writerows(rows)
with open(D+f'bars_{year}.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow('id,date,close'.split(','))
    ok={i for r in rows for i in r[4:6]}
    for i in ok:
        for k,v in sorted(bars.get(i,{}).items()): w.writerow([i,k,v])
todo=[(r[2],i) for r in rows for i in r[4:6] if i not in seen]
if mode=='ids':
    print(f"{len(rows)} of {len(plan)} events have both contracts. {len(need)} lookups needed now:")
    for n in need: print(f"chain_symbol={n[1]} expiration_dates={n[2]} strike_price={float(n[3]):.4f} state=expired")
    if dead: print('no strike found, tell the lead:',dead)
elif mode=='bars':
    todo.sort(); print(f"{len(todo)} contracts still need prices, {-(-len(todo)//10)} calls:")
    for j in range(0,len(todo),10):
        g=todo[j:j+10]; a=(dt.date.fromisoformat(g[0][0])-dt.timedelta(days=270)).isoformat(); b=(dt.date.fromisoformat(g[-1][0])+dt.timedelta(days=1)).isoformat()
        print(f"start_time={a} end_time={b} interval=day instrument_ids={json.dumps([i for _,i in g])}")
else:
    full=sum(all(p in bars.get(i,{}) for p in (r['e10'],r['e5'],r['pre'],r['post'])) for r in plan for i in next((x[4:6] for x in rows if x[0]==r['event']),[]))
    print(f"events {len(plan)}, with contracts {len(rows)}, no strike {len(dead)}, contracts with prices {len(rows)*2-len(todo)}, contracts with all four dates {full}")
