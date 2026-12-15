"""Shared backtest engine for SPY / QQQ / IWM option spreads (verticals and iron condors, 0 to 45 days).

Option prices are MODELED (no historical option quotes exist here). The model is Black-Scholes with an
implied-vol surface driven by VIX, fitted to real Robinhood quotes (see calibration.md, calibrate.py and
data/model_params.json). Every result built on this engine should quote the pricing error in calibration.md.

Read-only research code. Nothing here talks to a broker.

Conventions
-----------
* Prices are per share (multiply by 100 for one contract). P&L returned by the simulators is in dollars for
  ONE spread (one contract per leg), fees included.
* Times are US/Eastern wall clock. `when` arguments are naive datetimes in ET, or (date, "HH:MM").
* A leg is (qty, strike, cp): qty +1 = long one contract, -1 = short one contract; cp is "C" or "P".
* Conservative fills: buy at the modeled ask, sell at the modeled bid, plus FEE ($0.04) per contract per leg
  each way. Expiring legs settle at intrinsic on the expiry-day close with no exit fee.
* cost_mult scales the modeled half bid/ask width AND the fees (1.0 = calibrated, 1.5 = PREREG robustness).

Constants and choices
---------------------
* r = 4.0% flat (all years; see known biases), q: SPY 1.2%, QQQ 0.6%, IWM 1.2% (continuous yields).
* Variance clock: trading-session time. tau_days = (1 - w_on) * fraction of today's 390-minute session still to
  run, plus one unit per later session up to and including expiry. Each later session includes the overnight
  (and weekend) gap before it; w_on is the fitted overnight share of a session's variance. sigma is annualised
  on 252 sessions. Discounting uses calendar time.
* VIX input without look-ahead: vix_est = VIX close of the PREVIOUS session * (S_now / S_prev_close) ** beta,
  beta fitted on daily data (model_params.json). vix(date) returns the actual close for reference only.

Data API
--------
load_days(ticker, entry_time="10:07") -> pandas.DataFrame indexed by date (datetime.date), one row per session
    (daily files: data/{spy,qqq,iwm}_daily.csv; SPY close = FMP close through 2026-11-20, see calibration.md):
    open, high, low, close, prev_close, entry (price at entry_time), vix_prev (VIX close of the previous
    session), vix_close (same day, look-ahead, reference only), has_intraday (bool), bar_minutes (1 or 5,
    0 = daily only), event (comma list of FOMC/CPI/JOBS on that date, "" if none).
    SPY: entry = open of the first intraday bar starting at or after entry_time (1-minute bars 2000-01-03 to
    2026-04-09, Robinhood 5-minute bars 2026-04-10 to 2026-12-11, so after 2026-04-09 the entry is
    quantised to 5 minutes). QQQ / IWM: DAILY DATA ONLY. entry = the daily open, no intraday path.
intraday(date, ticker="SPY") -> DataFrame (minute_of_day ET, o, h, l, c) for one SPY session (None otherwise).
spot_at(ticker, date, hhmm) -> price at that clock time (SPY intraday; QQQ/IWM: open if before 12:00 else close).
vix(date) -> VIX close on date, or None ("not found").
vix_est(date, spot, ticker="SPY") -> no-look-ahead VIX estimate described above.
events(date) -> list like ["FOMC"]; events_between(d1, d2) -> list of (date, name), inclusive.
trading_days(start, end) -> list of session dates (historical sessions from data, future ones from weekday
    calendar minus listed NYSE holidays).
expiry_listed(ticker, entry_date, expiry) -> (bool, note). APPROXIMATE listing rules, see function doc.

Pricing API
-----------
bs_price(S, K, T, r, q, sigma, cp)                       plain European Black-Scholes, calendar T in years.
tau_days(when, expiry)                                    trading-session time to expiry (see above).
tau_parts(when, expiry) -> (frac, n_after); tau_from_parts(frac, n_after)
model_iv(ticker, S, K, tau, vix, T_cal=None, d=None, rv20=None)  surface vol (annualised, 252 basis).
set_iv_model("v1"|"v2")                                   choose the IV surface (default "v1"; see below).
rv20_prev(ticker, d)                                      trailing 20-session realized vol known before session d.

IV model switch (engine v2, 2026-12-14)
---------------------------------------
The module default is "v1" (VIX * level surface, data/model_params.json), so every earlier result reproduces
bit for bit. set_iv_model("v2") switches model_iv to data/model_params_v2.json (fitted by
realopt/fit_v2.py on real expired-option closes, expiries 2018-2021): log sigma_atm = a_tk + b_tk*ln(VIX/100)
+ c_tk*ln(rv20) + d*x + e*x*ln(VIX/20), x = ln(tau/21), with v1's smile form on top. In v2 mode model_iv needs
the date of the moment (d=...) to look up rv20 from closes up to the PREVIOUS session (no look-ahead), or an
explicit rv20=... value; without either it raises. Half widths, w_on, beta_vix and the VIX estimate are v1's in
both modes. See realopt/V2_METHOD.md.
half_width(ticker, mid, z, tau)                           modeled half bid/ask width (per share).
price_leg(ticker, S, K, cp, when, expiry, vix=None, cost_mult=1.0) -> dict(mid, bid, ask, iv, half, z, tau)
price_spread(ticker, S, legs, when, expiry, vix=None, cost_mult=1.0)
    -> dict(mid, entry, exit, width, legs=[price_leg dicts])
       mid   = net debit at mids (negative = credit),
       entry = conservative net cost to OPEN (ask for longs, bid for shorts; negative = credit received),
       exit  = conservative net proceeds to CLOSE (bid for longs, ask for shorts).
settle_value(legs, S_T) -> intrinsic net value at expiry per share.

Simulation API
--------------
simulate_spread(ticker, legs, entry_date, expiry, entry_time="10:07", tp=None, sl=None, exit_date=None,
                exit_time="15:55", trigger="conservative", cost_mult=1.0, fee=FEE, check_every=1,
                days=None) -> dict
    tp / sl: P&L per share that triggers a close (tp=0.40 closes at +$40 per spread, sl=0.30 at -$30), measured
    on the conservative close value (trigger="mid" uses mids instead); the fill is always conservative.
    SPY: checked on every intraday bar close (every `check_every` bars) from entry to exit, with modeled prices
    at that minute and vix_est on that bar. QQQ/IWM: checked on each daily close only (no intraday path);
    a time exit happens at the close of exit_date (or the previous close if exit_time is before 12:00).
    exit_date: None = hold to expiry and settle at the expiry close; an int n = n sessions after entry; or a date.
    exit_time is the clock time of that time exit (ignored when holding to expiry).
    Returns entry/exit details, pnl (dollars per spread incl. fees), max_loss, max_profit, reason
    ("tp", "sl", "time", "expiry"), and the mark path minimum/maximum.
simulate_vertical(ticker, entry_date, expiry, long_k, short_k, cp, **kw)  one long + one short leg.
simulate_condor(ticker, entry_date, expiry, put_long, put_short, call_short, call_long, **kw)  short iron condor.
pick_strike(ticker, S, expiry, when, cp, target, by="delta"|"pct"|"points", vix=None) -> nearest listed-style
    strike (integer grid) to a delta / percent / point distance.

Example
-------
    import engine as E
    days = E.load_days("SPY", "10:07")
    r = E.simulate_vertical("SPY", date(2019, 3, 4), date(2019, 3, 8), 270, 269, "P", tp=0.40, sl=0.25)
    r["pnl"], r["reason"]
"""
from __future__ import annotations

