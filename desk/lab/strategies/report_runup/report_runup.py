"""Test 2 of desk/specs/closest_kinds_2026-12-27.md: does a stock rise ahead of its own report, beyond other stocks?
    python3 report_runup.py <all_stocks_5yr.csv> <filings.csv> <constituents.csv>
filings.csv (symbol,cik,accepted_utc) comes from filings.py, constituents.csv is the public S&P 500 list with GICS sectors."""
import math, os, sys
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.dirname(os.path.dirname(HERE))
HURDLE = 0.25


def table(path):
    p = pd.read_csv(path, usecols=["date", "close", "volume", "Name"]); return p.pivot(index="date", columns="Name", values="close"), p.pivot(index="date", columns="Name", values="volume")


class Data:
    def __init__(s, close, vol, filings, sectors):
        cal = pd.read_csv(f"{LAB}/data/spy_daily.csv")["date"].astype(str).str[:10].drop_duplicates().sort_values().to_numpy(); lo = np.searchsorted(cal, close.index[0]); s.cal = cal[lo:]
        close = close.reindex(s.cal[:np.searchsorted(s.cal, close.index[-1], "right")]); vol = vol.reindex(close.index); s.N = len(close); s.sym = list(close.columns); at = {x: i for i, x in enumerate(s.sym)}
        s.C = close.to_numpy(float); s.R = np.full_like(s.C, np.nan); s.R[1:] = s.C[1:] / s.C[:-1] - 1; s.V = pd.DataFrame(s.R).rolling(60).std().to_numpy(); vv = vol.to_numpy(float)
        s.med = pd.DataFrame(vv).rolling(20).median().shift(1).to_numpy(); s.rel = vv / s.med
        f = pd.read_csv(filings); f = f[f.symbol.isin(at)]; t = pd.to_datetime(f.accepted_utc, utc=True, format="ISO8601").dt.tz_convert(ZoneInfo("America/New_York")); f = f.assign(day=t.dt.strftime("%Y-%m-%d"), late=(t.dt.hour >= 16)).sort_values(["symbol", "accepted_utc"])
        i = np.searchsorted(s.cal, f.day); on = (i < len(s.cal)) & (s.cal[np.minimum(i, len(s.cal) - 1)] == f.day.to_numpy()); f["T0"] = np.where(on & ~f.late.to_numpy(), i, np.where(on, i + 1, i)); f["L"] = i - 1; f = f[(f.day >= s.cal[0]) & (f.T0 < len(s.cal))]
        keep, last = [], {}
        for q in f.itertuples():
            ok = q.T0 - last.get(q.symbol, -99) >= 15; keep.append(ok)
            if ok: last[q.symbol] = q.T0
        f = f[keep].assign(j=lambda d: d.symbol.map(at)); g = f[f["T0"] < s.N]; g = g.assign(rel=s.rel[g["T0"], g.j]); m = g.groupby("symbol").rel.median(); s.dropped = sorted(m[~(m >= 1.15)].index); s.volx = g.rel.median()
        s.f = f[f.symbol.isin(m[m >= 1.15].index)].reset_index(drop=True); s.known = np.zeros(len(s.sym), bool); s.known[s.f.j.unique()] = True
        s.busy = np.zeros((len(s.cal) + 1, len(s.sym)), int)                      # running count of T0 days per stock
        for q in s.f.itertuples(): s.busy[q.T0 + 1:, q.j] += 1
        mk = np.nanmean(s.R, axis=1); s.move = np.full(s.R.shape, np.nan); s.move[1:] = (s.R[1:] - mk[1:, None]) / s.V[:-1]
        s.prev = s.f.groupby("symbol")["T0"].shift(1).to_numpy(); sec = pd.read_csv(sectors).set_index("Symbol")["GICS Sector"].to_dict(); s.sec = np.array([sec.get(x, "") for x in s.sym])

    def excess(s, j, b, L):
        """Stock minus the average quiet stock from the close of b to the close of L, in normal daily moves, and in %."""
        if b < 60 or L >= s.N: return None
        r = s.C[L] / s.C[b] - 1; a, z = max(b - 2, 0), min(L + 10, len(s.cal) - 1); q = s.known & np.isfinite(r) & (s.busy[z + 1] - s.busy[a] == 0); q[j] = False
        if q.sum() < 20 or not np.isfinite(r[j]) or not s.V[b, j] > 0: return None
        x = r[j] - r[q].mean(); return x / s.V[b, j], 100 * x


