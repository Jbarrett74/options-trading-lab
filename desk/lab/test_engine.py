"""Tests for desk/lab/engine.py.  Run: python3 -m pytest -q desk/lab/test_engine.py"""
import csv
import math
import os
import sys
from datetime import date, datetime

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402

WHEN = (date(2026, 12, 9), "10:08")
EXP = date(2026, 12, 18)


def test_bs_put_call_parity():
    for S, K, T, sig in [(700, 690, 0.02, 0.2), (100, 120, 0.5, 0.35), (263, 263, 1 / 365, 0.6)]:
        c = E.bs_price(S, K, T, E.R, 0.012, sig, "C")
        p = E.bs_price(S, K, T, E.R, 0.012, sig, "P")
        assert c - p == pytest.approx(S * math.exp(-0.012 * T) - K * math.exp(-E.R * T), abs=1e-9)


def test_model_parity_same_strike():
    """Model call and put at one strike share one vol, so their mids satisfy parity on the forward."""
    S = 726.73
    T = E.cal_years(WHEN, EXP)
    for K in (700, 715, 726, 740):
        c = E.price_leg("SPY", S, K, "C", WHEN, EXP)["mid"]
        p = E.price_leg("SPY", S, K, "P", WHEN, EXP)["mid"]
        F = S * math.exp((E.R - E.Q["SPY"]) * T)
        assert c - p == pytest.approx(math.exp(-E.R * T) * (F - K), abs=1e-6)


@pytest.mark.parametrize("ticker,S", [("SPY", 726.73), ("QQQ", 640.0), ("IWM", 263.0)])
def test_spread_bounds(ticker, S):
    rng = np.random.default_rng(0)
    for _ in range(200):
        exp = [date(2026, 12, 9), date(2026, 12, 10), date(2026, 12, 11), EXP, date(2026, 12, 31)][rng.integers(5)]
        k = round(S * (1 + rng.uniform(-0.08, 0.05)))
        w = int(rng.choice([1, 2, 5, 10]))
        cp = "P" if rng.random() < 0.5 else "C"
        legs = [(+1, k + w, "P"), (-1, k, "P")] if cp == "P" else [(+1, k, "C"), (-1, k + w, "C")]  # debit
        for cm in (1.0, 1.5):
            p = E.price_spread(ticker, S, legs, WHEN, exp, cost_mult=cm)
            assert -1e-9 <= p["mid"] <= w + 1e-9
            assert p["entry"] >= p["mid"] - 1e-9 >= p["exit"] - 2e-9
            for leg in p["legs"]:
                assert 0 <= leg["bid"] <= leg["mid"] + 1e-9 <= leg["ask"] + 2e-9
        # credit iron condor: mid between -width and 0
        c = [(+1, k - w, "P"), (-1, k, "P"), (-1, k + 2 * w, "C"), (+1, k + 3 * w, "C")]
        pc = E.price_spread(ticker, S, c, WHEN, exp)
        assert -w - 1e-9 <= pc["mid"] <= 1e-9


def test_cost_mult_widens():
    legs = [(+1, 700, "P"), (-1, 705, "P")]
    a = E.price_spread("SPY", 726.73, legs, WHEN, EXP, cost_mult=1.0)
    b = E.price_spread("SPY", 726.73, legs, WHEN, EXP, cost_mult=1.5)
    # credit spread (entry < 0): wider costs receive less credit and pay more to close
    assert a["entry"] < 0 and b["entry"] >= a["entry"] and b["exit"] <= a["exit"]


def test_settle_value():
    put_credit = [(+1, 99, "P"), (-1, 100, "P")]
    assert E.settle_value(put_credit, 101) == 0
    assert E.settle_value(put_credit, 99.5) == pytest.approx(-0.5)
    assert E.settle_value(put_credit, 50) == pytest.approx(-1)
    condor = [(+1, 95, "P"), (-1, 97, "P"), (-1, 103, "C"), (+1, 105, "C")]
    assert E.settle_value(condor, 100) == 0
    assert E.settle_value(condor, 104) == pytest.approx(-1)
    assert E.settle_value(condor, 120) == pytest.approx(-2)