import gzip
import json
import math
import os
from datetime import date, datetime, timedelta
from functools import lru_cache

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(HERE, "data")
CACHE = os.path.join(DATA, "cache")
MIN1_PATH = os.path.join(REPO, "backtests", "spy_1min", "data", "candles_1m.csv.gz")
VIX_OLD_PATH = os.path.join(REPO, "backtests", "vrp_study", "prices_spy_vix.csv")
VIX_RH_PATH = os.path.join(DATA, "vix_daily_rh.csv")
EVENTS_PATH = os.path.join(REPO, "data", "reference", "events_calendar.json")
PARAMS_PATH = os.path.join(DATA, "model_params.json")
PARAMS_V2_PATH = os.path.join(DATA, "model_params_v2.json")

R = 0.04
Q = {"SPY": 0.012, "QQQ": 0.006, "IWM": 0.012}
FEE = 0.04
SESSION_MIN = 390
OPEN_MIN, CLOSE_MIN = 570, 960  # 9:30 and 16:00 ET in minutes after midnight
TICKERS = ("SPY", "QQQ", "IWM")

# NYSE full-day holidays after the last data date, for counting sessions to future expiries.
FUTURE_HOLIDAYS = {date(2026, 12, 25), date(2027, 1, 1), date(2027, 1, 18), date(2027, 2, 15)}

# Fallback parameters used only if data/model_params.json is missing (run calibrate.py to create it).
DEFAULT_PARAMS = {
    "beta_vix": -5.0,
    "level": {"SPY": 0.85, "QQQ": 1.15, "IWM": 1.25},
    "b_term": 0.0, "b_term_vix": 0.0,
    "s1": -0.12, "s2_put": 0.02, "s2_call": 0.02, "s1_term": 0.0,
    "hw": {t: {"h0": 0.006, "h1": 0.006, "h2": 0.0, "h3": 0.0} for t in ("SPY", "QQQ", "IWM")},
}
_OVERRIDE = None


# --------------------------------------------------------------------------------------------- parameters
@lru_cache(maxsize=1)
def params() -> dict:
    if _OVERRIDE is not None:
        return _OVERRIDE
    if os.path.exists(PARAMS_PATH):
        with open(PARAMS_PATH) as f:
            return json.load(f)
    return DEFAULT_PARAMS


def reload_params():
    params.cache_clear()
    params_v2.cache_clear()


def set_params(p):
    """Use parameter dict p instead of model_params.json (None restores the file). Used by calibrate.py."""
    global _OVERRIDE
    _OVERRIDE = p
    params.cache_clear()


# ---- IV model switch (engine v2). Default "v1" keeps every existing result unchanged. ----
IV_MODEL = "v1"
# Tickers where v2 beat v1 in the one-time 2022+ check (realopt/check_2022plus.txt, 2026-12-15).
# "adopted" mode uses v2 for these and v1 for the rest.
V2_ADOPTED = ("IWM",)
_OVERRIDE_V2 = None
RV_WINDOW = 20
RV_FLOOR = 0.02  # rv20 is floored at 2% annualised before the log (guard against flat stale closes)


def set_iv_model(m):
    """Select the IV surface used by model_iv: "v1" (default) or "v2" (data/model_params_v2.json)."""
    global IV_MODEL
    if m not in ("v1", "v2", "adopted"):
        raise ValueError("iv model must be 'v1', 'v2' or 'adopted'")
    IV_MODEL = m


@lru_cache(maxsize=1)
def params_v2() -> dict:
    if _OVERRIDE_V2 is not None:
        return _OVERRIDE_V2
    if not os.path.exists(PARAMS_V2_PATH):
        raise FileNotFoundError("model_params_v2.json not found; run realopt/fit_v2.py")
    with open(PARAMS_V2_PATH) as f:
        return json.load(f)


