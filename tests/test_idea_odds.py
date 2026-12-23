"""Tests for tools/idea_odds.py on made-up prices. No broker calls."""
import json, math, os, sys, tempfile, unittest
from datetime import datetime, timezone

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import idea_odds as I  # noqa: E402

NOW = datetime(2026, 12, 23, 16, 44, tzinfo=timezone.utc)
CALL = dict(symbol="X", kind="call", strike=13.5, expiry="2027-01-15", sell_by="2027-01-12", spot=13.255, bid=0.35, ask=0.38, earnings="none")


def bars(close, wick=0.0):
    c = np.asarray(close, float)
    return pd.DataFrame(dict(high=c * (1 + wick), low=c * (1 - wick), close=c), index=pd.bdate_range(end="2026-12-22", periods=len(c)))


class Odds(unittest.TestCase):
    def test_sessions_skip_today_and_holidays(self):
        c = I.judge(CALL, bars(np.linspace(10, 13, 1300)), NOW)
        self.assertEqual(c["sessions"], 12)                 # 12/24, 12/28 to 12/31, 1/4 to 1/8, 1/11, 1/12
        self.assertEqual((c["sale"], c["cost"]), (0.57, 38.04))
        self.assertAlmostEqual(c["iv"], 0.346, delta=0.004)

    def test_earnings_before_the_sale_day_are_refused(self):
        b = bars(np.linspace(10, 13, 1300))
        for bad in (None, "", "2027-01-12", "2027-01-05", "soon"):
            with self.assertRaises(ValueError):
                I.judge(dict(CALL, earnings=bad), b, NOW)
        self.assertEqual(I.judge(dict(CALL, earnings="2027-01-13"), b, NOW)["sessions"], 12)

    def test_flat_stock_loses_and_wild_stock_hits(self):
        flat = I.judge(CALL, bars(np.full(1300, 13.0)), NOW)
        self.assertEqual(flat["verdict"], "SKIP")
        self.assertEqual(flat["odds"]["all"][0][0], 0)
        self.assertLess(flat["odds"]["all"][0][1], -20)
        up = np.exp(np.cumsum(np.tile([0.06, -0.03], 650)) * 0.2) * 5
        call, put = (I.judge(dict(CALL, kind=k, strike=s), bars(up, 0.06), NOW) for k, s in (("call", 13.5), ("put", 13.0)))
        self.assertGreater(call["odds"]["all"][0][0], 0.99)
        self.assertGreater(put["odds"]["all no drift"][0][0], 0.9)   # a 6% daily wick reaches both sides

    def test_no_edge_is_a_skip_and_calm_stock_is_never_a_take(self):
        rng = np.random.default_rng(3)
        for _ in range(6):
            x = np.exp(np.cumsum(rng.standard_normal((1300, 13)) * 0.0234 / math.sqrt(13)).reshape(1300, 13))
            f = pd.DataFrame(dict(high=x.max(1), low=x.min(1), close=x[:, -1]), index=pd.bdate_range(end="2026-12-22", periods=1300))
            c = I.judge(CALL, f, NOW)
            self.assertEqual(c["verdict"], "SKIP")
            self.assertTrue(-12 < c["odds"]["all no drift"][0][1] < 1, c["odds"]["all no drift"])
        wild_then_calm = np.concatenate([np.exp(np.cumsum(rng.standard_normal(1220) * 0.05)), np.full(80, 1.0)])
        self.assertEqual(I.judge(CALL, bars(wild_then_calm, 0.05), NOW)["verdict"], "SKIP")

    def test_log(self):
        with tempfile.TemporaryDirectory() as d:
            f, b = bars(np.linspace(10, 13, 1300)), os.path.join(d, "b.json")
            json.dump({"data": {"results": [{"symbol": "X", "bars": [dict(begins_at=str(t.date()) + "T00:00:00Z", high_price=r.high, low_price=r.low,
                                                                          close_price=r.close) for t, r in f.iterrows()]}]}}, open(b, "w"))
            json.dump([CALL], open(os.path.join(d, "c.json"), "w"))
            for _ in range(2):
                I.main(["--cands", os.path.join(d, "c.json"), "--bars", b, "--now", "2026-12-23T16:44:00Z", "--log", os.path.join(d, "log.csv")])
            rows = open(os.path.join(d, "log.csv")).read().splitlines()
            self.assertEqual(len(rows), 3)
            self.assertEqual(len(rows[1].split(",")), len(I.LOG))


if __name__ == "__main__":
    unittest.main()
