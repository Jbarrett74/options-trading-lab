"""For information: this morning's options judged again with the clock of desk/specs/odds_clock_2026-12-28.md. Changes nothing."""
import io, contextlib, sys
import os
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4))
src=open(R+'/tools/idea_odds.py').read()
a='''    days = [(t - now).total_seconds() / year for t in ends]
'''; b='''    c["T"] = (datetime.fromisoformat(c["expiry"] + "T16:00:00").replace(tzinfo=ET) - now).total_seconds() / year
'''
assert src.count(a)==1 and src.count(b)==1
new='''    _e = datetime.fromisoformat(c["expiry"] + "T16:00:00").replace(tzinfo=ET)
    _all = [t.to_pydatetime() for t in mcal.get_calendar("NYSE").schedule(start_date=today, end_date=c["expiry"])["market_close"]]
    def _years(t):
        rest = max((datetime(now.astimezone(ET).year, now.astimezone(ET).month, now.astimezone(ET).day, 16, tzinfo=ET) - now).total_seconds(), 0) / 86400
        n = sum(1 for x in _all if x.astimezone(ET).date() > today and x <= t); off = (t.astimezone(ET).date() - today).days - n
        return (rest + n + W * off) / (252 + 113 * W)
'''
def tool(w):
    s=src if w is None else src.replace(a,new+'    days = [_years(t) for t in ends]\n').replace(b,'    c["T"] = _years(_all[-1])\n')
    g={'__name__':'odds','__file__':R+'/tools/idea_odds.py','W':w}; exec(compile(s,'odds','exec'),g); return g
for w in (None,.1,.2):
    g=tool(w); out=io.StringIO()
    with contextlib.redirect_stdout(out): g['main'](['--saved','--now',sys.argv[1]])
    t=out.getvalue().split('\n'); print('==== clock', 'calendar days (as told)' if w is None else f'market days, w {w}')
    for i,l in enumerate(t):
        if l[:2] in ('1.','2.','3.') or l.startswith('4.'): print(l[:150]); print('  '+' | '.join(x.strip()[:150] for x in t[i+1:i+8] if 'implied' in x or 'tell the user' in x)[:330])
    print('  TAKE:',sum(': TAKE' in l for l in t),'of',sum(l.split('. ')[0].isdigit() for l in t))