def set_params_v2(p):
    """Use dict p instead of model_params_v2.json (None restores the file). Used by fit_v2.py and tests."""
    global _OVERRIDE_V2
    _OVERRIDE_V2 = p
    params_v2.cache_clear()


# --------------------------------------------------------------------------------------------- calendar
@lru_cache(maxsize=1)
def _sessions() -> tuple:
    d = pd.read_csv(os.path.join(DATA, "spy_daily.csv"), usecols=["date"])
    return tuple(date.fromisoformat(x) for x in d.date)


@lru_cache(maxsize=1)
def _session_index() -> dict:
    return {d: i for i, d in enumerate(_sessions())}


def trading_days(start: date, end: date) -> list:
    """Sessions in [start, end]. Historical from SPY daily data, future from weekdays minus FUTURE_HOLIDAYS."""
    s = _sessions()
    out = [d for d in s if start <= d <= end]
    d = max(start, s[-1] + timedelta(days=1))
    while d <= end:
        if d.weekday() < 5 and d not in FUTURE_HOLIDAYS:
            out.append(d)
        d += timedelta(days=1)
    return out


@lru_cache(maxsize=4096)
def _sessions_after(d: date, expiry: date) -> int:
    """Number of sessions strictly after d up to and including expiry."""
    if expiry <= d:
        return 0
    return len(trading_days(d + timedelta(days=1), expiry))


def _as_dt(when) -> datetime:
    if isinstance(when, datetime):
        return when
    if isinstance(when, tuple):
        d, hhmm = when
        h, m = map(int, hhmm.split(":"))
        return datetime(d.year, d.month, d.day, h, m)
    if isinstance(when, date):
        return datetime(when.year, when.month, when.day, 16, 0)
    raise TypeError("when must be datetime, (date, 'HH:MM') or date")


def tau_parts(when, expiry: date):
    """(frac, n_after): fraction of today's 390-minute session still to run (0 if not a session day or after
    the close) and the number of later sessions up to and including expiry."""
    w = _as_dt(when)
    if w.date() > expiry:
        return 0.0, 0
    m = w.hour * 60 + w.minute
    frac = min(max((CLOSE_MIN - m) / SESSION_MIN, 0.0), 1.0)
    if w.date() not in _session_index() and w.date() <= _sessions()[-1]:
        frac = 0.0
    return frac, _sessions_after(w.date(), expiry)


def tau_from_parts(frac, n_after, w_on=None):
    """Session units: (1 - w_on) * frac + n_after, floor 1 minute. w_on = overnight share of one session's
    variance (fitted), so the remaining part of today carries only the intraday share."""
    if w_on is None:
        w_on = params().get("w_on", 0.0)
    return np.maximum((1.0 - w_on) * np.asarray(frac) + np.asarray(n_after), 1.0 / SESSION_MIN)


def tau_days(when, expiry: date) -> float:
    """Trading-session time from `when` (ET) to the 16:00 close of `expiry` (see tau_from_parts)."""
    w = _as_dt(when)
    if w.date() > expiry:
        return 0.0
    return float(tau_from_parts(*tau_parts(w, expiry)))


def cal_years(when, expiry: date) -> float:
    w = _as_dt(when)
    end = datetime(expiry.year, expiry.month, expiry.day, 16, 0)
    return max((end - w).total_seconds() / (365.0 * 86400), 1e-6)


# --------------------------------------------------------------------------------------------- data
def _daily_path(ticker):
    return os.path.join(DATA, f"{ticker.lower()}_daily.csv")


@lru_cache(maxsize=4)
def _daily(ticker: str) -> pd.DataFrame:
    d = pd.read_csv(_daily_path(ticker))
    d["date"] = [date.fromisoformat(x) for x in d.date]
    d = d.set_index("date").sort_index()
    d["prev_close"] = d.close.shift(1)
    return d


@lru_cache(maxsize=1)
def _vix_series() -> pd.Series:
    old = pd.read_csv(VIX_OLD_PATH, usecols=["date", "vix"])
    old = old[old.date <= "2026-11-20"]
    new = pd.read_csv(VIX_RH_PATH, usecols=["date", "close"]).rename(columns={"close": "vix"})
    new = new[new.date > "2026-11-20"]
    v = pd.concat([old, new])
    v["date"] = [date.fromisoformat(x) for x in v.date]
    return v.set_index("date").vix.sort_index()


def vix(d: date):
    """VIX close on d, or None when not found."""
    s = _vix_series()
    return float(s[d]) if d in s.index else None


def vix_prev(d: date):
    """VIX close of the last session before d (no look-ahead), or None."""
    s = _vix_series()
    i = s.index.searchsorted(d) - 1
    return float(s.iloc[i]) if i >= 0 else None


def vix_est(d: date, spot: float, ticker: str = "SPY"):
    """No-look-ahead VIX estimate at a moment on session d: previous VIX close scaled by the SPY move since the
    previous SPY close. For QQQ/IWM the ticker's own move is used as the proxy."""
    v0 = vix_prev(d)
    daily = _daily(ticker)
    if v0 is None or d not in daily.index or pd.isna(daily.loc[d, "prev_close"]):
        return v0
    return v0 * (spot / daily.loc[d, "prev_close"]) ** params()["beta_vix"]


