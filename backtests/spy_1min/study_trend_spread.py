"""Backtest the user's real-money rule shape on SPY, 2000-2026 (daily closes from 1-min data):
1-wide debit put (call) spread, short strike ~2% OTM, ~11 calendar days to expiry, entered at the close
when SPY is below (above) BOTH its 20- and 50-day averages; held to the close the day before expiry.
Priced with Black-Scholes at IV = k x 20-day realized vol (k = 0.9, 1.1, 1.3), plus a 0.02 half-spread per leg each way.
Spread prices depend far less on the IV level than single options, but this is still a model, not real fills."""
import sys, gzip, csv, math
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
ET=ZoneInfo("America/New_York")
def N(x): return 0.5*(1+math.erf(x/math.sqrt(2)))
def bs(S,K,T,v,call):
    if T<=0: return max(S-K,0) if call else max(K-S,0)
    s=v*math.sqrt(T); d1=(math.log(S/K)+0.5*s*s)/s; d2=d1-s
    return S*N(d1)-K*N(d2) if call else K*N(-d2)-S*N(-d1)
closes={}
with gzip.open(sys.argv[1],'rt') as f:
    r=csv.reader(f); next(r)
    for ts,o,h,l,c,v in r:
        t=datetime.strptime(ts,"%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).astimezone(ET); m=t.hour*60+t.minute
        if 570<=m<960: closes[t.date()]=float(c)
ds=sorted(closes); C=[closes[d] for d in ds]
def rv(i):
    r=[math.log(C[j]/C[j-1]) for j in range(i-19,i+1)]; return (sum(a*a for a in r)/20)**.5*math.sqrt(252)
out=[]
for k in (0.9,1.1,1.3):
  for side in ("bear","bull","bear_nofilter","bull_nofilter"):
    res=[]; i=50
    while i < len(ds)-9:
        s20=sum(C[i-19:i+1])/20; s50=sum(C[i-49:i+1])/50; S=C[i]
        ok = (S<s20 and S<s50) if side=="bear" else (S>s20 and S>s50) if side=="bull" else True
        if not ok: i+=1; continue
        call = side.startswith("bull"); iv=max(0.08,k*rv(i))
        K1 = round(S*(0.98 if not call else 1.02)); K2 = K1-1 if not call else K1+1
        T0=11/365; Tx=1/365; j=i+7  # about 7 trading days = 10 calendar days, exit day before expiry
        debit=bs(S,K1,T0,iv,call)-bs(S,K2,T0,iv,call)+0.04+0.0008
        if debit>=0.9 or debit<=0.05: i+=1; continue
        Sx=C[j]; val=max(bs(Sx,K1,Tx,iv,call)-bs(Sx,K2,Tx,iv,call)-0.04,0)
        res.append((ds[i].year,(val-debit)*100,debit*100)); i+=5   # one entry per week
    n=len(res); w=sum(1 for x in res if x[1]>0); tot=sum(x[1] for x in res)
    late=[x for x in res if x[0]>=2018]
    out.append(f"| {k} | {side} | {n} | {w/n*100:.0f}% | {tot/n:+.2f} | {sum(x[1]/x[2] for x in res)/n*100:+.1f}% | {sum(x[1] for x in late)/max(len(late),1):+.2f} ({len(late)}) |")
print("| IV x RV20 | Rule | Trades | Win % | Avg P&L $ | Avg return on risk | Avg P&L 2018+ (n) |\n|---|---|---|---|---|---|---|")
print("\n".join(out))
