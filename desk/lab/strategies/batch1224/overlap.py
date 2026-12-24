"""Near-repeat check for a new batch: do its signals fire like an earlier test? Dates and directions only, no trade results.

python3 overlap.py. Every signal is a daily position (+1 call side, -1 put side, 0 none), 2005 to 2017. For each new idea it
prints the correlation with the earlier SPY signals (rebuilt here from their specs) and with the other new ideas.
Q1 and Q2 of 12/23 need gamma_late/cache/DIX.csv, which is not in git. Without it they are left out and the script says so.
"""
import importlib.util, os
import numpy as np, pandas as pd
import signals as S
E, D, C, V, R, IX = S.E, S.D, S.C, S.V, S.R, S.IX; O, H, L = (D[k].astype(float) for k in ("open", "high", "low")); vix = E._vix_series().reindex(D.index)
Q, W, X = S._fund("QQQ"), S._fund("IWM"), S._cross(); chg = lambda s, n: s / s.shift(n) - 1; sma = lambda n: C.rolling(n).mean()
rv = R.rolling(20).std() * 252 ** .5 * 100; rv10 = np.log(C).diff().rolling(10).std() * 252 ** .5 * 100


def pos(up=None, dn=None):
    p = pd.Series(0.0, D.index)
    for m, x in ((up, 1), (dn, -1)):
        if m is not None: p[np.asarray(m, bool)] = x
    return p


def from_dict(s): return pd.Series(s, dtype=float).reindex(D.index).fillna(0.0)


def old():
    m, sd = sma(20), C.rolling(20).std(); g = chg(W.close, 20) - chg(C, 20); z = (g - g.rolling(250).mean()) / g.rolling(250).std(); dv = vix.diff() > 0
    x = sma(50) > sma(200); cross = (x & ~x.shift(1, fill_value=False)).astype(float).rolling(5).max() == 1; rng = H - L; hi, lo = C.rolling(20).max(), C.rolling(20).min(); in_, on = C / O - 1, O / C.shift(1) - 1
    o = {"H1 -1% day": pos(R <= -.01), "H1 VIX 1.2x": pos(vix >= 1.2 * vix.shift(1).rolling(10).mean()), "I1 VIX +5": pos(vix >= vix.rolling(20).mean() + 5), "I2 gap-down reversal": pos((O < .99 * C.shift(1)) & (C > O)),
         "I5 VIX over 30": pos(vix > 30), "I7 QQQ leads": pos(chg(Q.close, 5) - chg(C, 5) > .02), "I8 IWM stretch": pos(z < -2, z > 2), "I9 three down days": pos((R < 0) & (R.shift(1) < 0) & (R.shift(2) < 0) & dv & dv.shift(1, fill_value=False) & dv.shift(2, fill_value=False)),
         "J3 52-week high": pos(C >= C.rolling(252).max()), "J4 3% over SMA20": pos(dn=C > 1.03 * m), "J5 golden cross": pos(cross), "J6 NR7 uptrend": pos((rng <= rng.rolling(7).min()) & (C > sma(50))), "K1 +2% day": pos(R >= .02),
         "L1 VIX crush": pos(chg(vix, 1) <= -.15), "L2 rich premium": pos(vix - rv10 >= 8), "L3 low VIX": pos(dn=vix <= vix.rolling(252).quantile(.1)), "L4 20-day low": pos((C <= lo) & (C > sma(200))), "M1 close at low": pos((C - L) / (H - L) <= .1),
         "M2 VIX up, SPY up": pos(dn=(R > 0) & (chg(vix, 1) >= .02)), "M3 Nov-Apr": pos([d.month in (11, 12, 1, 2, 3, 4) for d in IX]), "M4 sold by day, bought overnight": pos(dn=(in_.rolling(20).sum() <= -.015) & (on.rolling(20).sum() >= .015)),
         "M5 narrow leadership": pos(dn=(C >= hi) & (W.close <= .99 * W.close.rolling(20).max())), "M6 high-volume up day": pos((V >= 1.5 * V.shift(1).rolling(50).mean()) & (R > 0) & (C > O)), "M7 failed breakout": pos(dn=(H > H.shift(1).rolling(20).max()) & (R < 0)),
         "M8 calm streak": pos((R.abs() >= .01).astype(int).rolling(30).sum() == 0), "P2 credit": pos(dn=(chg(X.HYG, 10) <= -.005) & (chg(C, 10) >= .005)), "P3 rate shock": pos(dn=chg(X.TLT, 10) <= -.03), "P4 utilities": pos(dn=chg(X.XLU, 20) - chg(C, 20) >= .04),
         "P5 dollar": pos(dn=chg(X.UUP, 10) >= .02), "P6 oil": pos(dn=chg(X.USO, 10) >= .08), "P7 emerging markets": pos(chg(X.EEM, 20) - chg(C, 20) >= .03), "P8 no shelter": pos(dn=(R <= -.003) & (chg(X.TLT, 1) <= -.003)),
         "SMA20 trend": pos(C > m, C < m), "SMA50 trend": pos(C > sma(50), C < sma(50)), "SMA200 trend": pos(C > sma(200), C < sma(200)), "VIX low or high": pos(vix < 13.62, vix > 19.06), "VIX less realized": pos(vix - rv < 2.48, vix - rv > 5.06),
         "5-day move, followed": pos(chg(C, 5) > .015, chg(C, 5) < -.015)}
    sp = importlib.util.spec_from_file_location("s1223", os.path.join(os.path.dirname(S.HERE), "batch1223", "signals.py")); y = importlib.util.module_from_spec(sp); sp.loader.exec_module(y)
    for k, (f, _) in y.IDEAS.items():
        try: o[k + " (12/23)"] = from_dict(f())
        except FileNotFoundError as e: print("left out, file not in this checkout:", k, os.path.basename(str(e.filename)))
    return pd.DataFrame(o)


if __name__ == "__main__":
    keep = (IX >= S.START) & (IX <= S.END); A = old()[keep]; N = pd.DataFrame({k: from_dict(f()) for k, (f, _) in S.IDEAS.items()})[keep]
    for k in N:
        w = N.index >= N.index[N[k] != 0][0]; c = A[w].corrwith(N.loc[w, k]); c = c.reindex(c.abs().sort_values(ascending=False).index); d = N[w].drop(columns=k).corrwith(N.loc[w, k]); d = d.reindex(d.abs().sort_values(ascending=False).index)
        print(k, "| earlier tests:", ", ".join(f"{a} {b:+.2f}" for a, b in c.head(5).items()), "| in this batch:", ", ".join(f"{a} {b:+.2f}" for a, b in d.head(2).items()))