@lru_cache(maxsize=4)
def _rv20_series(ticker: str) -> pd.Series:
    """rv20 at each session's close: sample sd (ddof=1) of the last 20 close-to-close log returns ending at
    that close (21 closes), times sqrt(252). NaN until 20 returns exist."""
    c = _daily(ticker).close.astype(float)
    r = np.log(c).diff()
    return r.rolling(RV_WINDOW, min_periods=RV_WINDOW).std(ddof=1) * np.sqrt(252.0)


def rv20_close(ticker: str, d: date):
    """rv20 using closes up to and including session d (known at d's 16:00 close). None if not found."""
    s = _rv20_series(ticker)
    if d not in s.index or pd.isna(s[d]):
        return None
    return float(s[d])


def rv20_prev(ticker: str, d):
    """rv20 known at any moment on session d: closes up to the last session BEFORE d (no look-ahead; today's
    move so far is not used). d may be a date or a sequence of dates (returns a float array). NaN if not found."""
    s = _rv20_series(ticker)
    idx = s.index
    if isinstance(d, date):
        i = idx.searchsorted(d) - 1
        return float(s.iloc[i]) if i >= 0 else float("nan")
    ds = list(d)
    pos = np.array([idx.searchsorted(x) - 1 for x in ds], dtype=int)
    vals = s.values.astype(float)
    return np.where(pos >= 0, vals[np.maximum(pos, 0)], np.nan)


@lru_cache(maxsize=1)
def _events() -> dict:
    with open(EVENTS_PATH) as f:
        raw = json.load(f)
    out = {}
    for key, name in (("fomc", "FOMC"), ("cpi", "CPI"), ("jobs", "JOBS")):
        for x in raw.get(key, []):
            out.setdefault(date.fromisoformat(x), []).append(name)
    return out


def events(d: date) -> list:
    """Events on d (FOMC decision, CPI, jobs report). Calendar covers 2022 onward only; earlier dates return []
    because the data is not found, not because there was no event."""
    return list(_events().get(d, []))


def events_between(d1: date, d2: date) -> list:
    return sorted((d, n) for d, ns in _events().items() if d1 <= d <= d2 for n in ns)


EVENTS_START = date(2022, 1, 1)


# ---- SPY intraday (1-minute 2000-01-03..2026-04-09, then Robinhood 5-minute) -------------------------------
def _build_intraday_cache(path):
    """Parse the 1-minute file and the Robinhood 5-minute file into one ET regular-session array.

    The 1-minute file's timestamps are naive US/Eastern wall-clock times (04:00-20:00, extended hours included),
    NOT UTC: the 09:30 bar's open matches the official open (2015-03-02 210.78). Fixed 2026-12-13; before that fix
    this loader shifted every bar by 4-5 hours. The Robinhood 5-minute file is true UTC."""
    from zoneinfo import ZoneInfo
    et = ZoneInfo("America/New_York")
    parts = []
    with gzip.open(MIN1_PATH, "rt") as f:
        m1 = pd.read_csv(f)  # timestamp (naive US/Eastern), open, high, low, close, volume; rows not sorted
    ts = pd.to_datetime(m1.timestamp)  # already ET wall-clock time; do not convert
    m1 = pd.DataFrame({"d": ts.dt.date, "m": ts.dt.hour * 60 + ts.dt.minute, "o": m1.open, "h": m1.high,
                       "l": m1.low, "c": m1.close, "res": 1}).drop_duplicates(["d", "m"])
    parts.append(m1)
    last1 = m1.d.max()
    m5 = pd.read_csv(os.path.join(DATA, "spy_5min.csv"))
    ts = pd.to_datetime(m5.ts, utc=True).dt.tz_convert(et)
    m5 = pd.DataFrame({"d": ts.dt.date, "m": ts.dt.hour * 60 + ts.dt.minute, "o": m5.o, "h": m5.h, "l": m5.l,
                       "c": m5.c, "res": 5})
    parts.append(m5[m5.d > last1])
    a = pd.concat(parts)
    a = a[(a.m >= OPEN_MIN) & (a.m < CLOSE_MIN)].sort_values(["d", "m"])
    days = np.array([x.toordinal() for x in a.d], dtype=np.int32)
    os.makedirs(CACHE, exist_ok=True)
    np.savez_compressed(path, day=days, m=a.m.values.astype(np.int16), o=a.o.values, h=a.h.values,
                        l=a.l.values, c=a.c.values, res=a.res.values.astype(np.int8))


@lru_cache(maxsize=1)
def _intraday_arrays():
    path = os.path.join(CACHE, "spy_intraday.npz")
    if not os.path.exists(path):
        _build_intraday_cache(path)
    z = np.load(path)
    day = z["day"]
    starts = np.flatnonzero(np.r_[True, day[1:] != day[:-1]])
    ends = np.r_[starts[1:], len(day)]
    index = {date.fromordinal(int(day[s])): (s, e) for s, e in zip(starts, ends)}
    return {k: z[k] for k in z.files}, index


def intraday(d: date, ticker: str = "SPY"):
    """Regular-session bars for one SPY session: columns m (minute of day ET), o, h, l, c, res (bar minutes)."""
    if ticker != "SPY":
        return None
    a, idx = _intraday_arrays()
    if d not in idx:
        return None
    s, e = idx[d]
    return pd.DataFrame({k: a[k][s:e] for k in ("m", "o", "h", "l", "c", "res")})


def _hhmm(s: str) -> int:
    h, m = map(int, s.split(":"))
    return h * 60 + m


