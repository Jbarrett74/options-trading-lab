"""Second computation of batch 12/24, written from the spec and not from signals.py or batch1224.py.

python3 recheck.py              own signals, own trade simulator (prices through quant/formulas.py), own bookkeeping, compared with out/design.csv
python3 recheck.py lookahead    cuts every input of signals.py off at sampled dates: the signal on that date must not change
"""
import csv, datetime as dt, gzip, json, math, os, statistics as st, sys
import numpy as np, pandas as pd
from scipy.optimize import brentq
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, *[".."] * 4)); sys.path[:0] = [HERE, REPO]
from quant.formulas import bs_price
path = lambda *p: os.path.join(REPO, *p); day = dt.date.fromisoformat; A, B = day("2005-01-03"), day("2017-12-29")
HOLD = dict(U1=5, U2=5, U3=12, U4=12, U5=12, U6=12, U7=5, U8=12, U9=5)
load = lambda t: {day(r["date"]): r for r in csv.DictReader(open(path("desk", "lab", "data", f"{t}_daily.csv")))}
SPY, QQQ, IWM = load("spy"), load("qqq"), load("iwm"); DAYS = sorted(SPY); N = len(DAYS); POS = {d: i for i, d in enumerate(DAYS)}; WIN = [i for i in range(N) if A <= DAYS[i] <= B]


def yard(x, i, p):
    """Percentile p of the 252 sessions before i, if at least 126 of them are known."""
    v = sorted(z for z in x[max(0, i - 252):i] if z is not None)
    if len(v) < 126: return None
    k = (len(v) - 1) * p; j = int(k); return v[j] + (v[min(j + 1, len(v) - 1)] - v[j]) * (k - j)


def tails(x, low, high, ok=lambda i, side: True):
    o = {}
    for i in WIN:
        lo, hi = yard(x, i, .2), yard(x, i, .8)
        if x[i] is None or lo is None: continue
        if low and x[i] <= lo and ok(i, low): o[DAYS[i]] = low
        if high and x[i] >= hi and ok(i, high): o[DAYS[i]] = high
    return o


