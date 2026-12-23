"""Idea Q7 of 2026-12-23 rerun with the last regular minute (before 4pm) as the close, for all years.

The daily file closes of 2005 to 2008 are about 4:15pm prices, see desk/notes/data_quality.md. python3 q7_close_check.py
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import signals as S, batch1223 as B
D=S.D; cl=D.close.astype(float); days=[d for d in S.IX if S.START<=d<=S.END]; rows=[]
for d in days:
    b=S.E.intraday(d)
    if b is None or not len(b): continue
    m=b.m.values; k=np.searchsorted(m,960)-1; i=np.searchsorted(m,930)
    if k<0 or i>=len(b): continue
    rows.append((d,float(b.o.iloc[i]) if m[i]<960 else np.nan,float(b.c.iloc[k]),int(m[k]),int(m[-1])))
j=pd.DataFrame(rows,columns=['d','p1530','last','lastmin','filelast']).set_index('d'); j['daily']=cl.reindex(j.index); j['y']=[d.year for d in j.index]; j['gap']=100*(j.daily/j['last']-1)
g=j[j.lastmin>=955].groupby('y'); print('sessions with minute bars',len(j),'| last minute in file, most common',j.filelast.mode().tolist())
print(pd.DataFrame({'n':g.size(),'median_abs_gap%':g.gap.apply(lambda x:x.abs().median()),'share>0.05%':g.gap.apply(lambda x:(x.abs()>.05).mean())}).round(3).T.to_string())
def sig(px):
    s={}
    for d,r in j.iterrows():
        a,b=r.p1530,r[px]
        if np.isfinite(a) and np.isfinite(b) and .004<=abs(b/a-1)<.05: s[d]=1 if b>a else -1
    return s
for lab,px in (('as run: daily close','daily'),('fixed: last regular minute','last')):
    q=sig(px); tr=B.trades(q,5,S.START,S.END); r=B.judge('Q7',tr); y=pd.to_datetime(tr.entry.astype(str)).dt.year
    print(f"{lab:28s} signals {len(q)} n {r['n']} calls {r['calls']} win {r['win']:.2f} mean {r['mean']:+.2f} t {r['t']:.2f} x1.5 {r['x15']:+.2f} base {r['base']:+.2f} t_base {r['t_base']:.2f} opp {r['opp']:+.2f} t_opp {r['t_opp']:.2f} {r['verdict']} | 2005-08 n {(y<=2008).sum()} mean {tr.r[y<=2008].mean():+.2f} | 2009-17 n {(y>2008).sum()} mean {tr.r[y>2008].mean():+.2f}")
