"""More tests for tools/idea_odds.py: open trades, fair odds, bet size and plans from closing prices. Its own file so that it runs beside the others."""
import io, os, sys, unittest
from datetime import datetime, timezone
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_idea_odds import CALL, NOW, I, bars  # noqa: E402


class Plans(unittest.TestCase):
    def test_a_working_sell_order_replaces_the_50_percent_target(self):
        b = bars(13 * np.exp(np.cumsum(np.random.default_rng(3).standard_normal(1300) * 0.02)), 0.005)
        c = I.judge(dict(CALL, sell_at=0.80), b, NOW)
        self.assertEqual(c["sale"], 0.80)
        self.assertLess(c["odds"]["all"][0][0], I.judge(CALL, b, NOW)["odds"]["all"][0][0])      # a higher target is reached less often

    def test_fair_odds_need_no_view_and_no_past(self):
        c = I.judge(CALL, bars(13 * np.exp(np.cumsum(np.random.default_rng(3).standard_normal(1300) * 0.02))), NOW)
        hit, rest = I.fair_chance(c, c["days"])
        self.assertTrue(0.3 < hit < 0.6, hit)
        self.assertAlmostEqual(hit * c["sale"] + (1 - hit) * rest, (c["bid"] + c["ask"]) / 2, delta=0.03)  # a fair option is worth its price

    def test_bet_size_is_zero_for_a_loser(self):
        def size(hit, loss):
            return I.bet_size(dict(CALL, sale=0.57, worst=(hit, 0.0, loss, 500)))                # wins $18.92, loses the rest of the time
        self.assertEqual(size(0.50, -25.0), 0)
        self.assertAlmostEqual(size(0.70, -25.0), 100 * (0.70 - 0.30 * 25 / 18.92) / 2, places=6)  # half of p - q x loss / win
        self.assertIsNone(size(1.0, -25.0))
        self.assertIn("0% of the account", I.text(I.judge(CALL, bars(np.linspace(13, 13.2, 1300)), NOW)))

    def test_an_empty_bid_is_no_price(self):
        """12/27: a stock bid of 0 next to an ask of 13.30 gave a stock price of 6.65."""
        q = dict(instrument_id="x", updated_at=NOW.isoformat(), bid_price="0.35", ask_price="0.38", open_interest=900)
        s = dict(symbol="NU", bid_price="0.000000", ask_price="13.300000", venue_bid_time=NOW.isoformat(), last_trade_price="13.29")
        saved = lambda tool, now: [(None, None, {"results": [{"quote": s if tool == "get_equity_quotes" else q}]})]  # noqa: E731
        facts = "id,symbol,expiration_date,type,strike,state\nx,NU,2027-01-15,call,14.0,active\n"
        with mock.patch.object(I, "saved", saved), mock.patch.object(I.gzip, "open", lambda *a, **k: io.StringIO(facts)):
            self.assertEqual(I.saved_cands(NOW), ([], ["NU 14 call (no stock price from that time)"]))
            s["bid_price"] = "13.280000"
            self.assertEqual(I.saved_cands(NOW)[0][0]["spot"], 13.29)

    def test_closing_plan_cannot_be_logged_or_used_in_market_hours(self):
        late = "2026-12-24T23:00:00-05:00"
        for args in (["--saved", "--closing", "--log", "x.csv", "--now", late], ["--cands", "x.json", "--closing", "--now", late], ["--saved", "--closing", "--now", "2026-12-23T11:00:00-05:00"]):
            with self.assertRaises(SystemExit) as e, mock.patch("sys.stderr"):
                I.main(args)
            self.assertTrue(e.exception.code, args)
        is_open, close = I.last_close(datetime(2026, 12, 25, 3, tzinfo=timezone.utc))
        self.assertEqual((is_open, close.astimezone(I.ET).strftime("%m-%d %H:%M")), (False, "12-24 13:00"))   # early close


if __name__ == "__main__":
    unittest.main()
