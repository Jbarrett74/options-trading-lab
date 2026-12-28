"""Does a stock keep going after a strong report, and does the grade of the GitHub skill earnings-trade-analyzer say which ones?
Plan: desk/specs/after_report_2026-12-27.md (family after_report).

    python3 after_report.py design PRICES.csv FILINGS.csv.gz [--counts]     --counts prints the checks and how often each rule fires, no result of a rule
    python3 after_report.py later  PRICES.pkl FILINGS.csv.gz                2018-03 on, only for a rule that passed design

The score is the skill's own code (skills/earnings-trade-analyzer/scripts), fed with bars up to the close of T0.
T0 is the first session that closes after the results filing was accepted, as in report_runup.py.
"""
import argparse, math, os, sys
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *[".."] * 4))
sys.path.insert(0, os.path.join(ROOT, "skills", "earnings-trade-analyzer", "scripts"))
from calculators.gap_size_calculator import calculate_gap                                   # noqa: E402
from calculators.ma50_calculator import calculate_ma50_position                             # noqa: E402
from calculators.ma200_calculator import calculate_ma200_position                           # noqa: E402
from calculators.pre_earnings_trend_calculator import calculate_pre_earnings_trend          # noqa: E402
from calculators.volume_trend_calculator import calculate_volume_trend                      # noqa: E402
from scorer import calculate_composite_score                                                # noqa: E402

FUNDS = set("ARKK ASHR EEM EWC EWT EWZ FXI GDX IAU IWM KWEB MAGS MTUM QQQ QTUM SLV SPCX SPY TLT XLB XLE XLF XLP XLU".split())
# Wrong prices in the public file, found for stock_pick.py: two single cells at half the price and two whole rows.
WRONG = [("LNT", "2016-05-19", ["close"]), ("CHD", "2014-05-19", ["open"]), ("NWL", "2017-09-14", None), ("MRO", "2017-09-14", None)]
RULES = {"A1": ("grade C or better, gap up", 1, 10), "A2": ("grade B or better, gap up", 1, 10), "A3": ("grade B or better, gap up", 1, 15),
         "A4": ("report day +2 or more", 1, 10), "A5": ("report day +2 or more", 1, 15),
         "A6": ("report day -2 or less", -1, 10), "A7": ("report day -2 or less", -1, 15)}
HURDLE, BAR, ENOUGH = 0.25, 3.0, 100


def load(path):
    """Open, close, volume as date by stock tables."""
    if path.endswith(".pkl"):
        t = {k: x for k, x in pd.read_pickle(path).items() if k not in FUNDS}
        return [pd.DataFrame({k: x[c] for k, x in t.items()}).sort_index().astype(float) for c in ("o", "c", "v")]
    p = pd.read_csv(path); T = {c: p.pivot(index="date", columns="Name", values=c).astype(float) for c in ("open", "close", "volume")}
    for name, day, cells in WRONG:
        for c in cells or T: T[c].loc[day, name] = np.nan
    return [T[c] for c in ("open", "close", "volume")]


