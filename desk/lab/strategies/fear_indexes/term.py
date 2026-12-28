"""Amendment 1 of desk/specs/fear_indexes_2026-12-28.md: does near-term volatility move real option prices away from the model, and do the
five rules survive once the model's price is corrected for it?

python3 term.py      the fit on real closes, then the design run with both prices, about 10 seconds
"""
import os, sys
import numpy as np, pandas as pd
import fear_indexes as R
B, F, M = R.B, R.F, R.B.M; E = M.E; S = os.path.join(R.HERE, ".."); X = F.X; NEAR = np.log(X.VIX9D / X.VIX)


def closes():
    """Real closes of out-of-the-money SPY calls, 8 to 20 sessions left, at least $0.10, with real and model vol."""
    L = []
    for d in ("exit_rule", "drop_call"):
        c = pd.read_csv(f"{S}/{d}/contracts.csv"); c = c[c.id.notna()]; c["type"] = c["type"] if "type" in c else "call"
        L.append(pd.read_csv(f"{S}/{d}/bars.csv.gz").query("interpolated == 0")[["id", "date", "close"]].merge(c[["id", "ticker", "expiry", "strike", "type"]], on="id"))
    b = pd.concat(L).drop_duplicates(["id", "date"]).query("ticker == 'SPY' and type == 'call' and close >= .1").copy()
    pos = {str(d): i for i, d in enumerate(B.IX)}; b["i"], b["e"] = b.date.map(pos), b.expiry.map(pos); b = b.dropna(subset=["i", "e"]); i = b.i.astype(int).to_numpy(); b["tau"] = b.e - b.i
    b["S"], b["vix"], b["rv"] = B.C[i], B.V[i], B.RV[i]; b["near"] = NEAR.reindex(B.IX).to_numpy()[i]; b = b[b.tau.between(8, 20) & (b.strike > b.S)].dropna(subset=["near", "vix", "rv"]).copy()
    s, k, tau = b.S.to_numpy(), b.strike.to_numpy(float), b.tau.to_numpy(float); T = tau * 1.45 / 365; fwd = s * np.exp((E.R - E.Q["SPY"]) * T)
    b["model"] = E.model_iv("SPY", s, k, tau, b.vix.to_numpy(), T_cal=T, rv20=b.rv.to_numpy())[0] * M.IVFIX["SPY", "C"]
    lo, hi = np.full(len(b), .01), np.full(len(b), 4.0); c = np.ones(len(b), bool)
    for _ in range(60):
        m = (lo + hi) / 2; up = E._black(fwd, k, m * np.sqrt(tau / 252), np.exp(-E.R * T), c) > b.close.to_numpy(); hi, lo = np.where(up, m, hi), np.where(up, lo, m)
    b["real"] = (lo + hi) / 2; return b


def fit(b):
    """log(real / model) = a + b x near, errors by expiry date."""
    y, x = np.log(b.real / b.model).to_numpy(), b.near.to_numpy(); A = np.c_[np.ones(len(x)), x]; inv = np.linalg.inv(A.T @ A); co = inv @ A.T @ y; u = y - A @ co
    g = pd.DataFrame(A * u[:, None]).groupby(b.expiry.to_numpy()).sum().to_numpy(); se = np.sqrt(np.diag(inv @ (g.T @ g) @ inv) * len(g) / (len(g) - 1)); return co, se, x.mean(), len(g)


