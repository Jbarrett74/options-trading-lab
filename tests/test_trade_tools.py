"""Tests for tools/check_in.py, what_if.py, move_check.py and score_calls.py on made-up prices. No broker calls."""
import gzip, json, os, sys, tempfile, unittest, unittest.mock
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tests")]
import check_in as C  # noqa: E402
import idea_odds as I  # noqa: E402
import move_check as M  # noqa: E402
import score_calls as S  # noqa: E402
import what_if as W  # noqa: E402
from test_build_snapshot import gz_csv  # noqa: E402
from test_reconcile import HDR, OPEN, OPEN_ROW, POSITIONS, TP, TP_ROW  # noqa: E402

ET = C.ET
AT = datetime(2026, 12, 21, 10, 0, tzinfo=ET)


class Archive(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        d = self.tmp.name
        os.makedirs(os.path.join(d, "robinhood"))
        quote = dict(symbol="IWM", last_trade_price="258.00", venue_last_trade_time="2026-12-21T15:00:00Z", adjusted_previous_close="260.00", previous_close_date="2026-12-18", bid_price="257.99", ask_price="258.01")
        recs = [("get_option_orders", {"account_number": "ending-8530"}, {"orders": [OPEN, TP]}), ("get_option_positions", {"account_number": "ending-8530", "nonzero": True}, {"positions": POSITIONS}),
                ("get_equity_quotes", {"symbols": ["IWM"]}, {"results": [{"symbol": "IWM", "quote": quote}]})]
        with gzip.open(os.path.join(d, "robinhood", "2026-12-21.jsonl.gz"), "wt") as f:
            f.write("".join(json.dumps(dict(id=str(i), ts_utc="2026-12-21T14:59:00+00:00", tool=t, input=inp, output=json.dumps({"data": out}))) + "\n" for i, (t, inp, out) in enumerate(recs)))
        gz_csv(os.path.join(d, "option_quotes.csv.gz"), ["instrument_id", "updated_at", "bid_price", "ask_price"], [["L253", "2026-12-21T15:00:00Z", "4.00", "4.10"], ["S251", "2026-12-21T15:00:00Z", "3.30", "3.40"]])
        gz_csv(os.path.join(d, "option_instruments.csv.gz"), ["id", "symbol", "expiration_date", "type", "strike", "state"], [["L253", "IWM", "2027-01-15", "put", "253.0000", "active"], ["S251", "IWM", "2027-01-15", "put", "251.0000", "active"]])
        self.ledger = os.path.join(d, "ledger.csv")
        with open(self.ledger, "w", newline="") as f:
            w = C.R.csv.writer(f); w.writerow(HDR); w.writerows([OPEN_ROW, TP_ROW])

    def test_check_in_says_what_it_sells_for(self):
        out = C.report(AT, self.tmp.name, self.ledger)
        self.assertIn("Market OPEN", out)
        self.assertIn("Sells for 0.60 now, middle 0.700", out)                 # 4.00 bid less 3.40 ask, never the middle
        self.assertIn("+$4.92 if sold", out)                                    # (0.60 - 0.55) x 100 less $0.08 fees
        self.assertIn("Sell order working at 1.10 (bbbbbbbb), 83% above", out)
        self.assertIn("Open risk $55.04 against a $200 limit. Room for $144.96 more.", out)
        self.assertIn("matches", out)
        old = C.report(AT + timedelta(hours=3), self.tmp.name, self.ledger)     # a price from the morning is not the price now
        self.assertIn("HOURS AGO", old); self.assertIn("TOO OLD", old)

    def test_check_in_needs_every_leg(self):
        gz_csv(os.path.join(self.tmp.name, "option_quotes.csv.gz"), ["instrument_id", "updated_at", "bid_price", "ask_price"], [["L253", "2026-12-21T15:00:00Z", "4.00", "4.10"]])
        out = C.report(AT, self.tmp.name, self.ledger)
        self.assertIn("Price: not found", out); self.assertIn("not found, a price is missing", out)

    def test_the_calls_to_make(self):
        out = C.calls(self.tmp.name)
        self.assertIn("updated_at_gte 2026-12-21T14:49:00Z", out)               # ten minutes before the list was last right
        self.assertIn("L253, S251", out); self.assertIn("IWM, SPY", out)

    def test_what_if_for_an_open_spread(self):
        name, lines = C.what_if(self.tmp.name, self.ledger)[0]
        self.assertEqual(name, "IWM 253/251 put spread, expires 2027-01-15")
        rows = [l for l in lines if "%)" in l and l.startswith("    ") or "no change" in l]
        self.assertEqual(len(rows), 5)
        money = [[int(x.replace(",", "")) for x in l[24:].split()] for l in rows]
        self.assertTrue(all(a[-1] <= b[-1] for a, b in zip(money, money[1:])), rows)      # a put spread gains when the stock falls
        self.assertGreaterEqual(min(min(m) for m in money), -55)                # never loses more than it cost
        self.assertLessEqual(max(max(m) for m in money), 145)
        self.assertTrue(any("to sell at 1.10" in l for l in lines))


class WhatIf(unittest.TestCase):
    LEG = dict(side="long", right="C", strike=70.0, bid=2.93, ask=3.10)

    def trade(self, **k):
        return W.Trade([dict(self.LEG, **k)], 57.11, "2027-02-19", datetime(2026, 12, 24, 13, 0, tzinfo=ET))

    def test_today_gives_todays_price(self):
        t = self.trade()
        self.assertAlmostEqual(t.bid(57.11, t.at), 2.93, places=3)
        self.assertAlmostEqual(t.vols[0], 0.798, delta=0.03)                    # Robinhood said 79.8% for this quote

    def test_same_price_as_our_own_model(self):
        for right, kind in (("C", "call"), ("P", "put")):
            for s, k, y, v in ((57, 70, .15, .8), (13.4, 14, .05, .35), (268, 253, .06, .2)):
                self.assertAlmostEqual(W.model(right, s, k, y, v), max(float(I.price(kind, s, k, y, v)), max(k - s, 0) if right == "P" else 0), places=6)

    def test_time_costs_money_and_the_end_is_what_it_is_worth(self):
        t = self.trade()
        a, b = t.bid(57.11, t.at + timedelta(days=20)), t.bid(57.11, t.at + timedelta(days=50))
        self.assertTrue(2.93 > a > b >= 0)
        self.assertAlmostEqual(t.bid(80, t.end), 10 - 0.085, places=6)          # used at expiry, less half the gap
        self.assertEqual(t.bid(60, t.end), 0)
        need = t.stock_for(4.45, t.at + timedelta(days=20))
        self.assertGreaterEqual(t.bid(need, t.at + timedelta(days=20)), 4.45)
        self.assertLess(t.bid(need - 0.3, t.at + timedelta(days=20)), 4.45)
        self.assertIsNone(t.stock_for(1000, t.at))

    def test_a_dividend_comes_out_once(self):
        leg, at = dict(side="long", right="C", strike=8.0, bid=0.26, ask=0.28), datetime(2026, 12, 24, 13, 0, tzinfo=ET)
        t = W.Trade([leg], 8.225, "2027-01-15", at, ("2026-12-31", 0.12))
        self.assertAlmostEqual(t.bid(8.225, at), 0.26, places=3)
        self.assertEqual((t.due(at), t.due(datetime(2026, 12, 31, 16, tzinfo=ET))), (0.12, 0.0))
        self.assertGreater(t.vols[0], W.Trade([leg], 8.225, "2027-01-15", at).vols[0])

    def test_a_bad_quote_is_refused(self):
        with self.assertRaises(ValueError):
            W.Trade([dict(self.LEG, bid=0.0, ask=0.0)], 57.11, "2027-02-19", datetime(2026, 12, 24, 13, tzinfo=ET))

    def test_dates_end_on_the_last_sell_day(self):
        at = datetime(2026, 12, 24, 13, 0, tzinfo=ET)                           # the close itself is not a day to come
        d = [str(t.astimezone(ET).date()) for t in W.closes(at, I.sell_day("2027-01-15"))]
        self.assertEqual((len(d), d[-1]), (3, "2027-01-12"))
        self.assertNotIn("2026-12-24", d)
        self.assertEqual(W.closes(at, datetime(2026, 12, 23).date()), [])


class Moves(unittest.TestCase):
    def test_counts_the_same_direction_only(self):
        d0 = datetime(2026, 1, 5, tzinfo=timezone.utc)
        day = [dict(t=d0 + timedelta(days=i), open=o, close=c, high=max(o, c), low=min(o, c)) for i, (o, c) in enumerate([(100, 100), (101, 102), (103, 101), (100, 99), (99, 100)])]
        n, on, mean, lo, hi = M.after_gap(day, 0.01)                            # gaps: +1.0%, +0.98%, -0.99%, 0
        self.assertEqual((n, on), (2, 1))
        self.assertEqual(M.after_gap(day, -0.01)[:2], (1, 1))

    def test_what_is_left_of_the_first_move(self):
        t = datetime(2026, 12, 27, 21, tzinfo=timezone.utc)
        bars = [dict(t=t + timedelta(minutes=5 * i), high=h, low=l, close=c) for i, (h, l, c) in enumerate([(100, 100, 100), (102, 100, 101), (101, 100, 100.5)])]
        p, hi, lo, last, left = M.since_news(bars, t + timedelta(minutes=5), 100.5, t + timedelta(minutes=30))
        self.assertEqual((p, hi, lo, last, left), (100, 102, 100, 100.5, 25))
        self.assertIsNone(M.since_news(bars, t, 100.5, t))                      # no price from before the news


class Calls(unittest.TestCase):
    def test_right_wrong_and_flat(self):
        self.assertEqual([S.judge("up", 100, p)[1] for p in (101, 100.4, 99, 97)], ["right", "flat", "wrong", "badly wrong"])
        self.assertEqual([S.judge("down", 100, p)[1] for p in (101, 99)], ["wrong", "right"])

    def test_a_call_is_written_before_it_is_judged(self):
        with tempfile.TemporaryDirectory() as d:
            p, now = os.path.join(d, "calls.csv"), datetime(2026, 12, 28, 2, tzinfo=timezone.utc)
            args = ["--add", "nvda", "up", "142.65", "141.83", "last close", "2026-12-28", "open", "news"]
            with open(os.devnull, "w") as null, unittest.mock.patch("sys.stdout", null), unittest.mock.patch("sys.stderr", null):
                self.assertEqual(S.main(args, p, now), 0)
                with self.assertRaises(SystemExit):
                    S.main(args, p, now + timedelta(days=2))                    # the day is over, so it is not a call any more
                self.assertEqual(S.main(["--exit", "NVDA", "2026-12-29", "140"], p, now), 2)
                self.assertEqual(S.main(["--exit", "NVDA", "2026-12-28", "140.40"], p, now), 0)
                self.assertEqual(S.main(["--exit", "NVDA", "2026-12-28", "150"], p, now), 2)      # judged once, not until it fits
            r = S.read(p)
            self.assertEqual((len(r), r[0]["said_date"], r[0]["said_et"], r[0]["result"], r[0]["move_pct"]), (1, "2026-12-27", "21:00", "wrong", "-1.01"))
            self.assertIn("0 right, 1 wrong (0 badly), 0 flat, 0 open", S.summary(r, "2026-12-28"))

    def test_the_real_file_reads(self):
        for r in S.read():
            self.assertIn(r["call"], ("up", "down")); self.assertEqual(set(r), set(S.COLS))


if __name__ == "__main__":
    unittest.main()