def spot_at(ticker: str, d: date, hhmm: str):
    """Underlying price at a clock time: open of the first SPY bar starting at/after hhmm. QQQ/IWM (daily only):
    the open before 12:00, the close from 12:00 on. None when not found."""
    if ticker == "SPY":
        b = intraday(d)
        if b is not None and len(b):
            t = _hhmm(hhmm)
            if t >= CLOSE_MIN:
                return float(_daily("SPY").loc[d, "close"]) if d in _daily("SPY").index else float(b.c.iloc[-1])
            k = np.searchsorted(b.m.values, t)
            if k < len(b):
                return float(b.o.iloc[k])
            return float(b.c.iloc[-1])
    dd = _daily(ticker)
    if d not in dd.index:
        return None
    return float(dd.loc[d, "open"] if _hhmm(hhmm) < 720 else dd.loc[d, "close"])


def load_days(ticker: str = "SPY", entry_time: str = "10:07") -> pd.DataFrame:
    """Per-session records; see module docstring. QQQ and IWM are daily only (entry = open)."""
    d = _daily(ticker).copy()
    d["vix_close"] = [vix(x) for x in d.index]
    d["vix_prev"] = [vix_prev(x) for x in d.index]
    if ticker == "SPY":
        a, idx = _intraday_arrays()
        t = _hhmm(entry_time)
        ent, res = [], []
        for x in d.index:
            if x in idx:
                s, e = idx[x]
                k = s + np.searchsorted(a["m"][s:e], t)
                ent.append(float(a["o"][k]) if k < e else np.nan)
                res.append(int(a["res"][s]))
            else:
                ent.append(np.nan)
                res.append(0)
        d["entry"] = ent
        d["bar_minutes"] = res
        d["has_intraday"] = d.bar_minutes > 0
    else:
        d["entry"] = d.open
        d["bar_minutes"] = 0
        d["has_intraday"] = False
    d["event"] = [",".join(events(x)) for x in d.index]
    return d


# --------------------------------------------------------------------------------------------- pricing
def bs_price(S, K, T, r, q, sigma, cp):
    """European Black-Scholes, calendar T in years. Vectorised over numpy inputs. cp: 'C' or 'P'."""
    S, K, T, sigma = map(np.asarray, (S, K, T, sigma))
    T = np.maximum(T, 1e-10)
    sd = np.maximum(sigma * np.sqrt(T), 1e-10)
    F = S * np.exp((r - q) * T)
    d1 = (np.log(F / K) + 0.5 * sd ** 2) / sd
    d2 = d1 - sd
    df = np.exp(-r * T)
    call = df * (F * norm.cdf(d1) - K * norm.cdf(d2))
    if cp == "C":
        return call
    return call - df * (F - K)


def _black(F, K, sd, df, is_call):
    sd = np.maximum(sd, 1e-10)
    d1 = (np.log(F / K) + 0.5 * sd ** 2) / sd
    d2 = d1 - sd
    call = df * (F * norm.cdf(d1) - K * norm.cdf(d2))
    return np.where(is_call, call, call - df * (F - K))


def model_iv(ticker, S, K, tau, vix_level, T_cal=None, d=None, rv20=None):
    """Surface vol (annualised on 252 sessions). Returns (sigma, z).

    v1 (default, set_iv_model): the formulas below; d and rv20 are ignored.
    v2: sigma_atm = exp(a_tk + b_tk*ln(VIX/100) + c_tk*ln(max(rv20, RV_FLOOR)) + d*x + e*x*ln(VIX/20)) from
        model_params_v2.json, then the same smile form with the v2 smile parameters. rv20 = the given value(s),
        else rv20_prev(ticker, d) (closes up to the previous session); with neither, ValueError.

    sigma_atm = VIX/100 * level[ticker] * exp(b_term * x + b_term_vix * x * ln(VIX/20)),  x = ln(tau/21)
    z         = ln(K/F) / (sigma_atm * sqrt(tau/252))              (moneyness in standard deviations)
    sigma     = sigma_atm * (1 + s1_eff*z + s2*z^2),  s2 = s2_put for z<0, s2_call for z>0,
                s1_eff = s1 + s1_term * x; z is held at the parabola's turning point beyond it (flat wings);
                the multiplier is clipped to [0.4, 3.0].
    """
    if IV_MODEL == "v2" or (IV_MODEL == "adopted" and ticker in V2_ADOPTED):
        return _model_iv_v2(ticker, S, K, tau, vix_level, T_cal, d, rv20)
    p = params()
    S, K, tau, v = map(np.asarray, (S, K, tau, vix_level))
    tau = np.maximum(tau, 1.0 / SESSION_MIN)
    x = np.log(tau / 21.0)
    atm = v / 100.0 * p["level"][ticker] * np.exp(p["b_term"] * x + p["b_term_vix"] * x * np.log(v / 20.0))
    if T_cal is None:
        T_cal = tau / 252.0
    F = S * np.exp((R - Q[ticker]) * np.asarray(T_cal))
    z = np.log(K / F) / (atm * np.sqrt(tau / 252.0))
    s1 = p["s1"] + p["s1_term"] * x
    s2 = np.where(z < 0, p["s2_put"], p["s2_call"])
    # hold the smile flat beyond its turning point on each side (no call-wing upturn, which would make
    # far call verticals negative)
    with np.errstate(divide="ignore", invalid="ignore"):
        zt = np.where(s2 != 0, -s1 / (2 * s2), np.inf)
    zc = np.where((z > 0) & (zt > 0) & (z > zt), zt, z)
    zc = np.where((z < 0) & (zt < 0) & (z < zt), zt, zc)
    mult = np.clip(1.0 + s1 * zc + s2 * zc * zc, 0.4, 3.0)
    return atm * mult, z


