"""Tests for desk/lab/gamma/gamma_check.py and build_snapshot.py.
Run: python3 -m pytest -q desk/lab/gamma/test_gamma_check.py
"""
import datetime as dt
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gamma_check as G  # noqa: E402
import build_snapshot as B  # noqa: E402

ASOF = dt.datetime(2026, 12, 11, 21, 15, tzinfo=dt.timezone.utc)
SNAP = os.path.join(HERE, "snapshots", "SPY_2026-12-11_close.csv")


def row(exp, typ, k, gamma, oi, iv=0.2):
    return dict(expiry=exp, type=typ, strike=float(k), gamma=gamma, oi=oi, iv=iv,
                bid=1.0, ask=1.1, updated="")


def test_exposure_units_and_signs():
    # gamma 0.01, OI 100, x100 shares, spot 100: 0.01*100*100*100^2*0.01 = 10,000 dollars per 1%
    assert G.exposure(0.01, 100, 100.0) == pytest.approx(10000.0)
    rows = [row("2026-12-18", "call", 105, 0.01, 100), row("2026-12-18", "put", 95, 0.01, 200)]
    out = G.compute(rows, 100.0, ASOF)
    assert out["call_gex"] == 10000 and out["put_gex"] == -20000
    assert out["net_gex"] == -10000
    assert out["net_gex_short_all"] == -30000          # dealers short everything: minus gross


def test_regime_and_vote_without_a_flip():
    puts = [row("2026-12-18", "put", k, 0.02, 500) for k in (98, 99, 100, 101)]
    out = G.compute(puts, 100.0, ASOF)
    assert out["flip"]["scenario"] is None              # all-put book never crosses zero
    assert out["regime"] == "negative" and out["gate_vote"] == "bearish"
    calls = [dict(x, type="call") for x in puts]
    out = G.compute(calls, 100.0, ASOF)
    assert out["regime"] == "positive" and out["gate_vote"] == "bullish"


def test_walls_follow_index_definition():
    rows = [row("2026-12-18", "call", 101, 0.01, 50), row("2026-12-18", "call", 103, 0.01, 300),
            row("2026-12-18", "put", 99, 0.01, 400), row("2026-12-18", "put", 97, 0.01, 100),
            row("2026-12-18", "call", 97, 0.01, 900)]       # positive strike below spot: not a call wall
    out = G.compute(rows, 100.0, ASOF)
    assert out["call_wall"] == 103.0
    assert out["put_wall"] == 99.0


def test_crossings_interpolate():
    assert G.crossings([1, 2, 3], [-1.0, 1.0, 2.0]) == [1.5]
    assert G.crossings([1, 2, 3], [-1.0, -2.0, -3.0]) == []
    assert G.nearest([90.0, 101.0, 110.0], 100.0) == 101.0
    assert G.nearest([95.0, 103.0], 100.0, prefer_within=0.02) == 103.0  # neither within 2%: nearest overall
    assert G.nearest([97.0, 101.5], 100.0, prefer_within=0.02) == 101.5


def test_three_flip_definitions_on_a_symmetric_book():
    # puts stacked below, calls above, same IV and expiry: every flip sits between 95 and 105
    rows = []
    for k, oi in [(94, 800), (96, 1000), (98, 600)]:
        rows.append(row("2026-12-18", "put", k, None, oi))
    for k, oi in [(102, 600), (104, 1000), (106, 800)]:
        rows.append(row("2026-12-18", "call", k, None, oi))
    out = G.compute(rows, 100.0, ASOF)           # gammas are filled from the rows' own IV
    assert out["n_gamma_filled"] == 6
    for name in ("cumsum", "per_strike", "scenario"):
        f = out["flip"][name]
        assert f is not None and 95 < f < 105, (name, f)
    assert out["flip"]["scenario"] == pytest.approx(100.0, abs=0.6)
    assert out["regime"] == "near_flip" and out["gate_vote"] == "abstain"
    hi = G.compute(rows, 103.0, ASOF)
    assert hi["regime_by_flip"]["scenario"] == "positive"
    lo = G.compute(rows, 97.0, ASOF)
    assert lo["regime_by_flip"]["scenario"] == "negative"


def test_missing_gamma_uses_neighbour_iv():
    rows = [row("2026-12-18", "put", 100, None, 10, iv=None), row("2026-12-18", "put", 101, 0.03, 10, iv=0.25)]
    used, filled, dropped = G.fill_missing(rows, 100.0, ASOF, G.R_DEFAULT)
    assert filled == 1 and dropped == 0
    g = [x for x in used if x["strike"] == 100.0][0]
    assert g["iv"] == 0.25 and g["gamma"] > 0


def test_expiry_times_eastern_and_half_day():
    assert G.expiry_utc("2026-12-18") == dt.datetime(2026, 12, 18, 21, 0, tzinfo=dt.timezone.utc)
    assert G.expiry_utc("2026-12-24") == dt.datetime(2026, 12, 24, 18, 0, tzinfo=dt.timezone.utc)
    assert G.expiry_utc("2026-07-17") == dt.datetime(2026, 7, 17, 20, 0, tzinfo=dt.timezone.utc)


def test_build_snapshot_joins_and_refuses_gaps(tmp_path):
    ids = tmp_path / "ids.txt"
    ids.write_text("a,2026-12-18,C,700\nb,2026-12-18,put,700\n")
    q = tmp_path / "q.json"
    q.write_text(json.dumps({"data": {"results": [
        {"quote": {"instrument_id": "a", "bid_price": "1", "ask_price": "1.1", "implied_volatility": "0.2",
                   "gamma": "0.01", "open_interest": 5, "updated_at": "2026-12-11T21:14:59.1Z"}}]}}))
    qc = tmp_path / "q.csv"
    qc.write_text("b,2.00,2.10,0.25,,7\n")
    out = tmp_path / "snap.csv"
    assert B.main(["--ids", str(ids), "--quotes", str(q), str(qc), "--out", str(out)]) == 0
    lines = out.read_text().splitlines()
    assert lines[0].split(",") == B.HEADER and len(lines) == 3
    assert B.main(["--ids", str(ids), "--quotes", str(q), "--out", str(out)]) == 1   # b has no quote


@pytest.mark.skipif(not os.path.exists(SNAP), reason="snapshot not present")
def test_dry_run_snapshot_reading():
    out = G.compute(G.load_chain(SNAP), 705.37, ASOF, "SPY")
    assert out["n_contracts"] == 438 and out["n_gamma_filled"] == 2
    assert out["regime"] == "negative"
    assert out["net_gex"] < 0 and out["put_wall"] == 700.0


def test_log_append_writes_header_once(tmp_path):
    log = tmp_path / "log.csv"
    rows = [row("2026-12-18", "put", k, 0.02, 500) for k in (98, 99, 100, 101)]
    out = G.compute(rows, 100.0, dt.datetime(2026, 12, 14, 15, 7, tzinfo=dt.timezone.utc), "SPY")
    G.append_log(str(log), out, "map_am", "snap.csv")
    G.append_log(str(log), out, "map_am", "snap.csv")
    lines = log.read_text().splitlines()
    assert lines[0].split(",") == G.LOG_HEADER and len(lines) == 3
    rec = dict(zip(G.LOG_HEADER, lines[1].split(",")))
    assert rec["date"] == "2026-12-14" and rec["time_et"] == "10:07" and rec["regime"] == "negative"
