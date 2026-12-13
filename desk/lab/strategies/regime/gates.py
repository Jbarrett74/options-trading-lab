"""Frozen regime gates for the desk (family "regime"). Read-only; no broker calls.

Usage (live, e.g. in the daily run):
    import sys; sys.path.insert(0, "desk/lab/strategies/regime")
    from gates import gates_for
    g = gates_for(date.today())   # {"gates": {name: True/False/None}, "inputs": {...}, "data_through": ..., ...}

Every gate uses ONLY data available before 10:00 ET on the given day: SPY daily bars and the VIX close of
sessions strictly before that day, plus the calendar. None means "not found" (the previous session's data is
missing, e.g. desk/lab/data/spy_daily.csv or the VIX file was not updated). Callers can pass fresher daily bars
through `extra_spy` (DataFrame with date, open, high, low, close, volume) and `extra_vix` ({date: close}).

Thresholds and the HMM parameters were fitted on design data only (sessions 2005-01-03 .. 2017-12-29) by
design_fit.py and are frozen in gates_frozen.json. Do not refit. HMM probabilities are forward-filtered with the
frozen parameters (no smoothing, no refit), so they use past data only. Feature z-scores use expanding means and
standard deviations up to each day, as the spec describes, so they keep updating live; that is causal.

Gate list (23, fixed before any P&L was looked at; see desk/results/regime.md):
  hmm5_switch_ok   5-feature HMM, spec switching rules (takeover 0.70, confirm 3, cooldown 3); ON when the
                   active state is not STRESS/CRASH and the top two filtered probabilities differ by >= 0.15
  hmm5_argmax_calm 5-feature HMM, most likely filtered state is not STRESS/CRASH (no switching rules)
  hmmvol_switch_ok volatility-only 2-state HMM (feature 2), same switching rules; ON when active = CALM_UP and
                   not uncertain
  vix_low / vix_mid / vix_high      previous VIX close in the design lower / middle / upper third
  vrp_high / vrp_low                previous VIX close minus 20-day realized vol (close-to-close, annualised %)
                                    in the design upper / lower third
  above_sma20 / above_sma50 / above_sma200   previous close above the SMA of the last N closes (through it)
  trend_all_up / trend_all_down     above (below) all three
  prior_big_move / prior_small_move |previous session's close-to-close return| in the design upper / lower third
  prior_down                        previous session closed down
  dow_mon .. dow_fri                weekday of the day
  month_end_week                    day is one of the last 5 sessions of its calendar month
  opex_week                         day is in the Monday-Friday week holding the month's third Friday
"""
from __future__ import annotations

import json
import os
import sys
from datetime import date, timedelta

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, LAB)
sys.path.insert(0, HERE)
import engine as E  # noqa: E402
import hmm as H  # noqa: E402

FROZEN_PATH = os.path.join(HERE, "gates_frozen.json")
GATE_NAMES = ["hmm5_switch_ok", "hmm5_argmax_calm", "hmmvol_switch_ok", "vix_low", "vix_mid", "vix_high",
              "vrp_high", "vrp_low", "above_sma20", "above_sma50", "above_sma200", "trend_all_up",
              "trend_all_down", "prior_big_move", "prior_small_move", "prior_down", "dow_mon", "dow_tue",
              "dow_wed", "dow_thu", "dow_fri", "month_end_week", "opex_week"]
LADDERS = {2: ["CALM_UP", "STRESS"], 3: ["CALM_UP", "CHOP", "STRESS"], 4: ["CALM_UP", "CHOP", "STRESS", "CRASH"],
           5: ["CALM_UP", "CALM", "CHOP", "STRESS", "CRASH"]}
BAD = {"STRESS", "CRASH"}
TAKEOVER, CONFIRM, COOLDOWN, UNCERTAIN_GAP = 0.70, 3, 3, 0.15
BURN_IN = 60


# ------------------------------------------------------------------------------------------------ inputs
def spy_daily(extra_spy=None) -> pd.DataFrame:
    d = pd.read_csv(os.path.join(LAB, "data", "spy_daily.csv"))
    if extra_spy is not None:
        x = extra_spy.copy()
        x["date"] = x["date"].astype(str)
        d = pd.concat([d[~d.date.isin(x.date)], x[["date", "open", "high", "low", "close", "volume"]]])
    d["date"] = [date.fromisoformat(str(v)[:10]) for v in d.date]
    return d.drop_duplicates("date", keep="last").set_index("date").sort_index()