class Data:
    def __init__(s, O, C, V, filings):
        s.cal, s.sym = np.array(C.index.astype(str).str[:10]), list(C.columns); at = {x: i for i, x in enumerate(s.sym)}
        s.O, s.C, s.V = O.to_numpy(float), C.to_numpy(float), V.to_numpy(float); s.N = len(s.C)
        s.R = np.full_like(s.C, np.nan); s.R[1:] = s.C[1:] / s.C[:-1] - 1; s.sd = pd.DataFrame(s.R).rolling(60).std().to_numpy()
        s.rel = s.V / pd.DataFrame(s.V).rolling(20).median().shift(1).to_numpy(); mk = np.nanmean(s.R, axis=1)
        s.move = np.full(s.R.shape, np.nan); s.move[1:] = (s.R[1:] - mk[1:, None]) / s.sd[:-1]
        f = pd.read_csv(filings); f = f[f.symbol.isin(at)].copy(); t = pd.to_datetime(f.accepted_utc, utc=True, format="ISO8601").dt.tz_convert(ZoneInfo("America/New_York"))
        f["day"], f["after"] = t.dt.strftime("%Y-%m-%d"), t.dt.hour >= 16; f = f.sort_values(["symbol", "accepted_utc"]); f = f[(f.day >= s.cal[0]) & (f.day <= s.cal[-1])]
        i = np.searchsorted(s.cal, f.day); same = s.cal[np.minimum(i, s.N - 1)] == f.day.to_numpy(); f["T0"] = np.where(same & f.after.to_numpy(), i + 1, i)
        rows, last = [], {}
        for sym, T in zip(f.symbol, f["T0"]):
            if T - last.get(sym, -99) < 15: continue
            last[sym] = T; rows.append((sym, at[sym], int(T)))
        s.f = [r for r in rows if r[2] < s.N]

    def score(s, j, T, last=None):
        """The skill's grade at the close of session T. None when any bar it reads is missing."""
        a = T - 249
        if a < 0 or not np.isfinite(s.C[T - 199:T + 1, j]).all() or not np.isfinite(s.V[T - 59:T + 1, j]).all() or not np.isfinite(s.O[T, j]): return None
        b = [dict(date=s.cal[i], open=float(s.O[i, j]), close=float(s.C[i, j]), volume=float(s.V[i, j])) for i in range(T, a - 1, -1)]; d = s.cal[T]
        g = calculate_gap(b, d, "bmo"); r = calculate_composite_score(g["score"], calculate_pre_earnings_trend(b, d, "bmo")["score"], calculate_volume_trend(b, d)["score"], calculate_ma200_position(b)["score"], calculate_ma50_position(b)["score"])
        return g["gap_pct"], r["composite_score"], r["grade"]

    def excess(s, j, T, h, shift=0, at_close=False):
        """Bought at the open after T (or at the close of T), sold at the close h sessions after T: stock minus the average stock, in normal daily moves and in %."""
        b, e = T + shift, T + shift + h; v = s.sd[T - 1, j]
        if e >= s.N or not v > 0: return None
        r = s.C[e] / (s.C[b] if at_close else s.O[b + 1]) - 1; ok = np.isfinite(r); ok[j] = False
        if not np.isfinite(r[j]) or ok.sum() < 50: return None
        x = r[j] - r[ok].mean(); return x / v, 100 * x


def fires(score, move):
    up, s = score is not None and score[0] > 0, score[1] if score else 0
    return {"A1": up and s >= 55, "A2": up and s >= 70, "A3": up and s >= 70, "A4": move >= 2, "A5": move >= 2, "A6": move <= -2, "A7": move <= -2}


def tstat(x, c):
    x, c = np.asarray(x, float), np.asarray(c)
    if len(x) < 3: return float("nan")
    g = pd.Series(x - x.mean()).groupby(c).sum().to_numpy(); return x.mean() / math.sqrt(len(g) / (len(g) - 1) * (g ** 2).sum() / len(x) ** 2)


def table(D, first="0000", last="9999"):
    out = []
    for sym, j, T in D.f:
        if not first <= D.cal[T] <= last or T < 61 or not np.isfinite(D.move[T, j]): continue
        s = D.score(j, T); late = bool(D.rel[T - 1, j] >= 2 and abs(D.R[T - 1, j]) >= 2 * D.sd[T - 2, j]); row = dict(symbol=sym, day=D.cal[T], month=D.cal[T][:7], late=late, move=D.move[T, j], gap=s and s[0], score=s and s[1], grade=(s and s[2]) or "")
        for h in (10, 15):
            for k, kw in ((f"x{h}", {}), (f"c{h}", dict(at_close=True)), (f"p{h}", dict(shift=30))):
                e = D.excess(j, T, h, **kw); row[k], row[k + "_pct"] = e or (np.nan, np.nan)
        row.update(fires(s, D.move[T, j])); out.append(row)
    return pd.DataFrame(out)


