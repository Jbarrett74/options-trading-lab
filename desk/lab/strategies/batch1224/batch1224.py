"""Research batch 2026-12-24 (desk/specs/batch_2026-12-24.md): nine new signals on one SPY call or put at a time.

python3 batch1224.py check      machinery checks only
python3 batch1224.py            the same checks, then the design stage of every idea
table, tab, trades and t are copied unchanged from batch1223.py. Read-only research: nothing here talks to a broker.
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(1, os.path.join(LAB, "strategies", "exit_rule"))
import signals as S
import model as M

TK = "SPY"; TAU = 14.54                                    # sessions left at the entry open: 14 closes later plus the trading day itself
DAT = M.data(TK); IX = np.array(DAT.index); POS = {d: i for i, d in enumerate(IX)}
O, H, L, C, V, RV = (DAT[c].values.astype(float) for c in ("open", "high", "low", "close", "vix", "rv"))
BETA = M.E.params()["beta_vix"]


def table(cp, hold, start, end, k=1.0):
    """Every session in [start, end] as an entry at its open: % result with the +50% sale, and sessions held."""
    a = np.array([i for i in range(1, len(IX) - hold + 1) if start <= IX[i] <= end and IX[i + hold - 1] <= end])
    s = 1 if cp == "C" else -1; cost, mh, fee = M.COST * k, M.MINHALF * k, M.FEE * k; full = lambda x: np.full(len(a), float(x))
    v0 = V[a - 1] * (O[a] / C[a - 1]) ** BETA; goal = M.RATIO[TK] * O[a]; lo, hi = full(1e-4), full(0.6)
    for _ in range(45):
        m = (lo + hi) / 2; p = M.price(TK, O[a], O[a] * np.exp(s * m), full(TAU), v0, RV[a - 1], cp); lo = np.where(p > goal, m, lo); hi = np.where(p > goal, hi, m)
    K = O[a] * np.exp(s * (lo + hi) / 2); paid = M.price(TK, O[a], K, full(TAU), v0, RV[a - 1], cp) * (1 + cost)
    res, held, ext = full(np.nan), np.zeros(len(a), int), H if cp == "C" else L
    for j in range(hold):
        i = a + j; tc = 14 - j; vo = V[i - 1] * (O[i] / C[i - 1]) ** BETA; vx = V[i - 1] * (ext[i] / C[i - 1]) ** BETA
        pc = M.price(TK, C[i], K, full(tc), V[i], RV[i], cp); px = np.maximum(M.price(TK, ext[i], K, full(tc + 0.27), vx, RV[i - 1], cp), pc)
        if j:
            po = M.price(TK, O[i], K, full(tc + 0.54), vo, RV[i - 1], cp); g = np.isnan(res) & (po * (1 - cost) >= 1.5 * paid)
            res[g] = po[g] * (1 - cost) / paid[g] - 1; held[g] = j + 1; px = np.maximum(px, po)
        h = np.isnan(res) & (px >= 1.5 * paid * 1.01); res[h] = 0.5; held[h] = j + 1
    o = np.isnan(res); res[o] = np.maximum(np.minimum(pc[o] * (1 - cost), pc[o] - mh * paid[o]), 0) / paid[o] - 1; held[o] = hold
    return pd.DataFrame({"r": 55 * (res - 2 * fee), "held": held}, index=IX[a])


_T = {}
def tab(cp, hold, start, end, k=1.0):
    key = (cp, hold, start, end, k)
    if key not in _T: _T[key] = table(*key)
    return _T[key]


def trades(sig, hold, start, end):
    """One trade at a time. A signal on session t enters at the open of t+1."""
    T = {(cp, k): tab(cp, hold, start, end, k) for cp in "CP" for k in (1.0, 1.5)}; free, out = 0, []
    base = {cp: T[cp, 1.0].r.groupby([d.year for d in T[cp, 1.0].index]).mean() for cp in "CP"}
    for d in sorted(sig):
        if d not in POS or POS[d] + 1 >= len(IX): continue
        i = POS[d] + 1; e = IX[i]; cp, op = ("C", "P") if sig[d] > 0 else ("P", "C")
        if i < free or e not in T[cp, 1.0].index: continue
        x = T[cp, 1.0].loc[e]; free = i + int(x.held)      # a new trade may open the session after this one closed
        out.append(dict(signal=d, entry=e, cp=cp, r=x.r, held=int(x.held), r15=T[cp, 1.5].loc[e].r, opp=T[op, 1.0].loc[e].r, base=base[cp][e.year]))
    return pd.DataFrame(out)


def t(x): x = np.asarray(x, float); return x.mean() / (x.std(ddof=1) / len(x) ** 0.5)


def judge(name, tr):
    """All numbers, and the first gate that fails in the order fixed in the spec."""
    r = dict(idea=name, n=len(tr), calls=int((tr.cp == "C").sum()), win=(tr.r > 0).mean(), mean=tr.r.mean(), t=t(tr.r), x15=tr.r15.mean(), base=tr.base.mean(), vs_base=(tr.r - tr.base).mean(),
             t_base=t(tr.r - tr.base), opp=tr.opp.mean(), t_opp=t((tr.r - tr.opp) / 2))
    gates = [("trades under 30", r["n"] < 30), ("average not above zero", not r["mean"] > 0), ("not above zero at x1.5 costs", not r["x15"] > 0), ("t under 3", not r["t"] >= 3),
             ("random days", not r["t_base"] >= 2), ("random direction", not r["t_opp"] >= 2)]
    r["first_fail"] = next((g for g, bad in gates if bad), ""); r["verdict"] = "fail" if r["first_fail"] else "PASS design"; return r


def checks(A, B):
    f5 = pd.Series(C, IX).shift(-5) / pd.Series(C, IX) - 1; cheat = {d: 1 if v >= .01 else -1 for d, v in f5.items() if A <= d <= B and abs(v) >= .01}
    r = judge("cheating signal", trades(cheat, 5, A, B)); print(f"check 1: cheating signal n {r['n']} mean {r['mean']:+.2f} t {r['t']:.1f}"); assert r["t"] > 10
    o, c = tab("C", 12, A, B).r.mean(), 0.55 * M.run(TK, "C", str(A), str(B)).T50.mean(); print(f"check 2: every-session calls, open entry {o:+.2f}, close entry {c:+.2f}"); assert abs(o - c) < 3
    print("every session:", ", ".join(f"{cp}{h} {tab(cp, h, A, B).r.mean():+.2f} ({(tab(cp, h, A, B).r > 0).mean():.0%} won)" for h in (5, 12) for cp in "CP"))


if __name__ == "__main__":
    A, B = S.START, S.END; checks(A, B)
    if "check" in sys.argv[1:]: sys.exit()
    rows, tr = [], []
    for k, (f, h) in S.IDEAS.items():
        x = trades({d: v for d, v in f().items() if A <= d <= B}, h, A, B); x.insert(0, "idea", k); rows.append(judge(k, x)); tr.append(x)
    res = pd.DataFrame(rows); print(res.round(2).to_string(index=False)); os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    res.round(4).to_csv(os.path.join(HERE, "out", "design.csv"), index=False); pd.concat(tr).round(4).to_csv(os.path.join(HERE, "out", "design_trades.csv"), index=False)