def test_simulate_settles_at_expiry_close():
    r = E.simulate_vertical("SPY", date(2019, 3, 4), date(2019, 3, 8), 274, 275, "P")
    ST = float(E._daily("SPY").loc[date(2019, 3, 8), "close"])
    assert r["reason"] == "expiry" and r["exit_spot"] == ST
    assert r["exit_value"] == pytest.approx(E.settle_value(r["legs"], ST))
    # entry fees only (2 legs x $0.04), no exit fee at settlement
    assert r["pnl"] == pytest.approx((r["exit_value"] - r["entry_cost"]) * 100 - 0.08, abs=1e-6)
    assert -r["max_loss"] <= r["pnl"] <= r["max_profit"] + 1e-9
    r15 = E.simulate_vertical("SPY", date(2019, 3, 4), date(2019, 3, 8), 274, 275, "P", cost_mult=1.5)
    assert r15["pnl"] <= r["pnl"]


def test_time_exit_and_stops():
    r = E.simulate_condor("SPY", date(2024, 6, 3), date(2024, 6, 7), 520, 522, 540, 542, exit_date=2, exit_time="15:55")
    assert r["reason"] in ("time", "tp", "sl") and r["exit_dt"] <= datetime(2024, 6, 5, 15, 55)
    r = E.simulate_condor("SPY", date(2024, 6, 3), date(2024, 6, 7), 520, 522, 540, 542, tp=0.05)
    assert r["reason"] == "tp" and r["pnl"] > 0 or r["reason"] != "tp"
    q = E.simulate_vertical("QQQ", date(2024, 6, 3), date(2024, 6, 14), 440, 445, "P", exit_date=5)
    assert q["reason"] == "time" and q["exit_dt"] == datetime(2024, 6, 10, 16, 0)


def test_tau_clock():
    assert E.tau_days((date(2026, 12, 11), "16:00"), date(2026, 12, 14)) == pytest.approx(1.0)  # Fri close -> Mon
    w = E.params()["w_on"]
    assert E.tau_days((date(2026, 12, 11), "12:45"), date(2026, 12, 11)) == pytest.approx((1 - w) * 0.5)
    assert E.tau_days((date(2026, 12, 23), "16:00"), date(2026, 12, 28)) == pytest.approx(2.0)  # 12/25 holiday


def test_vix_no_lookahead():
    d = date(2026, 12, 11)
    assert E.vix_prev(d) == E.vix(date(2026, 12, 10))
    assert E.vix_est(d, float(E._daily("SPY").loc[d, "prev_close"])) == pytest.approx(E.vix(date(2026, 12, 10)))


def _errors():
    with open(os.path.join(E.DATA, "calibration_errors.csv")) as f:
        return {(r["split"], r["dte"]): r for r in csv.DictReader(f)}


def test_logged_quote_reprices_within_reported_error():
    """Held-out logged quote (date 2026-12-09 is in the holdout set): paper_trading/log.csv,
    SPY 712P 4.80/4.90 and 711P 4.53/4.68 at 10:08am ET, SPY 726.73, expiry 2026-12-18 (9 days).
    Real 1-wide mid = 4.85 - 4.605 = 0.245. Must be within the held-out 90th-percentile 1-wide error, 8-14 bucket."""
    real_mid = (4.80 + 4.90) / 2 - (4.53 + 4.68) / 2
    m = E.price_spread("SPY", 726.73, [(+1, 712, "P"), (-1, 711, "P")], WHEN, EXP)
    p90 = float(_errors()[("holdout", "8-14")]["w1_mid_p90"])
    assert abs(m["mid"] - real_mid) <= p90
    # legs within the held-out leg MAE of that bucket times 2
    leg_mae = float(_errors()[("holdout", "8-14")]["leg_mid_mae"])
    assert abs(m["legs"][0]["mid"] - 4.85) <= 2 * leg_mae


def test_data_coverage():
    d = E.load_days("SPY", "10:07")
    assert d.index[0] == date(2000, 1, 3) and d.index[-1] == date(2026, 12, 11)
    assert d.entry.notna().mean() > 0.99
    assert E.load_days("QQQ").has_intraday.sum() == 0
