"""Seasonal and all-days history of the return from session 2 after December expiration to a target session."""
import pandas as pd, numpy as np
import os; R=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","..","..","")
VIX=pd.read_csv(R+"backtests/vrp_study/prices_spy_vix.csv",parse_dates=["date"]).set_index("date").sort_index()["vix"]
def closes(t): return pd.read_csv(R+f"desk/lab/data/{t.lower()}_daily.csv",parse_dates=["date"]).set_index("date").sort_index().close
def third_friday(y):
    f=pd.Timestamp(y,12,1); return f+pd.Timedelta(days=(4-f.weekday())%7+14)
def seasonal(t,target):
    """target: 'dec31' last session of the year, 'jan4' or 'jan5' the 4th or 5th January session, 'jan10' the 10th"""
    c=closes(t); D=c.index; rows=[]
    for y in range(2000,2026):
        s=D[D>third_friday(y)][1]
        if target=="dec31": e=D[D.year==y][-1]
        else: e=D[D.year==y+1][int(target[3:])-1]
        rows.append(dict(year=y,s=s,e=e,r=c[e]/c[s]-1,vix=VIX.asof(s),n=len(D[(D>s)&(D<=e)])))
    return pd.DataFrame(rows).set_index("year")
def alldays(t,h,start="2000-01-01"):
    c=closes(t); r=c.shift(-h)/c-1; d=pd.DataFrame(dict(r=r,vix=VIX.reindex(c.index).ffill())).dropna()
    return d[d.index>=start]
if __name__=="__main__":
    for t in ("SPY","IWM","QQQ"):
        for tg in ("dec31","jan4","jan5","jan10"):
            h=seasonal(t,tg); a=alldays(t,int(round(h.n.mean())))
            sc=h.r*17.83/h.vix; sa=a.r*17.83/a.vix
            print(f"{t} {tg}: sessions {h.n.min()}-{h.n.max()} | seasonal up {(h.r>0).sum()}/26 mean {100*h.r.mean():+.2f}% med {100*h.r.median():+.2f}% scaled mean {100*sc.mean():+.2f}% sd {100*sc.std():.2f}% | halves {100*h.r[h.index<=2012].mean():+.2f}/{100*h.r[h.index>2012].mean():+.2f} | all days n {len(a)} mean {100*a.r.mean():+.2f}% scaled mean {100*sa.mean():+.2f}% sd {100*sa.std():.2f}% up {100*(a.r>0).mean():.0f}%")