def vix_series(extra_vix=None) -> pd.Series:
    s = E._vix_series().copy()
    if extra_vix:
        s = pd.concat([s[~s.index.isin(list(extra_vix))], pd.Series(extra_vix, dtype=float)]).sort_index()
    return s


def hmm_features(d: pd.DataFrame) -> pd.DataFrame:
    """Spec features for each day t from data <= t, expanding z-score, first BURN_IN valid rows dropped."""
    c, h, l = d.close, d.high, d.low
    v = d.volume.where(d.volume > 0)
    r = np.log(c / c.shift(1))
    f = pd.DataFrame({
        "ret": r,
        "logvol20": np.log(r.rolling(20).std()),
        "range": np.log(h / l),
        "volu": np.log(v / v.rolling(20, min_periods=15).mean()),
        "sma50": c / c.rolling(50).mean() - 1,
    }, index=d.index)
    f["volu"] = f["volu"].fillna(0.0)
    f = f.dropna()
    z = (f - f.expanding(20).mean()) / f.expanding(20).std()
    z = z.dropna().iloc[BURN_IN:]
    return z


def switching(P: np.ndarray, labels: list) -> tuple:
    """Spec switching rules on forward-filtered probabilities P (rows in time order).
    Returns (active_label per row, uncertain flag per row)."""
    n = len(P)
    active = int(np.argmax(P[0]))
    since, streak, cand = COOLDOWN, 0, None
    act, unc = [], []
    for t in range(n):
        top = int(np.argmax(P[t]))
        if top != active and P[t, top] > TAKEOVER:
            streak = streak + 1 if cand == top else 1
            cand = top
        else:
            streak, cand = 0, None
        if cand is not None and streak >= CONFIRM and since >= COOLDOWN:
            active, since, streak, cand = cand, 0, 0, None
        else:
            since += 1
        s = np.sort(P[t])[::-1]
        act.append(labels[active])
        unc.append(bool(len(s) > 1 and s[0] - s[1] < UNCERTAIN_GAP))
    return np.array(act, dtype=object), np.array(unc)


def third_friday(y, m):
    d = date(y, m, 15)
    return d + timedelta(days=(4 - d.weekday()) % 7)


def month_end_week(d: date) -> bool:
    nxt = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    return len(E.trading_days(d, nxt - timedelta(days=1))) <= 5


def opex_week(d: date) -> bool:
    tf = third_friday(d.year, d.month)
    return tf - timedelta(days=4) <= d <= tf


# ------------------------------------------------------------------------------------------------ table
def _frozen():
    if not os.path.exists(FROZEN_PATH):
        raise FileNotFoundError("gates_frozen.json not found: run design_fit.py once (design data only)")
    with open(FROZEN_PATH) as f:
        return json.load(f)


def input_table(extra_spy=None, extra_vix=None, frozen=None) -> pd.DataFrame:
    """Per data row t (a session with a close): every gate input computed from data <= t. A gate for day d
    reads the row of the last session strictly before d."""
    fz = frozen if frozen is not None else _frozen()
    d = spy_daily(extra_spy)
    vx = vix_series(extra_vix).reindex(d.index)
    c = d.close
    r = np.log(c / c.shift(1))
    t = pd.DataFrame(index=d.index)
    t["close"] = c
    t["ret"] = c / c.shift(1) - 1
    t["vix"] = vx
    t["rv20"] = r.rolling(20).std() * np.sqrt(252) * 100
    t["vrp"] = t.vix - t.rv20
    for n in (20, 50, 200):
        t[f"sma{n}"] = c.rolling(n).mean()
    if fz.get("hmm5"):
        z = hmm_features(d)
        for key, cols in (("hmm5", list(z.columns)), ("hmmvol", ["logvol20"])):
            m = H.from_json(fz[key]["model"])
            P = H.filter_probs(z[cols].values, m)
            labels = fz[key]["labels"]
            act, unc = switching(P, labels)
            top = np.array([labels[i] for i in P.argmax(1)], dtype=object)
            t.loc[z.index, f"{key}_active"] = act
            t.loc[z.index, f"{key}_uncertain"] = unc
            t.loc[z.index, f"{key}_argmax"] = top
            t.loc[z.index, f"{key}_pmax"] = P.max(1)
    return t