def report(S, counts=False, rules=RULES):
    print(f"reports {len(S)}, stocks {S.symbol.nunique()}, {S.day.min()} to {S.day.max()}; grades " + ", ".join(f"{g or 'none'} {n}" for g, n in S.grade.value_counts().sort_index().items()))
    for r in rules:
        name, sg, h = RULES[r]; g = S[S[r].astype(bool)]
        if counts: print(f"{r} {name}, {h} sessions: {len(g)} reports, {g.symbol.nunique()} stocks, {g.month.nunique()} months, looks late {int(g.late.sum())}"); continue
        g = g[np.isfinite(g[f"x{h}"])]; x = sg * g[f"x{h}"]; k = g[~g.late]; y = sg * k[f"x{h}"]; mid = sorted(g.day)[len(g) // 2] if len(g) else ""
        t, t2 = tstat(x, g.month), tstat(y, k.month); halves = x[g.day < mid].mean(), x[g.day >= mid].mean()
        ok = len(g) >= ENOUGH and x.mean() >= HURDLE and t >= BAR and t2 >= 2 and min(halves) > 0
        c = sg * g[f"c{h}"]; p = sg * g[f"p{h}"].dropna()
        print(f"{r} {name}, {'call' if sg > 0 else 'put'}, {h} | n {len(g)} | {x.mean():+.3f} of a normal day ({sg * g[f'x{h}_pct'].mean():+.2f}%) t {t:+.2f} | ahead {100 * (x > 0).mean():.0f}% | halves {halves[0]:+.2f} {halves[1]:+.2f} | "
              f"without late-looking {y.mean():+.3f} t {t2:+.2f} | bought at the close {c.mean():+.3f} | 30 sessions later {p.mean():+.3f} t {tstat(p, g.month[p.index]):+.2f} | " + ("PASS" if ok else "too few" if len(g) < ENOUGH else "fail"))


def checks(tables, filings, S):
    """The cut check and the cheating version of the plan. Prints no result of a real rule."""
    cols = ["symbol", "day", "late", "move", "gap", "score", "grade"]
    for cut in ("2014-12-31", "2015-12-31", "2016-12-30"):
        a = table(Data(*[t[t.index.astype(str).str[:10] <= cut] for t in tables], filings))[cols].reset_index(drop=True); b = S[S.day <= cut][cols].reset_index(drop=True)
        try: pd.testing.assert_frame_equal(a, b, check_dtype=False); print(f"cut {cut}: {len(a)} reports the same with and without the later data")
        except AssertionError as e: print(f"cut {cut}: DIFFERENT, {len(a)} against {len(b)} reports. {str(e)[:200]}")
    x = S["x10"].dropna(); g = x[x >= x.median()]; print(f"cheating version: {g.mean():+.2f}, t {tstat(g, S.month[g.index]):+.1f}")


def extra(S):
    """For information: the average by grade among gaps up, and the rank correlation of the score."""
    u = S[(S.gap > 0) & np.isfinite(S["x10"])]
    for k in ("x10", "x15"):
        u2 = u[np.isfinite(u[k])]; print(k, "by grade: " + ", ".join(f"{g} {x[k].mean():+.2f} (n {len(x)}, t {tstat(x[k], x.month):+.1f})" for g, x in u2.groupby("grade")), f"| rank correlation of score and result {u2.score.rank().corr(u2[k].rank()):+.3f}")


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("part", choices=("design", "later")); ap.add_argument("prices"); ap.add_argument("filings"); ap.add_argument("--counts", action="store_true"); ap.add_argument("--out"); ap.add_argument("--rules", nargs="*", default=list(RULES))
    a = ap.parse_args(argv); T = load(a.prices); D = Data(*T, a.filings); S = table(D, *(("0000", "9999") if a.part == "design" else ("2018-03-01", "9999")))
    if a.part == "design": checks(T, a.filings, S)
    report(S, a.counts, a.rules)
    if not a.counts: extra(S)
    if a.out: S.to_csv(a.out, index=False)
    return D, S


if __name__ == "__main__":
    main()