def v2_atm(p2, ticker, vix_level, rv20, tau):
    """v2 ATM vol from parameter dict p2 (model_params_v2.json layout). Shared by model_iv and fit_v2.py."""
    a = p2["atm"]
    if ticker not in a["a"]:
        raise ValueError(f"model_params_v2.json has no ATM fit for {ticker}")
    v = np.asarray(vix_level, dtype=float)
    rv = np.maximum(np.asarray(rv20, dtype=float), RV_FLOOR)
    x = np.log(np.maximum(np.asarray(tau, dtype=float), 1.0 / SESSION_MIN) / 21.0)
    return np.exp(a["a"][ticker] + a["b"][ticker] * np.log(v / 100.0) + a["c"][ticker] * np.log(rv)
                  + a["d"] * x + a["e"] * x * np.log(v / 20.0))


def _model_iv_v2(ticker, S, K, tau, vix_level, T_cal, d, rv20):
    p2 = params_v2()
    if rv20 is None:
        if d is None:
            raise ValueError("iv model v2 needs the date of the moment (d=...) or rv20=... (no silent default)")
        rv20 = rv20_prev(ticker, d)
    S, K, tau, v = map(np.asarray, (S, K, tau, vix_level))
    tau = np.maximum(tau, 1.0 / SESSION_MIN)
    x = np.log(tau / 21.0)
    atm = v2_atm(p2, ticker, v, rv20, tau)
    if T_cal is None:
        T_cal = tau / 252.0
    F = S * np.exp((R - Q[ticker]) * np.asarray(T_cal))
    z = np.log(K / F) / (atm * np.sqrt(tau / 252.0))
    return atm * smile_mult(z, x, p2["smile"]), z


def smile_mult(z, x, sm):
    """v1's smile form with parameters sm (s1, s1_term, s2_put, s2_call): 1 + s1'*z + s2*z^2, flat beyond the
    turning point, clipped to [0.4, 3]. Used by v2 (v1 keeps its own inline copy, unchanged)."""
    z, x = np.asarray(z, dtype=float), np.asarray(x, dtype=float)
    s1 = sm["s1"] + sm["s1_term"] * x
    s2 = np.where(z < 0, sm["s2_put"], sm["s2_call"])
    with np.errstate(divide="ignore", invalid="ignore"):
        zt = np.where(s2 != 0, -s1 / (2 * s2), np.inf)
    zc = np.where((z > 0) & (zt > 0) & (z > zt), zt, z)
    zc = np.where((z < 0) & (zt < 0) & (z < zt), zt, zc)
    return np.clip(1.0 + s1 * zc + s2 * zc * zc, 0.4, 3.0)


def half_width(ticker, mid, z, tau):
    """Modeled half bid/ask width per share, per-ticker coefficients:
    h0 + h1*mid + h2*mid*|z| + h3*sqrt(mid)/sqrt(tau), floored at half a cent."""
    hw = params()["hw"][ticker]
    mid, z, tau = map(np.asarray, (mid, z, tau))
    tau = np.maximum(tau, 1.0 / SESSION_MIN)
    h = hw["h0"] + hw["h1"] * mid + hw["h2"] * mid * np.abs(z) + hw["h3"] * np.sqrt(np.maximum(mid, 0)) / np.sqrt(tau)
    return np.maximum(h, 0.005)


def _price_arrays(ticker, S, K, is_call, tau, T_cal, v, d=None, rv20=None):
    sig, z = model_iv(ticker, S, K, tau, v, T_cal, d=d, rv20=rv20)
    F = S * np.exp((R - Q[ticker]) * T_cal)
    mid = _black(F, K, sig * np.sqrt(tau / 252.0), np.exp(-R * T_cal), is_call)
    intrinsic = np.where(is_call, np.maximum(S - K, 0), np.maximum(K - S, 0))
    mid = np.maximum(mid, 0.0)
    return mid, sig, z, intrinsic


def _quote(mid, half, cost_mult):
    h = half * cost_mult
    bid = np.maximum(np.floor((mid - h) * 100 + 1e-9) / 100, 0.0)
    ask = np.maximum(np.ceil((mid + h) * 100 - 1e-9) / 100, 0.01)
    return bid, ask


def price_leg(ticker, S, K, cp, when, expiry, vix=None, cost_mult=1.0):
    """Model mid / bid / ask for one option. vix=None -> vix_est at that moment (no look-ahead)."""
    w = _as_dt(when)
    if vix is None:
        vix = vix_est(w.date(), S, ticker)
    tau = tau_days(w, expiry)
    T = cal_years(w, expiry)
    mid, sig, z, _ = _price_arrays(ticker, S, K, cp == "C", tau, T, vix, d=w.date())
    half = half_width(ticker, mid, z, tau)
    bid, ask = _quote(mid, half, cost_mult)
    return dict(mid=float(mid), bid=float(bid), ask=float(ask), iv=float(sig), half=float(half * cost_mult),
                z=float(z), tau=float(tau), vix=float(vix))


def price_spread(ticker, S, legs, when, expiry, vix=None, cost_mult=1.0):
    """Net prices for a multi-leg position (per share). See module docstring for entry/exit definitions."""
    ls = [price_leg(ticker, S, k, cp, when, expiry, vix, cost_mult) for q, k, cp in legs]
    mid = sum(q * l["mid"] for (q, _, _), l in zip(legs, ls))
    entry = sum(q * (l["ask"] if q > 0 else l["bid"]) for (q, _, _), l in zip(legs, ls))
    exit_ = sum(q * (l["bid"] if q > 0 else l["ask"]) for (q, _, _), l in zip(legs, ls))
    return dict(mid=mid, entry=entry, exit=exit_, width=spread_width(legs), legs=ls)