def _states_from_row(row, fz, d: date) -> dict:
    th = fz["thresholds"]
    g = {}

    def ok(x):
        return x is not None and not (isinstance(x, float) and np.isnan(x))

    if row is not None and fz.get("hmm5") and ok(row.get("hmm5_active")):
        g["hmm5_switch_ok"] = bool(row["hmm5_active"] not in BAD and not row["hmm5_uncertain"])
        g["hmm5_argmax_calm"] = bool(row["hmm5_argmax"] not in BAD)
        g["hmmvol_switch_ok"] = bool(row["hmmvol_active"] == "CALM_UP" and not row["hmmvol_uncertain"])
    else:
        g["hmm5_switch_ok"] = g["hmm5_argmax_calm"] = g["hmmvol_switch_ok"] = None
    v = row.get("vix") if row is not None else None
    if ok(v):
        g["vix_low"] = bool(v <= th["vix_q33"])
        g["vix_mid"] = bool(th["vix_q33"] < v <= th["vix_q67"])
        g["vix_high"] = bool(v > th["vix_q67"])
    else:
        g["vix_low"] = g["vix_mid"] = g["vix_high"] = None
    p = row.get("vrp") if row is not None else None
    g["vrp_high"] = bool(p > th["vrp_q67"]) if ok(p) else None
    g["vrp_low"] = bool(p <= th["vrp_q33"]) if ok(p) else None
    ab = {}
    for n in (20, 50, 200):
        s = row.get(f"sma{n}") if row is not None else None
        ab[n] = bool(row["close"] > s) if ok(s) else None
        g[f"above_sma{n}"] = ab[n]
    if all(x is not None for x in ab.values()):
        g["trend_all_up"] = all(ab.values())
        g["trend_all_down"] = not any(ab.values())
    else:
        g["trend_all_up"] = g["trend_all_down"] = None
    rt = row.get("ret") if row is not None else None
    if ok(rt):
        g["prior_big_move"] = bool(abs(rt) > th["absret_q67"])
        g["prior_small_move"] = bool(abs(rt) <= th["absret_q33"])
        g["prior_down"] = bool(rt < 0)
    else:
        g["prior_big_move"] = g["prior_small_move"] = g["prior_down"] = None
    for i, nm in enumerate(["mon", "tue", "wed", "thu", "fri"]):
        g[f"dow_{nm}"] = d.weekday() == i
    g["month_end_week"] = month_end_week(d)
    g["opex_week"] = opex_week(d)
    return {k: g[k] for k in GATE_NAMES}


def gate_table(dates, extra_spy=None, extra_vix=None, frozen=None) -> pd.DataFrame:
    """Gate states for many session dates at once (backtests). Same logic as gates_for."""
    fz = frozen if frozen is not None else _frozen()
    t = input_table(extra_spy, extra_vix, fz)
    idx = list(t.index)
    out = []
    for d in dates:
        k = np.searchsorted(np.array(idx), d) - 1
        row = t.iloc[k].to_dict() if k >= 0 else None
        if row is not None:
            row["_date"] = idx[k]
        prev = _prev_session(d)
        if row is not None and row["_date"] != prev:
            row = None  # previous session missing from the data: not found
        st = _states_from_row(row, fz, d)
        st["date"] = d
        out.append(st)
    return pd.DataFrame(out).set_index("date")


def _prev_session(d: date) -> date:
    s = E.trading_days(d - timedelta(days=10), d - timedelta(days=1))
    return s[-1] if s else None


def gates_for(d: date, extra_spy=None, extra_vix=None) -> dict:
    """Each gate's state for session d from data available before 10:00 ET on d (previous session's close and
    earlier, plus the calendar). Values: True (gate on), False (off), None (input not found)."""
    fz = _frozen()
    t = input_table(extra_spy, extra_vix, fz)
    prev = _prev_session(d)
    row = t.loc[prev].to_dict() if prev in t.index else None
    st = _states_from_row(row, fz, d)
    inputs = {}
    if row is not None:
        for k in ("close", "ret", "vix", "rv20", "vrp", "sma20", "sma50", "sma200", "hmm5_active", "hmm5_argmax",
                  "hmm5_pmax", "hmm5_uncertain", "hmmvol_active", "hmmvol_uncertain"):
            v = row.get(k)
            inputs[k] = (None if v is None or (isinstance(v, float) and np.isnan(v))
                         else (v if isinstance(v, (str, bool)) else float(v)))
    return dict(date=str(d), data_through=str(prev) if row is not None else "not found",
                previous_session=str(prev), gates=st, inputs=inputs,
                note="None = not found (previous session's SPY/VIX data missing)")


if __name__ == "__main__":
    import pprint
    day = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today()
    pprint.pprint(gates_for(day))
