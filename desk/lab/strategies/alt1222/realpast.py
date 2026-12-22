"""What a 276/278-style IWM January call spread really cost in the last 8 Decembers (Robinhood daily closes), per $1 of width, and IWM implied vol vs VIX."""
import numpy as np
from math import log,sqrt,exp,erf
N=lambda x:.5*(1+erf(x/sqrt(2)))
def bs(S,K,T,s,r=0.0,q=0.0):
    d=(log(S/K)+(r-q+s*s/2)*T)/(s*sqrt(T)); return S*exp(-q*T)*N(d)-K*exp(-r*T)*N(d-s*sqrt(T))
def iv(p,S,K,T,r,q=0.0):
    a,b=.01,2.
    for _ in range(80):
        m=(a+b)/2
        if bs(S,K,T,m,r,q)>p: b=m
        else: a=m
    return m
# year, spot, vix, days, rate, (atmK, atm close), scaled (K1,K2,c1,c2), raw (K1,K2,c1,c2) or None, IWM at expiry
D=[(2018,131.93,30.4,23,.024,(132,4.19),(141,142,.86,.68),(137.5,138.5,1.76,1.46),147.33),
(2019,166.68,12.7,24,.016,(166.5,2.26),(171.5,172.5,.33,.20),None,169.07),
(2020,197.46,24.2,24,.001,(197.5,5.61),(209,210,1.14,.96),(206,207,1.87,1.60),210.75),
(2021,218.18,21.0,31,.001,(218,7.17),(229,231,2.40,1.88),(227,229,3.02,2.40),196.99),
(2022,172.92,21.5,31,.043,(173,5.13),(181,182,1.83,1.57),(180,181,2.12,1.83),185.04),
(2023,200.93,12.5,31,.054,(201,4.57),(207,209,2.28,1.77),(209,211,1.77,1.37),192.43),
(2024,223.39,14.3,24,.043,(223,5.26),(231,233,1.91,1.44),(233,235,1.44,1.08),225.46),
(2025,252.08,14.0,24,.036,(252,4.71),(260,262,1.54,1.10),(263,265,.93,.65),265.76)]
pay=lambda S,a,b:max(0,min(S-a,b-a))/(b-a)
sc=[];ra=[]
print("year  IV%  VIX  ratio | scaled strikes cost/$ paid | raw strikes cost/$ paid")
for y,S,v,d,r,(k,p),s,w,X in D:
    i=100*iv(p,S,k,d/365,r); c=(s[2]-s[3])/(s[1]-s[0]); g=pay(X,s[0],s[1]); sc.append((c,g))
    t=f"{y} {i:5.1f} {v:5.1f} {i/v:5.2f} | {s[0]}/{s[1]} {c:.3f} {g:.2f}"
    if w: c2=(w[2]-w[3])/(w[1]-w[0]); g2=pay(X,w[0],w[1]); ra.append((c2,g2)); t+=f" | {w[0]}/{w[1]} {c2:.3f} {g2:.2f}"
    else: t+=" | not found"
    print(t)
for n,a in (("scaled",sc),("raw",ra)):
    a=np.array(a); e=a[:,1]-a[:,0]; print(n,"n",len(a),"avg cost",a[:,0].mean().round(3),"avg paid",a[:,1].mean().round(3),"edge per $1",e.mean().round(3),"t",(e.mean()/(e.std(ddof=1)/sqrt(len(e)))).round(2))
i=iv(4.905,265.02,265,24/365,.036); print("today ATM IV %.1f vs VIX 17.83 ratio %.2f, 276/278 cost per $1 %.3f"%(100*i,100*i/17.83,.265/2))
for K,c in ((276,.835),(278,.57)): print("IV of",K,round(100*iv(c,265.02,K,24/365,.036),1))
