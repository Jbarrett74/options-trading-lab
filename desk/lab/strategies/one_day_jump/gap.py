# Are the two passes real? The rule that leaves out each quarter's wildest day looks at the held day itself, which for a gap is cheating.
import re; src=open('jump.py').read(); exec(src[:src.index("print(C.shape")])
def line(nm,x,base,per):
    d=x.mean(axis=1); e=d-base.mean(axis=1); a,b=stat(d[per]),stat(e[per]); return f"{a[0]:4} days {a[1]:+5.1f}% t{a[2]:+5.1f}, over every name {b[1]:+5.1f}% t{b[2]:+5.1f}, won {100*(x[per]>0).sum().sum()/max(1,x[per].notna().sum().sum()):.0f}% of {int(x[per].notna().sum().sum())}"
for nm,lo,hi,cp in (('gap down, buy call',-.75,-99,1),('gap down .75 to 2.5, buy call',-.75,-2.5,1),('gap up, buy put',.75,99,-1),('gap up .75 to 2.5, buy put',.75,2.5,-1)):
    sg=(gap<=lo)&(gap>hi) if cp>0 else (gap>=lo)&(gap<hi); x=PN[(cp,1)].where(sg)
    print(nm,'| nothing left out'); print('   design ',line(nm,x,PN[(cp,1)],des)); print('   holdout',line(nm,x,PN[(cp,1)],hol))
# stock's own gap against the market's gap that morning
mg=gap['SPY'] if 'SPY' in gap else gap.median(axis=1); own=gap.sub(gap.median(axis=1),axis=0)
for nm,cond,cp in (('stock gaps down, market does not (own gap -0.75, median within 0.3)',(own<=-.75)&(own>-2.5),1),('stock gaps up, market does not',(own>=.75)&(own<2.5),-1)):
    c=cond.where(gap.median(axis=1).abs()<.3,False).astype(bool); x=PN[(cp,1)].where(c); print(nm); print('   design ',line(nm,x,PN[(cp,1)],des)); print('   holdout',line(nm,x,PN[(cp,1)],hol))
# how much of the move back happens, in stock terms
f=np.log(C.shift(-1)/O.shift(-1))/sd
for nm,sg in (('gap down .75 to 2.5',(gap<=-.75)&(gap>-2.5)),('gap up .75 to 2.5',(gap>=.75)&(gap<2.5))):
    d=f.where(sg).mean(axis=1); print(nm,'open to close move, in daily standard deviations: design %+.3f t%+.1f, holdout %+.3f t%+.1f'%(stat(d[des])[1],stat(d[des])[2],stat(d[hol])[1],stat(d[hol])[2]))