def tstat(x, c):
    x, c = np.asarray(x, float), np.asarray(c); n = len(x)
    if n < 3: return float("nan")
    g = pd.Series(x - x.mean()).groupby(c).sum().to_numpy(); return x.mean() / math.sqrt(len(g) / (len(g) - 1) * (g ** 2).sum() / n ** 2)


def signals(D, first="0000", skip=lambda sym, day: False):
    """One row per report and rule that fires: rule, sign, excess."""
    out = []; F = D.f; T = F.T0.to_numpy(); J = F.j.to_numpy(); week = [pd.Timestamp(d).strftime("%G-%V") for d in D.cal]; by = {}
    for k, (t, j) in enumerate(zip(T, J)): by.setdefault(D.sec[j], []).append((t, j))
    for v in by.values(): v.sort()
    for k, q in enumerate(F.itertuples()):
        L, j = q.L, q.j
        if L < 0 or L >= D.N or D.cal[L] < first or skip(q.symbol, D.cal[L]): continue
        late = bool(D.rel[L, j] >= 2 and abs(D.R[L, j]) >= 2 * D.V[L - 1, j]); a, b = L - 10, L - 5; ea, eb = D.excess(j, a, L), D.excess(j, b, L); w = week[L]
        add = lambda rule, sg, e: e and out.append((rule, q.symbol, D.cal[L], w, late, sg * e[0], sg * e[1]))
        add("R1", 1, ea); add("R2", 1, eb); add("P1", 1, D.excess(j, a - 30, L - 30)); add("P2", 1, D.excess(j, b - 30, L - 30))
        if np.isfinite(D.prev[k]):
            m = D.move[int(D.prev[k]), j]
            if m >= 2: add("R3", 1, ea)
            if m <= -2: add("R4", -1, ea)
        if b >= 252:
            y = D.C[b] / D.C[b - 252] - 1; ok = np.isfinite(y)
            if ok[j] and y[j] >= np.quantile(y[ok], 0.9): add("R5", 1, eb)
        if D.sec[j] and b >= 0:
            p = [D.move[t, i] for t, i in by[D.sec[j]] if b - 9 <= t <= b and i != j]; p = [x for x in p if np.isfinite(x)]
            if len(p) >= 5 and abs(np.mean(p)) >= 0.5: add("R6", 1 if np.mean(p) > 0 else -1, eb)
    return pd.DataFrame(out, columns=["rule", "symbol", "L", "week", "late", "x", "pct"])


NAME = dict(R1="all reports, 10 sessions, call", R2="all reports, 5 sessions, call", R3="last report jumped, 10, call", R4="last report dropped, 10, put", R5="top 10% of the year, 5, call", R6="follow the sector's first reports, 5", P1="check: R1 moved 30 sessions earlier", P2="check: R2 moved 30 sessions earlier")


def report(S, bar):
    for r in NAME:
        g = S[S.rule == r]
        if not len(g): print(f"{r} {NAME[r]:38s} none"); continue
        h = g[~g.late]; t, t2 = tstat(g.x, g.week), tstat(h.x, h.week); v = "" if r[0] == "P" else ("PASS" if g.x.mean() >= HURDLE and t >= bar and t2 >= 2 else "fail")
        print(f"{r} {NAME[r]:38s} n {len(g):5d} weeks {g.week.nunique():3d} | excess {g.x.mean():+.3f} of a normal day ({g.pct.mean():+.2f}%) t {t:+.2f} | ahead {100*(g.x>0).mean():.0f}% | without late-looking {h.x.mean():+.3f} t {t2:+.2f} (n {len(h)}) {v}")


if __name__ == "__main__":
    c, v = table(sys.argv[1]); D = Data(c, v, sys.argv[2], sys.argv[3]); have = pd.read_csv(sys.argv[2]).symbol.unique()
    print("stocks in the price file", c.shape[1], "| with filings", len(set(have) & set(c.columns)), "| dropped by the volume check", len(D.dropped), " ".join(D.dropped), "| used", int(D.known.sum()))
    z = D.f[D.f["T0"] < D.N]; z = z[z["T0"] > 61]; a = np.abs(D.R[z["T0"], z.j] / D.V[z["T0"] - 1, z.j]); b = np.abs(D.R[61:] / D.V[60:-1])
    print(f"reports {len(z)} | volume on the report session {D.volx:.2f} times normal | move on it {np.nanmean(a):.2f} normal days, ordinary session {np.nanmean(b):.2f}, ratio {np.nanmean(a)/np.nanmean(b):.2f}")
    S = signals(D); S.to_csv(sys.argv[4], index=False) if len(sys.argv) > 4 else None; report(S, 3.0)