def settle_value(legs, S_T):
    """Intrinsic net value per share at expiry."""
    return float(sum(q * (max(S_T - k, 0.0) if cp == "C" else max(k - S_T, 0.0)) for q, k, cp in legs))


def spread_width(legs):
    """Max-loss-relevant width: largest strike distance within same-type legs (for verticals and condors)."""
    w = 0.0
    for cp in ("C", "P"):
        ks = [k for q, k, c in legs if c == cp]
        if len(ks) >= 2:
            w = max(w, max(ks) - min(ks))
    return w


def _payoff_bounds(legs):
    """Min and max of the expiry payoff per share over a fine grid of S."""
    ks = [k for _, k, _ in legs]
    grid = np.r_[0.0, np.linspace(min(ks) - 1, max(ks) + 1, 2001), max(ks) * 3]
    vals = [settle_value(legs, s) for s in grid]
    return min(vals), max(vals)


# --------------------------------------------------------------------------------------------- simulation
def _mark_path(ticker, legs, entry_dt, last_dt, expiry, cost_mult, check_every):
    """Times, spots and conservative/mid close values of the position from entry (exclusive) to last_dt."""
    sess = trading_days(entry_dt.date(), last_dt.date())
    beta = params()["beta_vix"]
    times, spots, vixes = [], [], []
    daily = _daily(ticker)
    for d in sess:
        v0 = vix_prev(d)
        pc = daily.loc[d, "prev_close"] if d in daily.index else np.nan
        b = intraday(d, ticker) if ticker == "SPY" else None
        if b is not None and len(b):
            m, c = b.m.values, b.c.values
            end_m = m + b.res.values  # bar close time
            sel = np.ones(len(b), bool)
            if d == entry_dt.date():
                sel &= end_m > entry_dt.hour * 60 + entry_dt.minute
            if d == last_dt.date():
                sel &= end_m <= last_dt.hour * 60 + last_dt.minute
            idx = np.flatnonzero(sel)[::check_every]
            for i in idx:
                times.append(datetime(d.year, d.month, d.day) + timedelta(minutes=int(end_m[i])))
                spots.append(float(c[i]))
        else:
            if d not in daily.index:
                continue
            t_close = datetime(d.year, d.month, d.day, 16, 0)
            # daily-only data: the mark is the close; a time exit on a day exits at that day's close
            if entry_dt < t_close and d <= last_dt.date() and not (d == last_dt.date() and last_dt.hour < 12):
                times.append(t_close)
                spots.append(float(daily.loc[d, "close"]))
            else:
                continue
        for s in spots[len(vixes):]:
            vixes.append(v0 * (s / pc) ** beta if (v0 is not None and pc == pc) else v0)
    if not times:
        return [], np.array([]), np.array([]), np.array([])
    S = np.array(spots)
    V = np.array(vixes, dtype=float)
    taus = np.array([tau_days(t, expiry) for t in times])
    Ts = np.array([cal_years(t, expiry) for t in times])
    dates = [t.date() for t in times]
    cons = np.zeros(len(S))
    mid = np.zeros(len(S))
    for q, k, cp in legs:
        m, sig, z, _ = _price_arrays(ticker, S, k, cp == "C", taus, Ts, V, d=dates)
        half = half_width(ticker, m, z, taus)
        bid, ask = _quote(m, half, cost_mult)
        cons += q * (bid if q > 0 else ask)
        mid += q * m
    return times, S, cons, mid


def simulate_spread(ticker, legs, entry_date, expiry, entry_time="10:07", tp=None, sl=None, exit_date=None,
                    exit_time="15:55", trigger="conservative", cost_mult=1.0, fee=FEE, check_every=1):
    """Open `legs` at entry_time on entry_date with conservative fills, then manage to exit. See module doc."""
    entry_dt = _as_dt((entry_date, entry_time))
    S0 = spot_at(ticker, entry_date, entry_time)
    if S0 is None:
        return dict(ok=False, error="entry price not found")
    p0 = price_spread(ticker, S0, legs, entry_dt, expiry, None, cost_mult)
    nlegs = len(legs)
    fees_open = fee * cost_mult * nlegs
    lo, hi = _payoff_bounds(legs)
    max_loss = round((p0["entry"] - lo) * 100 + 2 * fees_open, 4)  # worst expiry outcome, exit fees counted
    max_profit = round((hi - p0["entry"]) * 100 - fees_open, 4)
    out = dict(ok=True, ticker=ticker, legs=legs, entry_dt=entry_dt, expiry=expiry, entry_spot=S0,
               entry_vix=p0["legs"][0]["vix"], entry_mid=p0["mid"], entry_cost=p0["entry"], entry_exit_value=p0["exit"],
               max_loss=max_loss, max_profit=max_profit, events=events_between(entry_date, expiry))
    # last moment to look at
    if exit_date is None:
        last_dt = datetime(expiry.year, expiry.month, expiry.day, 16, 0)
    else:
        if isinstance(exit_date, int):
            sess = trading_days(entry_date, expiry)
            exit_date = sess[min(exit_date, len(sess) - 1)]
        last_dt = min(_as_dt((exit_date, exit_time)), datetime(expiry.year, expiry.month, expiry.day, 16, 0))
    if exit_date is None and expiry > _sessions()[-1]:
        return dict(out, ok=False, error="expiry after last data date")
    to_expiry = last_dt == datetime(expiry.year, expiry.month, expiry.day, 16, 0)
    # when holding to expiry the 16:00 mark is replaced by settlement, so triggers stop at the 15:59 bar
    look_dt = last_dt - timedelta(minutes=1) if to_expiry else last_dt
    times, S, cons, mid = _mark_path(ticker, legs, entry_dt, look_dt, expiry, cost_mult, check_every)
    pnl_path = (mid if trigger == "mid" else cons) - p0["entry"]
    hit = None
    if len(times):
        cond = np.zeros(len(times), bool)
        reason = np.array([""] * len(times), dtype=object)
        if tp is not None:
            c = pnl_path >= tp
            reason[c & ~cond] = "tp"
            cond |= c
        if sl is not None:
            c = pnl_path <= -sl
            reason[c & ~cond] = "sl"
            cond |= c
        # do not "exit" on the settlement bar itself when holding to expiry: the final bar is the settlement
        k = np.flatnonzero(cond)
        if len(k):
            hit = int(k[0])
        out["path_min_pnl"] = float(pnl_path.min()) * 100
        out["path_max_pnl"] = float(pnl_path.max()) * 100
    if hit is not None:
        out.update(reason=reason[hit], exit_dt=times[hit], exit_spot=float(S[hit]), exit_value=float(cons[hit]),
                   exit_mid=float(mid[hit]))
        out["pnl"] = round(float((cons[hit] - p0["entry"]) * 100 - 2 * fees_open), 4)
        return out
    if not to_expiry:
        if not len(times):
            return dict(out, ok=False, error="no prices at time exit")
        out.update(reason="time", exit_dt=times[-1], exit_spot=float(S[-1]), exit_value=float(cons[-1]),
                   exit_mid=float(mid[-1]))
        out["pnl"] = round(float((cons[-1] - p0["entry"]) * 100 - 2 * fees_open), 4)
        return out
    dd = _daily(ticker)
    if expiry not in dd.index:
        return dict(out, ok=False, error="expiry close not found")
    ST = float(dd.loc[expiry, "close"])
    val = settle_value(legs, ST)
    out.update(reason="expiry", exit_dt=datetime(expiry.year, expiry.month, expiry.day, 16, 0), exit_spot=ST,
               exit_value=val, exit_mid=val)
    out["pnl"] = round(float((val - p0["entry"]) * 100 - fees_open), 4)
    return out


