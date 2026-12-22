import sys; sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import hist, numpy as np, pandas as pd
def closes(t):
    """Closes with factor-of-two errors and the 2005 split removed (returns beyond 40% are off by exactly 2)."""
    c=hist.closes(t); r=np.log(c).diff().fillna(0)
    bad=r.abs()>0.4; r=r.where(~bad, r-np.sign(r)*np.log(2)); assert r.abs().max()<0.2
    return np.exp(r.cumsum())*c.iloc[-1]/np.exp(r.sum())
def alldays(t,h,start="2000-01-01",end="2100"):
    c=closes(t); r=c.shift(-h)/c-1; d=pd.DataFrame(dict(r=r,vix=hist.VIX.reindex(c.index).ffill())).dropna()
    return d[(d.index>=start)&(d.index<end)]
def seasonal(t,tg):
    c=closes(t); h=hist.seasonal(t,tg); h["r"]=[c[e]/c[s]-1 for s,e in zip(h.s,h.e)]; return h
