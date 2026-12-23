"""Odds of buying one SPY call or put at 10:00 ET and selling at +50%, else at 3:45pm. An odds lookup, not a strategy test.

python3 morning_odds.py [stake]     stake in dollars, default 250, spent on as many whole contracts as fit

Days: 2015 to 2026-12-11 with the prior evening's VIX between 15 and 20. Entry prices come from a pricing model whose
volatility is c x VIX per session: c = 0.71 matches SPY's real 12/22/2026 closing quotes, c = 0.80 is the dearer check.
"Thu" is the half day 12/24/2026: 0.54 of a normal session is left after today (overnight share from gamma_late).
"""
import math, os, sys
import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gamma_late"))
import data as D
import fit_short as FS

W_ON, FEE, M0, M1 = 0.46, 0.04, 30, 375
STAKE = float(sys.argv[1]) if len(sys.argv) > 1 else 250.0


def bs(S, K, sd, call):
    d = (np.log(S / K) + sd * sd / 2) / sd
    c = S * norm.cdf(d) - K * norm.cdf(d - sd)
    return c if call else c - S + K


z = D.load(); days = z["days"]
vix = pd.Series({str(k): v for k, v in FS.E._vix_series().items()}).reindex(days).shift(1).values
pc = pd.read_csv(D.DAILY).set_index("date").close.shift(1).reindex(days).values
ent = D.at_open(z, M0)
ok = (days >= "2015") & (days < "2026-12-12") & (vix >= 15) & (vix <= 20) & ~np.isnan(ent) & ~np.isnan(pc)
ok &= np.isfinite(z["c"][:, M0:M1]).mean(1) > 0.15          # leaves out days with too few bars
ix = np.where(ok)[0]; V = vix[ix] / 100; s0 = ent[ix]; sc = 728.70 / s0; up = s0 > pc[ix]
C = pd.DataFrame(z["c"][ix]).ffill(axis=1).values; H = np.fmax(z["h"][ix], C); L = np.fmin(z["l"][ix], C)
rng = np.arange(M0 + 1, M1); left = lambda m: (1 - W_ON) * (390 - m) / 390


def one(call, otm, nx, c):
    """Entry cost and exit value per share in today's prices, and whether +50% was reached."""
    K = s0 * (1 + (otm if call else -otm)); h = (0.015 if nx and not otm else 0.01 if not otm else 0.0075) / sc
    sd = lambda m: V * c * np.sqrt((left(m) + nx) / 252)
    paid = np.ceil((bs(s0, K, sd(M0), call) + h) * sc * 100) / 100
    val = np.stack([(bs((H if call else L)[:, m], K, sd(m), call) - h) * sc for m in rng], 1)
    hit = (val >= 1.5 * paid[:, None]).any(1)
    end = np.maximum(bs(C[:, M1 - 1], K, sd(M1), call) - h, 0) * sc
    return paid, np.where(hit, 1.5 * paid, end), hit


def spend(cash, paid, got):
    n = np.floor(cash / (paid * 100 + FEE))
    return cash - n * (paid * 100 + FEE) + n * np.maximum(got * 100 - FEE, 0)


R = np.random.default_rng(11)
print(f"{len(ix)} days, stake ${STAKE:.0f}. below = the stake has shrunk by more than 40%")
for nx, en in ((0.0, "today"), (0.54, "Thu  ")):
    for otm in (0, 0.005):
        for call in (1, 0):
            for c in (0.71, 0.80):
                paid, got, hit = one(call, otm, nx, c); after = spend(STAKE, paid, got); r = got / paid - 1
                cash = np.full(30000, STAKE)
                for j in R.integers(0, len(ix), (5, 30000)):
                    cash = spend(cash, paid[j], got[j])
                g = up if call else ~up
                print(f"expires {en} {'0.5% out' if otm else 'at money'} {'call' if call else 'put '} vol {c:.2f} | price {np.median(paid):.2f} | "
                      f"+50% {100*hit.mean():.0f}% | average {100*r.mean():+.1f}% (+/-{100*r.std()/len(r)**.5:.1f}), with the morning move "
                      f"{100*r[g].mean():+.1f}%, against {100*r[~g].mean():+.1f}% | stake average {after.mean()-STAKE:+.0f}, below "
                      f"{100*(after < .6*STAKE).mean():.0f}% after one, {100*(cash < .6*STAKE).mean():.0f}% after five, ahead after five {100*(cash > STAKE).mean():.0f}%")