def simulate_vertical(ticker, entry_date, expiry, long_k, short_k, cp, **kw):
    """Vertical spread: long one `long_k`, short one `short_k`, both type cp ('C'/'P'). Debit or credit
    follows from the strikes (e.g. bull put credit: long_k < short_k, cp='P')."""
    return simulate_spread(ticker, [(+1, long_k, cp), (-1, short_k, cp)], entry_date, expiry, **kw)


def simulate_condor(ticker, entry_date, expiry, put_long, put_short, call_short, call_long, **kw):
    """Short iron condor: +put_long, -put_short, -call_short, +call_long (put_long < put_short < call_short <
    call_long). Opened for a credit (entry_cost negative)."""
    legs = [(+1, put_long, "P"), (-1, put_short, "P"), (-1, call_short, "C"), (+1, call_long, "C")]
    return simulate_spread(ticker, legs, entry_date, expiry, **kw)


def pick_strike(ticker, S, expiry, when, cp, target, by="delta", vix=None, step=1.0):
    """Strike on a `step` grid nearest to a target: by='delta' (abs delta, e.g. 0.20), 'pct' (signed % from
    spot, e.g. -1.5), or 'points' (signed $ from spot)."""
    w = _as_dt(when)
    if by == "pct":
        return round(S * (1 + target / 100.0) / step) * step
    if by == "points":
        return round((S + target) / step) * step
    if vix is None:
        vix = vix_est(w.date(), S, ticker)
    tau, T = tau_days(w, expiry), cal_years(w, expiry)
    ks = np.arange(round(S * 0.7 / step) * step, S * 1.3, step)
    sig, _ = model_iv(ticker, S, ks, tau, vix, T, d=w.date())
    F = S * math.exp((R - Q[ticker]) * T)
    sd = sig * np.sqrt(tau / 252.0)
    d1 = (np.log(F / ks) + 0.5 * sd ** 2) / sd
    delta = norm.cdf(d1) if cp == "C" else norm.cdf(d1) - 1
    return float(ks[np.argmin(np.abs(np.abs(delta) - abs(target)))])


def expiry_listed(ticker, entry_date, expiry):
    """APPROXIMATE check that an expiry could have been listed. Rules (from general market history, dates not
    verified against an exchange record; check before relying on them):
      * SPY options start 2005-01-10 (none before). QQQ/IWM options: treated as available from 2005.
      * Third-Friday monthlies always; quarterly / end-of-month ignored.
      * Friday weeklies from 2010-06 (SPY), Wednesday from 2016-02, Monday from 2018-08,
        Tuesday/Thursday from 2022-11 (SPY/QQQ; IWM treated the same).
      * Holiday-shifted expiries (Thursday when Friday is closed) are allowed.
    Returns (ok, note)."""
    if entry_date < date(2005, 1, 10) or expiry < date(2005, 1, 10):
        return False, "no SPY/QQQ/IWM options in the data window before 2005-01-10"
    wd = expiry.weekday()
    third_friday = expiry.weekday() == 4 and 15 <= expiry.day <= 21
    if third_friday:
        return True, "monthly"
    rules = {4: date(2010, 6, 1), 2: date(2016, 2, 1), 0: date(2018, 8, 1), 1: date(2022, 11, 14),
             3: date(2022, 11, 14)}
    if wd in rules and expiry >= rules[wd]:
        return True, "weekly/daily (approximate start date)"
    if wd == 3 and expiry + timedelta(days=1) not in _session_index() and expiry >= date(2010, 6, 1):
        return True, "holiday-shifted weekly (approximate)"
    return False, "not listed under the approximate rules"