def signals():
    col = lambda D, k, since=day("1990-01-01"): [float(D[d][k]) if d in D and D[d][k] and d >= since else None for d in DAYS]
    ret = lambda x: [None] + [None if x[i] is None or x[i - 1] is None else x[i] / x[i - 1] - 1 for i in range(1, N)]
    C, V, O, idx = col(SPY, "close"), col(SPY, "volume"), {}, {}
    for line in gzip.open(path("data", "archive", "robinhood", "2026-12-19.jsonl.gz"), "rt"):
        j = json.loads(line)
        if j.get("tool") == "get_index_historicals":
            for x in json.loads(j["output"])["data"]["results"]:
                if x["symbol"] == "SPX": idx.update({day(b["begins_at"][:10]): float(b["close_value"]) for b in x["bars"] if not b.get("interpolated")})
    X = [idx.get(d) for d in DAYS]; rx, rs = ret(X), ret(C); o = {}
    for i in WIN:                                                                                   # U1
        p = [int(z // 50) for z in X[i - 10:i] if z is not None]
        if X[i] is None or len(p) < 8: continue
        b = int(X[i] // 50); o.update({DAYS[i]: 1} if b > max(p) else {DAYS[i]: -1} if b < min(p) else {})
    O["U1"] = o
    m = pd.read_csv(path("backtests", "spy_1min", "data", "candles_1m.csv.gz"), usecols=["timestamp", "open", "close"]); m = m[(m.timestamp >= "2003-06-01") & (m.timestamp < "2018")].drop_duplicates("timestamp").sort_values("timestamp")
    m["m"] = m.timestamp.str[11:13].astype(int) * 60 + m.timestamp.str[14:16].astype(int); m = m[(m.m >= 570) & (m.m < 960)]; sk = [None] * N
    for d, g in m.groupby(m.timestamp.str[:10]):                                                    # U2, from the raw minute file
        i, slot = POS.get(day(d)), {}
        if i is None: continue
        for a, c in zip(g.m.values, g.close.values): slot[(a - 570) // 5] = c
        p = [g.open.values[0]] + [slot[k] for k in sorted(slot)]; r = [math.log(b / a) for a, b in zip(p, p[1:])]; s2 = sum(z * z for z in r)
        if len(r) >= 30 and s2 > 0: sk[i] = math.sqrt(len(r)) * sum(z ** 3 for z in r) / s2 ** 1.5
    s5 = [None] * 4 + [None if None in sk[i - 4:i + 1] else sum(sk[i - 4:i + 1]) / 5 for i in range(4, N)]
    O["U2"] = tails(s5, 1, -1, lambda i, side: None not in (X[i], X[i - 5]) and side * (X[i] / X[i - 5] - 1) >= 0)
    q, w = ret(col(QQQ, "close")), ret(col(IWM, "close", day("2005-06-10"))); co = [None] * 20 + [None if None in q[i - 19:i + 1] + w[i - 19:i + 1] else float(np.corrcoef(q[i - 19:i + 1], w[i - 19:i + 1])[0, 1]) for i in range(20, N)]
    O["U3"] = tails(co, 0, 1)
    O["U4"] = {DAYS[i]: -1 for i in WIN if X[i] is not None and sum(rx[j] is not None and rx[j] <= -.002 and V[j] > V[j - 1] for j in range(i - 24, i + 1)) >= 7 and X[i] >= .97 * max(z for z in X[i - 49:i + 1] if z is not None)}
    qv, qc = col(QQQ, "volume"), col(QQQ, "close"); good = [qv[i] if i >= 10 and qv[i] >= .1 * st.median(qv[max(0, i - 20):i]) else None for i in range(N)]; lx = [math.log(good[i] * qc[i] / (V[i] * C[i])) if good[i] and V[i] else None for i in range(N)]; o = {}
    for i in WIN:                                                                                   # U5
        a, b = [z for z in lx[i - 4:i + 1] if z is not None], [z for z in lx[i - 64:i - 4] if z is not None]
        if len(a) < 4 or len(b) < 50: continue
        z = (st.mean(a) - st.mean(b)) / st.stdev(b); o.update({DAYS[i]: 1} if z <= -1 else {DAYS[i]: -1} if z >= 1 else {})
    O["U5"] = o
    am = [abs(rx[i]) / (V[i] * C[i]) if rx[i] is not None and V[i] else None for i in range(N)]; k6 = [None] * N
    for i in range(70, N):                                                                          # U6
        a, b = [z for z in am[i - 9:i + 1] if z is not None], [z for z in am[i - 69:i - 9] if z is not None]
        if len(a) >= 8 and len(b) >= 50: k6[i] = st.fmean(a) / st.fmean(b)
    O["U6"] = tails(k6, -1, 1); f = {}
    for r in csv.DictReader(gzip.open(path("desk", "lab", "data", "cross_asset", "cross_asset_daily_2010_2017.csv.gz"), "rt")): f.setdefault(r["symbol"], {})[POS[day(r["date"])]] = float(r["close"])
    names = sorted(f); i0, i1 = min(f["TLT"]), POS[B]; F = {i: [f[s][i] / f[s][i - 1] - 1 for s in names] for i in range(i0 + 1, i1 + 1)}; o = {}
    for i in range(i0 + 130, i1 + 1):                                                               # U7
        M = np.array([[1.0] + F[j] for j in range(i - 129, i - 9)]); y = np.array(rs[i - 129:i - 9]); b = np.linalg.solve(M.T @ M, M.T @ y); e = y - M @ b
        z = sum(rs[j] - b @ np.array([1.0] + F[j]) for j in range(i - 9, i + 1)) / (math.sqrt(((e - e.mean()) ** 2).sum() / (len(y) - 13)) * math.sqrt(10)); o.update({DAYS[i]: 1} if z <= -1.25 else {DAYS[i]: -1} if z >= 1.25 else {})
    O["U7"] = o; tl = names.index("TLT"); O["U8"] = tails([st.stdev(F[j][tl] for j in range(i - 9, i + 1)) / st.stdev(rs[i - 9:i + 1]) if i0 + 10 <= i <= i1 else None for i in range(N)], 0, -1)
    pr = sorted((day(r["date"]), float(r["close"])) for r in csv.DictReader(open(path("backtests", "vrp_study", "prices_spy_vix.csv"))) if r["date"] <= "2017-12-29"); lp = np.log([c for _, c in pr]); r = np.r_[np.nan, np.diff(lp)]; n = len(pr); fc = [None] * N
    vol = [np.nan if i < 80 else np.std(r[i - 79:i - 19], ddof=1) for i in range(n)]; P = np.array([np.full(20, np.nan) if i < 81 else (lp[i - 19:i + 1] - lp[i - 20]) / (vol[i] * math.sqrt(20)) for i in range(n)]); nx = np.array([(lp[i + 5] - lp[i]) / (vol[i] * math.sqrt(5)) if 81 <= i < n - 5 else np.nan for i in range(n)])
    for i in range(1000, n):                                                                        # U9
        if pr[i][0] >= day("2004-01-01") and pr[i][0] in POS: near = np.argsort(((P[81:i - 5] - P[i]) ** 2).sum(axis=1), kind="stable")[:50] + 81; fc[POS[pr[i][0]]] = float(nx[near].mean() - nx[81:i - 5].mean())
    O["U9"] = tails(fc, -1, 1); return O


PAR = json.load(open(path("desk", "lab", "data", "model_params.json"))); BETA = PAR["beta_vix"]
VIX = {day(r["date"]): float(r["vix"]) for r in csv.DictReader(open(path("backtests", "vrp_study", "prices_spy_vix.csv"))) if r["vix"]}
BAR = [(d, *(float(SPY[d][k]) for k in ("open", "high", "low", "close"))) for d in DAYS if d >= A and d in VIX]; AT = {b[0]: i for i, b in enumerate(BAR)}


def option(S, K, tau, vix, cp):
    x = math.log(tau / 21); atm = vix / 100 * PAR["level"]["SPY"] * math.exp(PAR["b_term"] * x + PAR["b_term_vix"] * x * math.log(vix / 20)); T = tau * 1.45 / 365; z = math.log(K / (S * math.exp((.04 - .012) * T))) / (atm * math.sqrt(tau / 252))
    s1 = PAR["s1"] + PAR["s1_term"] * x; s2 = PAR["s2_put"] if z < 0 else PAR["s2_call"]; turn = -s1 / (2 * s2) if s2 else math.inf
    if 0 < turn < z or z < turn < 0: z = turn
    sig = atm * min(max(1 + s1 * z + s2 * z * z, .4), 3) * {"C": 1.03, "P": 1.05}[cp]; return max(bs_price(S, K, T, .04, sig * math.sqrt(tau / 252 / T), "call" if cp == "C" else "put", .012), 0)


MEMO = {}
def trade(d, cp, hold, k):
    """Dollars on a $55 option bought at the open of d, and sessions held. Like the shared helper it stops at a strike 45% below spot."""
    if (d, cp, hold, k) in MEMO: return MEMO[d, cp, hold, k]
    i = AT[d]; S = BAR[i][1]; prev = lambda j: (VIX[BAR[j - 1][0]], BAR[j - 1][4]); v, c0 = prev(i); v *= (S / c0) ** BETA; sg = 1 if cp == "C" else -1; goal = .55 / 728.69 * S; f = lambda m: option(S, S * math.exp(sg * m), 14.54, v, cp) - goal
    m = .6 if f(.6) > 0 else brentq(f, 1e-4, .6, xtol=1e-12); K = S * math.exp(sg * m); cost, fee = .025 * k, .08 * k; paid = (goal + max(f(.6), 0)) * (1 + cost); out = None
    for j in range(hold):
        d1, o, h, l, c = BAR[i + j]; v, c0 = prev(i + j); best = h if cp == "C" else l; close = option(c, K, 14 - j, VIX[d1], cp); top = max(close, option(best, K, 14.27 - j, v * (best / c0) ** BETA, cp))
        if j:
            op = option(o, K, 14.54 - j, v * (o / c0) ** BETA, cp); top = max(top, op)
            if op * (1 - cost) >= 1.5 * paid: out = 55 * (op * (1 - cost) / paid - 1) - fee, j + 1; break
        if top >= 1.515 * paid: out = 27.5 - fee, j + 1; break
    out = out or (55 * (max(min(close * (1 - cost), close - .005 / .55 * k * paid), 0) / paid - 1) - fee, hold); MEMO[d, cp, hold, k] = out; return out


def compare():
    fits = lambda i, h: i >= 1 and i + h - 1 < len(BAR) and BAR[i + h - 1][0] <= B; base = {}; tt = lambda x: st.mean(x) / (st.stdev(x) / math.sqrt(len(x)))
    for h in (5, 12):
        for cp in "CP":
            y = {}; [y.setdefault(BAR[i][0].year, []).append(trade(BAR[i][0], cp, h, 1.0)[0]) for i in range(len(BAR)) if fits(i, h)]; base.update({(h, cp, a): st.mean(b) for a, b in y.items()})
    ref = {r["idea"]: r for r in csv.DictReader(open(os.path.join(HERE, "out", "design.csv")))}; worst = 0; import signals as S
    for k, sig in signals().items():
        first = {d: v for d, v in S.IDEAS[k][0]().items() if A <= d <= B}; h, busy, T = HOLD[k], -1, []
        for d in sorted(sig):
            i = AT[d] + 1
            if i <= busy or not fits(i, h): continue
            e, cp = BAR[i][0], "C" if sig[d] > 0 else "P"; r, held = trade(e, cp, h, 1.0); busy = i + held - 1; T.append((r, trade(e, cp, h, 1.5)[0], base[h, cp, e.year], trade(e, "CP"[cp == "C"], h, 1.0)[0]))
        r, r15, b, o = zip(*T); me = dict(n=len(r), win=sum(x > 0 for x in r) / len(r), mean=st.mean(r), t=tt(r), x15=st.mean(r15), base=st.mean(b), t_base=tt([x - y for x, y in zip(r, b)]), opp=st.mean(o), t_opp=tt([(x - y) / 2 for x, y in zip(r, o)]))
        gap = max(abs(v - float(ref[k][m])) for m, v in me.items()); worst = max(worst, gap); print(k, "signal days that differ", sum(first.get(d, 0) != sig.get(d, 0) for d in set(first) | set(sig)), {m: round(v, 2) for m, v in me.items()}, "largest gap", round(gap, 5))
    print("largest gap to out/design.csv", round(worst, 5)); assert worst < 1e-3


def lookahead(seed=24):
    import signals as S; full = {k: f() for k, (f, _) in S.IDEAS.items()}; D = S.D; rng = np.random.default_rng(seed); days = [d for d in S.IX if day("2006-06-01") <= d <= B]; fired = [d for k in full for d in rng.choice([x for x in full[k] if x >= days[0] and x <= B], 2, replace=False)]; bad = hits = 0
    for d in list(rng.choice(days, 14, replace=False)) + fired:
        S.D = D[D.index <= d]; S.C, S.V = S.D.close.astype(float), S.D.volume.astype(float); S.R, S.IX, S.END = S.C.pct_change(), np.array(S.D.index), d
        for k, (f, _) in S.IDEAS.items(): x = full[k].get(d, 0); hits += x != 0; bad += f().get(d, 0) != x
    print("dates", 14 + len(fired), "checks", 9 * (14 + len(fired)), "with a signal", hits, "changed by later data", bad); assert not bad


if __name__ == "__main__": lookahead() if "lookahead" in sys.argv[1:] else compare()
