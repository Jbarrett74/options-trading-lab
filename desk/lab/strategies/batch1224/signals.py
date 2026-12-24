"""Signals for research batch 2026-12-24 (desk/specs/batch_2026-12-24.md). Dates and directions only, no trade results here.

Each function returns {signal session: +1 call or -1 put}. A signal uses data up to the close of its session, and the
trade enters at the next session's open. Run this file alone to count triggers in the design window.
"""
import gzip, json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.dirname(os.path.dirname(HERE)); REPO = os.path.dirname(os.path.dirname(LAB))
sys.path.insert(0, LAB)
import engine as E

day = lambda s: pd.Timestamp(s).date()
START, END = day("2005-01-03"), day("2017-12-29")
D = E._daily("SPY"); D = D[~D.index.duplicated()].sort_index(); IX = np.array(D.index)
C, V = D.close.astype(float), D.volume.astype(float); R = C.pct_change()


def _pick(up=None, dn=None):
    s = {}
    for m, x in ((up, 1), (dn, -1)):
        if m is not None: s.update({d: x for d in IX[np.asarray(m, bool)]})
    return s


def _pct(x, q):
    """Percentile of the 252 sessions before today (at least 126 of them), so today is never in its own yardstick."""
    return x.shift(1).rolling(252, min_periods=126).quantile(q)


def _spx():
    """S&P 500 index closes (official 4pm closes) from the saved pull of 2026-12-19. 2007-02-07 and 2015-10-12 are missing."""
    out = {}
    with gzip.open(os.path.join(REPO, "data", "archive", "robinhood", "2026-12-19.jsonl.gz"), "rt") as f:
        for line in f:
            j = json.loads(line)
            if j.get("tool") != "get_index_historicals": continue
            for x in json.loads(j["output"])["data"]["results"]:
                if x["symbol"] == "SPX": out.update({day(b["begins_at"][:10]): float(b["close_value"]) for b in x["bars"] if not b.get("interpolated")})
    return pd.Series(out).sort_index().reindex(D.index)


def _fund(t):
    d = E._daily(t); d = d[~d.index.duplicated()]
    if t == "IWM": d = d[d.index >= day("2005-06-10")]            # rows before the 2005 split are not usable
    return d.reindex(D.index)


def _cross():
    x = pd.read_csv(os.path.join(LAB, "data", "cross_asset", "cross_asset_daily_2010_2017.csv.gz")); x["date"] = pd.to_datetime(x.date).dt.date
    return x.pivot(index="date", columns="symbol", values="close").reindex(D.index)


def u1():  # round numbers: first S&P 500 close beyond a multiple of 50 that no close of the 10 sessions before was beyond
    b = np.floor(_spx() / 50); p = b.shift(1).rolling(10, min_periods=8); return _pick(b > p.max(), b < p.min())


def skew5():
    """5-session mean of daily realized skewness from 5-minute returns inside regular hours."""
    a, ix = E._intraday_arrays(); out = {}
    for d in IX:
        if not day("2003-06-01") <= d <= END or d not in ix: continue
        s, e = ix[d]; g = (a["m"][s:e] - 570) // 5; last = np.flatnonzero(np.r_[g[1:] != g[:-1], True])
        x = np.diff(np.log(np.r_[a["o"][s], a["c"][s:e][last]].astype(float))); v = (x ** 2).sum()
        if len(x) >= 30 and v > 0: out[d] = len(x) ** 0.5 * (x ** 3).sum() / v ** 1.5
    return pd.Series(out).reindex(D.index).rolling(5, min_periods=5).mean()


def u2():  # jump asymmetry against the drift: sharp drops inside a week that did not fall -> call, sharp jumps inside a week that did not rise -> put
    k, w = skew5(), _spx().pct_change(5); return _pick((k <= _pct(k, 0.20)) & (w >= 0), (k >= _pct(k, 0.80)) & (w <= 0))


def u3():  # everything moves together: 20-session correlation of QQQ and IWM daily returns in its top 20%
    k = _fund("QQQ").close.pct_change().rolling(20).corr(_fund("IWM").close.pct_change()); return _pick(k >= _pct(k, 0.80))


def u4():  # distribution days: 7 or more index drops of 0.2%+ on rising volume in 25 sessions, close within 3% of its 50-session high
    x = _spx(); n = ((x.pct_change() <= -0.002) & (V > V.shift(1))).astype(int).rolling(25).sum()
    return _pick(dn=(n >= 7) & (x >= 0.97 * x.rolling(50, min_periods=45).max()))


