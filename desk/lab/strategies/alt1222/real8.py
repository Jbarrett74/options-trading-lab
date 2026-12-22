"""Single IWM calls bought in the last 8 late Decembers at real Robinhood closing prices, sold at +50% / x2 / x3 or at the time stop.
A target counts as hit only if the day's close or open reached it, or the day's high did AND IWM's own high that day supports the price (stray quotes are thrown out)."""
import csv, numpy as np
from single import bs, iv
from datetime import date
import os
HERE=os.path.dirname(os.path.abspath(__file__)); B={}
for r in csv.DictReader(open(os.path.join(HERE,"real8_bars.csv"))): B.setdefault(r["occ_symbol"],{})[r["date"]]=tuple(float(r[z]) for z in ("open","high","low","close"))
U={r["date"]:tuple(float(r[z]) for z in ("open","high","low","close")) for r in csv.DictReader(open("/home/user/options-trading-lab/desk/lab/data/iwm_daily.csv"))}
def trade(occ,start,stop,mult,show=False):
    b=B.get(occ,{}); 
    if start not in b: return None
    exp=date(2000+int(occ[3:5]),int(occ[5:7]),int(occ[7:9])); K=int(occ[10:])/1000; e=b[start][3]; tp=round(e*mult+1e-9,2) if mult else 9e9
    ds=[d for d in sorted(b) if start<d<=stop]; prev=start; note=""
    for d in ds:
        o,h,l,c=b[d]; S=U[d]; dte=lambda x:max((exp-date.fromisoformat(x)).days,0.3)/365
        same_oc = abs(o-c)<1e-9   # old bars repeat the close as the open
        if not same_oc and o>=tp and bs(S[0]*1.004,K,dte(d),iv(max(b[prev][3],.01),U[prev][3],K,dte(prev),"C")*1.15,"C")>=tp*.9: return tp/e-1,d,"open"   # opens can be stray quotes, so count the target only
        if c>=tp: return tp/e-1,d,"close"
        if h>=tp:
            s=max(iv(max(b[prev][3],.01),U[prev][3],K,dte(prev),"C"),iv(max(c,.01),S[3],K,dte(d),"C")); fair=bs(S[1],K,dte(d),s,"C")
            if fair>=tp*.97: return tp/e-1,d,f"high (fair {fair:.2f})"
            note+=f" [{d[5:]} high {h:.2f} vs fair {fair:.2f}]"
        prev=d
    return b[ds[-1]][3]/e-1,ds[-1],"stop"+note
SETS={"Dec 31 (like the 273 call)":[("IWM181231C00138000","2018-12-20","2018-12-28"),("IWM191231C00169000","2019-12-20","2019-12-30"),("IWM201231C00205000","2020-12-22","2020-12-30"),("IWM211231C00227000","2021-12-22","2021-12-30"),("IWM221230C00182000","2022-12-21","2022-12-29"),("IWM231229C00201000","2023-12-20","2023-12-28"),("IWM241231C00229000","2024-12-20","2024-12-30"),("IWM251231C00260000","2025-12-22","2025-12-30")],
"Jan monthly (like the 282 call)":[("IWM190118C00146000","2018-12-26","2019-01-15"),("IWM200117C00174000","2019-12-24","2020-01-14"),("IWM210115C00214000","2020-12-22","2021-01-12"),("IWM220121C00236000","2021-12-21","2022-01-18"),("IWM230120C00188000","2022-12-20","2023-01-17"),("IWM240119C00211000","2023-12-19","2024-01-16"),("IWM250117C00235000","2024-12-24","2025-01-14"),("IWM260116C00265000","2025-12-23","2026-01-13")],
"Jan monthly (like the 278 call)":[("IWM190118C00142000","2018-12-26","2019-01-15"),("IWM200117C00172500","2019-12-24","2020-01-14"),("IWM210115C00210000","2020-12-22","2021-01-12"),("IWM220121C00232000","2021-12-21","2022-01-18"),("IWM230120C00184000","2022-12-20","2023-01-17"),("IWM240119C00209000","2023-12-19","2024-01-16"),("IWM250117C00232000","2024-12-24","2025-01-14"),("IWM260116C00262000","2025-12-23","2026-01-13")]}
if __name__=="__main__":
    for nm,L in SETS.items():
        px=59 if "278" in nm else 29; print("==",nm)
        for m in (1.5,2,3,None):
            R=[trade(o,a,z,m) for o,a,z in L]; r=np.array([x[0] for x in R]); g=np.array([100*x[0]*B[o][a][3] for x,(o,a,z) in zip(R,L)])
            print(f" target {m}: wins {int((r>0).sum())}/{len(r)}, avg {100*r.mean():+.0f}% of price paid, on a ${px} option {px*r.mean():+.1f}, actual $ {g.mean():+.0f} each")
            if m==1.5:
                for x,(o,a,z) in zip(R,L): print("   ",o,"paid",B[o][a][3],"IWM",U[a][3],f"-> {100*x[0]:+.0f}%",x[1],x[2])