def corrected(slope, mean):
    """batch1224.table with the model's vol times exp(slope x (near - mean)) on each day."""
    G = np.exp(slope * (NEAR.reindex(B.IX) - mean)).fillna(1).to_numpy(); TK, IX, O, H, L, C, V, RV, BETA, TAU = B.TK, B.IX, B.O, B.H, B.L, B.C, B.V, B.RV, B.BETA, B.TAU
    def price(S_, K, tau, v, rv, cp, g):
        T = np.asarray(tau) * 1.45 / 365; sig = E.model_iv(TK, S_, K, tau, v, T_cal=T, rv20=rv)[0] * M.IVFIX[TK, cp] * g
        return E._black(S_ * np.exp((E.R - E.Q[TK]) * T), K, sig * np.sqrt(np.asarray(tau) / 252), np.exp(-E.R * T), np.full(np.shape(sig), cp == "C"))
    def table(cp, hold, start, end, k=1.0):
        a = np.array([i for i in range(1, len(IX) - hold + 1) if start <= IX[i] <= end and IX[i + hold - 1] <= end]); s = 1 if cp == "C" else -1; full = lambda x: np.full(len(a), float(x))
        cost, mh, fee = M.COST * k, M.MINHALF * k, M.FEE * k; v0 = V[a - 1] * (O[a] / C[a - 1]) ** BETA; goal = M.RATIO[TK] * O[a]; lo, hi = full(1e-4), full(.6)
        for _ in range(45):
            m = (lo + hi) / 2; p = price(O[a], O[a] * np.exp(s * m), full(TAU), v0, RV[a - 1], cp, G[a - 1]); lo = np.where(p > goal, m, lo); hi = np.where(p > goal, hi, m)
        K = O[a] * np.exp(s * (lo + hi) / 2); paid = price(O[a], K, full(TAU), v0, RV[a - 1], cp, G[a - 1]) * (1 + cost); res, held, ext = full(np.nan), np.zeros(len(a), int), H if cp == "C" else L
        for j in range(hold):
            i = a + j; tc = 14 - j; vo = V[i - 1] * (O[i] / C[i - 1]) ** BETA; vx = V[i - 1] * (ext[i] / C[i - 1]) ** BETA
            pc = price(C[i], K, full(tc), V[i], RV[i], cp, G[i]); px = np.maximum(price(ext[i], K, full(tc + .27), vx, RV[i - 1], cp, G[i - 1]), pc)
            if j:
                po = price(O[i], K, full(tc + .54), vo, RV[i - 1], cp, G[i - 1]); g = np.isnan(res) & (po * (1 - cost) >= 1.5 * paid); res[g] = po[g] * (1 - cost) / paid[g] - 1; held[g] = j + 1; px = np.maximum(px, po)
            h = np.isnan(res) & (px >= 1.5 * paid * 1.01); res[h] = .5; held[h] = j + 1
        o = np.isnan(res); res[o] = np.maximum(np.minimum(pc[o] * (1 - cost), pc[o] - mh * paid[o]), 0) / paid[o] - 1; held[o] = hold
        return pd.DataFrame({"r": 55 * (res - 2 * fee), "held": held}, index=IX[a])
    return table


if __name__ == "__main__":
    pd.set_option("display.width", 220); keep = "idea n win mean t x15 base vs_base t_base opp t_opp first_fail verdict".split(); old = R.run()[0]
    b = closes(); co, se, mean, g = fit(b); print(f"real closes {len(b)}, expiry dates {g}, days {b.date.nunique()}, {b.date.min()} to {b.date.max()}\n   slope {co[1]:+.2f}, t {co[1] / se[1]:.1f}, average of log(VIX9D / VIX) {mean:+.3f}, real over model at the average {np.exp(co[0] + co[1] * mean):.3f}")
    q = b.assign(near5=pd.qcut(b.near, 5)); print(q.groupby("near5", observed=True).apply(lambda z: pd.Series({"closes": len(z), "real over model vol": np.exp(np.log(z.real / z.model).mean()), "real price over model price": (z.close / E._black(z.S * np.exp((E.R - E.Q["SPY"]) * z.tau * 1.45 / 365), z.strike, z.model * np.sqrt(z.tau / 252), np.exp(-E.R * z.tau * 1.45 / 365), np.ones(len(z), bool))).median()}), include_groups=False).round(3).to_string())
    f5 = [d for d in F.f5() if F.START <= d <= F.END]; print(f"on F5's {len(f5)} signal days log(VIX9D / VIX) is {NEAR.reindex(f5).mean():+.3f}, five sessions later {NEAR.reindex(B.IX).iloc[[B.POS[d] + 5 for d in f5]].mean():+.3f}: vol times {np.exp(co[1] * (NEAR.reindex(f5).mean() - mean)):.3f} at the buy")
    print("\nmodel price as it was\n" + old[keep].round(2).to_string(index=False)); keep_table = B.table
    for name, slope in (("corrected price", co[1]), ("made-up check: slope 0 has to give the first table again", 0.0)):
        B._T.clear(); B.table = corrected(slope, mean); new = R.run()[0]; print(f"\n{name}\n" + new[keep].round(2).to_string(index=False) if slope else f"\n{name}: {'same' if np.allclose(new['mean'], old['mean']) and np.allclose(new.t, old.t) else 'DIFFERENT'}")
    B.table = keep_table; B._T.clear()