def u5():  # speculation gauge: QQQ dollar volume against SPY's, 5 sessions against the 60 before
    q = _fund("QQQ"); v = q.volume.where(q.volume >= 0.1 * q.volume.shift(1).rolling(20, min_periods=10).median())   # 4 broken volume rows
    x = np.log(v * q.close / (V * C)); b = x.shift(5).rolling(60, min_periods=50); z = (x.rolling(5, min_periods=4).mean() - b.mean()) / b.std()
    return _pick(z <= -1, z >= 1)


def u6():  # thin or thick market: index move per SPY dollar traded, 10 sessions against the 60 before
    a = _spx().pct_change().abs() / (V * C); k = a.rolling(10, min_periods=8).mean() / a.shift(10).rolling(60, min_periods=50).mean()
    return _pick(k >= _pct(k, 0.80), k <= _pct(k, 0.20))


def fair_gap():
    """10-session SPY return that 12 other funds do not explain, in standard deviations. Betas from the 120 sessions before those 10."""
    F, y = _cross().pct_change().values, R.values; z = np.full(len(IX), np.nan)
    for i in range(130, len(IX)):
        X, Y, Xe, Ye = F[i - 129:i - 9], y[i - 129:i - 9], F[i - 9:i + 1], y[i - 9:i + 1]
        if IX[i] > END or not np.isfinite(X).all() or not np.isfinite(Xe).all(): continue
        M = np.c_[np.ones(len(Y)), X]; b = np.linalg.lstsq(M, Y, rcond=None)[0]; s = (Y - M @ b).std(ddof=M.shape[1])
        z[i] = (Ye - np.c_[np.ones(10), Xe] @ b).sum() / (s * 10 ** 0.5)
    return pd.Series(z, D.index)


def u7():  # SPY out of line with the other markets by 1.25 standard deviations -> back towards them
    z = fair_gap(); return _pick(z <= -1.25, z >= 1.25)


def u8():  # nervous bonds, sleepy stocks: TLT 10-session volatility over SPY's in its top 20%
    k = _cross().TLT.pct_change().rolling(10).std() / R.rolling(10).std(); return _pick(dn=k >= _pct(k, 0.80))


def lookalike(n=20, near=50, ahead=5):
    """What the 50 most similar 20-session price paths since 1993 did over their next 5 sessions, minus what all earlier days did."""
    x = pd.read_csv(E.VIX_OLD_PATH, usecols=["date", "close"]); x.index = pd.to_datetime(x.date).dt.date; x = x.close.astype(float).sort_index(); x = x[x.index <= END]
    r = np.log(x).diff(); s = r.rolling(60).std().shift(n).values; lr, lx, N = r.values, np.log(x.values), len(x); P = np.full((N, n), np.nan)
    for i in range(n + 61, N): P[i] = np.cumsum(lr[i - n + 1:i + 1]) / (s[i] * n ** 0.5)
    nxt = np.full(N, np.nan); nxt[:-ahead] = (lx[ahead:] - lx[:-ahead]) / (s[:-ahead] * ahead ** 0.5); f = np.full(N, np.nan)
    for i in range(1000, N):
        if x.index[i] < day("2004-01-01"): continue
        j = np.arange(n + 61, i - ahead); k = np.argpartition(((P[j] - P[i]) ** 2).sum(axis=1), near)[:near]    # every path used ended, with its 5 sessions, before today
        f[i] = nxt[j[k]].mean() - nxt[j].mean()
    return pd.Series(f, x.index).reindex(D.index)


def u9():  # look-alike paths: forecast in its top 20% -> call, bottom 20% -> put
    f = lookalike(); return _pick(f >= _pct(f, 0.80), f <= _pct(f, 0.20))


IDEAS = {"U1": (u1, 5), "U2": (u2, 5), "U3": (u3, 12), "U4": (u4, 12), "U5": (u5, 12), "U6": (u6, 12), "U7": (u7, 5), "U8": (u8, 12), "U9": (u9, 5)}


def spaced(s, hold):
    """Signals left if every trade ran its full hold and only one is open at a time (a lower bound on the trade count)."""
    pos = {d: i for i, d in enumerate(IX)}; last, k = -1, 0
    for d in sorted(s):
        if pos[d] + 1 > last: k += 1; last = pos[d] + hold
    return k


if __name__ == "__main__":
    for k, (f, h) in IDEAS.items():
        s = {d: v for d, v in f().items() if START <= d <= END}; y = pd.Series([d.year for d in s]).value_counts().sort_index()
        print(k, "hold", h, "| signal days", len(s), "calls", sum(v > 0 for v in s.values()), "puts", sum(v < 0 for v in s.values()), "| one at a time, at least", spaced(s, h), "| first", min(s), "| by year", " ".join(f"{a % 100:02d}:{b}" for a, b in y.items()))
