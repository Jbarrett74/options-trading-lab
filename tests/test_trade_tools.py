"""Tests for tools/check_in.py, what_if.py, move_check.py and score_calls.py on made-up prices. No broker calls."""
import gzip, json, os, re, sys, tempfile, unittest, unittest.mock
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
        self.stock([("258.00", "2026-12-21T15:00:00Z")])
        self.ledger = os.path.join(d, "ledger.csv")
        with open(self.ledger, "w", newline="") as f:
            w = C.R.csv.writer(f); w.writerow(HDR); w.writerows([OPEN_ROW, TP_ROW])

    def stock(self, rows):
        gz_csv(os.path.join(self.tmp.name, "equity_quotes.csv.gz"), ["symbol", "last_trade_price", "venue_last_trade_time"], [["IWM", *r] for r in rows])

    def pull(self, *recs, at="2026-12-21T14:59:30+00:00"):
        """More saved calls, newer than those of setUp."""
        with gzip.open(os.path.join(self.tmp.name, "robinhood", "2026-12-21.jsonl.gz"), "at") as f:
            f.write("".join(json.dumps(dict(id="n%d" % i, ts_utc=at, tool=t, input=inp, output=json.dumps({"data": out}))) + "\n" for i, (t, inp, out) in enumerate(recs)))

    def orders(self, *orders):
        self.pull(("get_option_orders", {"account_number": "ending-8530"}, {"orders": [OPEN, *orders]}))

    def test_only_its_own_sell_order_counts(self):
        march = json.loads(json.dumps(TP)); march["id"] = "cccccccc-0"
        for l in march["legs"]:
            l["expiration_date"], l["option_id"] = "2027-03-19", "other" + l["option_id"]
        self.orders(march)
        self.assertIn("No sell order working.", C.report(AT, self.tmp.name, self.ledger))

    def test_a_sell_order_without_a_limit_does_not_crash(self):
        self.orders(dict(TP, price=None))
        self.assertIn("without a limit price", C.report(AT, self.tmp.name, self.ledger))

    def test_a_position_without_its_opening_order(self):
        self.pull(("get_option_orders", {"account_number": "ending-8530"}, {"orders": [TP]}))
        out = C.report(AT, self.tmp.name, self.ledger)
        self.assertIn("its opening order is not in the saved list", out); self.assertIn("Open risk not found, so no new trade.", out)
        self.assertNotIn("nan", out)

    def test_a_quote_from_before_the_last_session_is_too_old(self):
        self.assertNotIn("TOO OLD", C.report(datetime(2026, 12, 21, 9, 50, tzinfo=ET), self.tmp.name, self.ledger))
        evening = C.report(datetime(2026, 12, 21, 18, 0, tzinfo=ET), self.tmp.name, self.ledger)       # the quote is from 10am, the close came after it
        self.assertIn("TOO OLD", evening); self.assertNotIn("Sells for 0.60 now", evening)

    def test_a_trade_that_ran_past_expiry_is_named(self):
        self.pull(("get_option_positions", {"account_number": "ending-8530", "nonzero": True}, {"positions": []}), ("get_option_orders", {"account_number": "ending-8530"}, {"orders": [OPEN]}), at="2027-01-19T15:00:00+00:00")
        with unittest.mock.patch.object(C.R, "datetime", wraps=datetime) as d:
            d.now = lambda tz=None: datetime(2027, 1, 19, 10, 0, tzinfo=ET)
            d.fromisoformat = datetime.fromisoformat
            out = C.report(datetime(2027, 1, 19, 10, 0, tzinfo=ET), self.tmp.name, self.ledger)
        self.assertIn("NOT COUNTED ABOVE: IWM ran past its expiry on 2027-01-15 without a closing order. It cost $55.00", out)
        self.assertIn('add the "expired" row (top of tools/reconcile.py) for order aaaaaaaa', out)
        self.assertIn("DOES NOT MATCH", out)

    def test_a_losing_streak_pauses_only_its_own_week(self):
        rules = {"kill_switch": {"loss_streak": 3, "weekly_realized_loss": 120.0}}
        lost = [dict(closed_at=f"2026-12-0{d}T15:00:00Z", pnl=-10.0) for d in (1, 2, 3)]
        self.assertTrue(C.pause(lost, rules, datetime(2026, 12, 4, 12, tzinfo=ET))[0])
        self.assertEqual(C.pause(lost, rules, datetime(2026, 12, 28, 12, tzinfo=ET)), (False, 0, 3))
        self.assertTrue(C.pause([dict(closed_at="2026-12-28T15:00:00Z", pnl=-130.0)], rules, datetime(2026, 12, 28, 12, tzinfo=ET))[0])

    def test_the_last_close_on_a_weekday_evening(self):
        x = dict(day_time=datetime(2026, 12, 23, 20, 59, tzinfo=timezone.utc), day_price=734.46, close=728.70, close_date="2026-12-22")
        self.assertEqual(C.close_before(x, datetime(2026, 12, 23, 17, 39, tzinfo=ET)), (734.46, "2026-12-23"))      # Robinhood still says 728.70
        self.assertEqual(C.close_before(x, datetime(2026, 12, 23, 15, 0, tzinfo=ET)), (728.70, "2026-12-22"))
        self.assertEqual(C.close_before(dict(x, close=734.4, close_date="2026-12-23"), datetime(2026, 12, 24, 8, 0, tzinfo=ET)), (734.4, "2026-12-23"))
        noon = dict(x, day_time=datetime(2026, 12, 23, 16, 0, tzinfo=timezone.utc))                                 # a price from 11am is not the close
        self.assertEqual(C.close_before(noon, datetime(2026, 12, 23, 20, 0, tzinfo=ET)), (728.70, "2026-12-22"))

    def test_when_a_stock_price_is_too_old(self):
        """Market open: the time of the trade counts. Market shut: the time of the pull, a stock can go hours without a trade at night."""
        t = lambda *a: datetime(2026, 12, *a, tzinfo=ET)  # noqa: E731
        for trade, pull, now, old in ((t(23, 11, 0), t(23, 11, 0), t(23, 11, 20), True), (t(23, 11, 0), t(23, 11, 0), t(23, 11, 10), False),
                                      (t(23, 11, 0), t(23, 11, 0), t(23, 20, 0), True), (t(23, 15, 59), t(23, 19, 30), t(23, 20, 0), False),
                                      (t(28, 15, 45), t(28, 15, 45), t(28, 20, 0), True), (t(28, 15, 45), t(28, 15, 45), t(29, 9, 0), True),
                                      (t(27, 20, 18), t(27, 20, 18), t(27, 21, 30), True)):
            self.assertEqual(C.stale(dict(time=trade, pulled=pull), now), old, (trade, pull, now))
        self.assertIn("TOO OLD", C.report(datetime(2026, 12, 21, 18, 0, tzinfo=ET), self.tmp.name, self.ledger).split("\n")[5])

    def test_a_spread_nobody_wants_costs_no_more_than_was_paid(self):
        gz_csv(os.path.join(self.tmp.name, "option_quotes.csv.gz"), ["instrument_id", "updated_at", "bid_price", "ask_price"], [["L253", "2026-12-21T15:00:00Z", "0.00", "0.02"], ["S251", "2026-12-21T15:00:00Z", "0.00", "0.03"]])
        out = C.report(AT, self.tmp.name, self.ledger)
        self.assertIn("Sells for 0.00 now", out); self.assertIn("-$55.04 if sold", out); self.assertNotIn("-0.03", out)

    def test_a_drop_minutes_after_the_close_counts(self):
        """Reports come out within minutes of 4pm. Until 12/27 the first 20 minutes were ignored."""
        gz_csv(os.path.join(self.tmp.name, "option_quotes.csv.gz"), ["instrument_id", "updated_at", "bid_price", "ask_price"], [["L253", "2026-12-21T20:59:00Z", "4.00", "4.10"], ["S251", "2026-12-21T20:59:00Z", "3.30", "3.40"]])
        self.stock([("258.00", "2026-12-21T20:59:00Z")])
        q = dict(symbol="IWM", last_trade_price="258.00", venue_last_trade_time="2026-12-21T20:59:00Z", adjusted_previous_close="260.00", previous_close_date="2026-12-18", bid_price="244.99", ask_price="245.01",
                 last_non_reg_trade_price="245.00", venue_last_non_reg_trade_time="2026-12-21T21:10:00Z")
        self.pull(("get_equity_quotes", {"symbols": ["IWM"]}, {"results": [{"symbol": "IWM", "quote": q}]}), at="2026-12-21T21:10:30+00:00")
        self.assertIn("With the stock at 245.00 it sells for about", C.what_if(self.tmp.name, self.ledger)[0][1][0])

    def test_a_move_that_cannot_be_worked_out_is_said(self):
        self.stock([("245.00", "2026-12-20T16:00:00Z")])
        self.assertIn("is not counted in: no stock price from the time", C.report(AT, self.tmp.name, self.ledger))

    def test_the_dated_questions_name_their_trade(self):
        p = os.path.join(self.tmp.name, "S.md")
        with open(p, "w") as f:
            f.write("## 2\n**A. IWM 253/251 put spread, exp Fri. Needs a fall.**\n- ACTION: ask on Thu.\n## 5\n- ACTION: something else.\n")
        self.assertEqual(C.actions(p), ["A. IWM 253/251 put spread: ACTION: ask on Thu.", "ACTION: something else."])

    def test_the_stock_moved_after_the_option_quote(self):
        """A 12/21 quote and a stock price from 12/22: the old quote must be read with the old stock price."""
        later = dict(symbol="IWM", last_trade_price="245.00", venue_last_trade_time="2026-12-22T16:00:00Z", adjusted_previous_close="258.00", previous_close_date="2026-12-21", bid_price="244.99", ask_price="245.01")
        self.pull(("get_equity_quotes", {"symbols": ["IWM"]}, {"results": [{"symbol": "IWM", "quote": later}]}), at="2026-12-22T16:00:30+00:00")
        self.stock([("258.00", "2026-12-21T15:00:00Z"), ("245.00", "2026-12-22T16:00:00Z")])
        lines = C.what_if(self.tmp.name, self.ledger)[0][1]
        self.assertIn("with the stock at 258.00. With the stock at 245.00 it sells for about", lines[0])
        self.assertIn("+$", lines[0])                                            # IWM fell 5%, so the put spread is up
        self.stock([("245.00", "2026-12-22T16:00:00Z")])
        self.assertIn("no stock price from the time of the option quote", C.what_if(self.tmp.name, self.ledger)[0][1][0])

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
        rows = [l for l in lines if l.startswith("     ") and ("%)" in l or "no change" in l)]
        self.assertEqual(len(rows), 5)
        money = [[int(x.replace(",", "").strip("*")) for x in l[24:].split()] for l in rows]
        self.assertTrue(all(a[-1] <= b[-1] for a, b in zip(money, money[1:])), rows)      # a put spread gains when the stock falls
        self.assertGreaterEqual(min(min(m) for m in money), -55)                # never loses more than it cost
        self.assertLessEqual(max(max(m) for m in money), 55)                    # the sell order at 1.10 fills first
        self.assertTrue(any("sold at 1.10 before it gets there" in l for l in lines))
        self.assertTrue(any("to sell at 1.10" in l for l in lines))


class WhatIf(unittest.TestCase):
    LEG = dict(side="long", right="C", strike=70.0, bid=2.93, ask=3.10)

    def trade(self, **k):
        return W.Trade([dict(self.LEG, **k)], 57.11, "2027-02-19", datetime(2026, 12, 24, 13, 0, tzinfo=ET))

    def test_a_weekend_costs_less_than_two_weeknights(self):
        t = self.trade()
        close = lambda d: datetime(2027, 1, d, 16, tzinfo=ET)  # noqa: E731
        lost = lambda a, b: t.value(57.11, close(a)) - t.value(57.11, close(b))  # noqa: E731
        self.assertAlmostEqual(t.years(close(8)) - t.years(close(11)), 1.4 / 274.6, places=9)      # Friday to Monday
        self.assertAlmostEqual(t.years(close(11)) - t.years(close(12)), 1 / 274.6, places=9)
        self.assertLess(lost(8, 11), lost(11, 13))
        self.assertEqual(t.years(t.end), 0.0)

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

    def test_a_trade_in_profit_can_lose_some_first(self):
        """12/27: with the stock at 80 the break-even of a 70 call that cost 2.97 was given as 80."""
        t, day = self.trade(), datetime(2027, 1, 13, 16, 0, tzinfo=ET)
        need = t.stock_for(3.01, day, 80.0)
        self.assertTrue(58 < need < 68, need)
        self.assertLess(t.bid(need * 0.99, day), 3.01)
        p = W.Trade([dict(side="long", right="P", strike=253.0, bid=0.59, ask=0.61)], 268.09, "2027-01-15", datetime(2026, 12, 24, 13, 0, tzinfo=ET))
        need = p.stock_for(1.0, datetime(2026, 12, 31, 16, tzinfo=ET), 240.0)
        self.assertTrue(240 < need < 268, need)

    def test_a_put_far_from_the_price_still_looks_down(self):
        """Quoted 0.00/0.02 every price near by is worth 0, and the search went the wrong way: "out of reach"."""
        at = datetime(2026, 12, 28, 10, 0, tzinfo=ET)
        t = W.Trade([dict(side="long", right="P", strike=80.0, bid=0.0, ask=0.02)], 100.0, "2027-01-15", at)
        need = t.stock_for(0.34, datetime(2027, 1, 12, 16, tzinfo=ET))
        self.assertTrue(78 < need < 90, need)

    def test_a_sell_order_for_one_of_two(self):
        at, last = datetime(2027, 1, 4, 12, 0, tzinfo=ET), datetime(2027, 1, 19).date()
        t = W.Trade([dict(side="long", right="C", strike=100.0, bid=2.90, ask=3.10)], 100.0, "2027-02-19", at)
        cell = lambda sales: [int(x.strip("*").replace(",", "")) for x in next(l for l in W.table(t, 3.0, 2, last, sales) if "(+" in l)[24:].split()]  # noqa: E731
        both, one = cell(3.5), cell([(3.5, 1)])
        self.assertTrue(all(x == 100 for x in both), both)
        x = 100 * (1 + float(re.search(r"\(\+([\d.]+)%\)", next(l for l in W.table(t, 3.0, 2, last, 3.5) if "(+" in l))[1]) / 100)
        self.assertEqual(one, [round(50 - 0.04 + 100 * (t.bid(x, d) - 3.0) - 0.04) for d in W.closes(at, last)])
        self.assertTrue(any("1 of 2 sold at 3.50" in l for l in W.table(t, 3.0, 2, last, [(3.5, 1)])))
        self.assertEqual(set(cell([(1.5, 1), (3.5, 1)])), {round(-150 - 0.04 + 50 - 0.04)})      # two orders, one of them under what was paid
        self.assertEqual(sum("to sell at" in l for l in W.table(t, 3.0, 2, last, [(1.5, 1), (3.5, 1)])), 2)

    def test_a_deep_one_is_worth_what_using_it_brings(self):
        at = datetime(2026, 12, 24, 13, 0, tzinfo=ET)
        t = W.Trade([dict(side="long", right="C", strike=12.5, bid=4.40, ask=4.60)], 17.0, "2027-01-15", at)
        self.assertAlmostEqual(t.bid(18.0, datetime(2027, 1, 4, 16, tzinfo=ET)), 5.5 - 0.1, delta=0.03)
        with self.assertRaises(ValueError):                                     # worth 4.50 at once, offered at 3.10: the stock price is wrong
            W.Trade([dict(side="long", right="C", strike=12.5, bid=2.90, ask=3.10)], 17.0, "2027-01-15", at)

    def test_the_table_from_a_new_stock_price(self):
        t, at = self.trade(), datetime(2026, 12, 28, 9, 30, tzinfo=ET)
        lines = W.table(t, 2.97, 1, datetime(2027, 2, 16).date(), 4.45, 56.02, at)
        self.assertIn("stock 56.02", lines[0])
        self.assertTrue(any(l.strip().startswith("56.02 (no change)") for l in lines))
        self.assertTrue(any("+148*" in l for l in lines))
        self.assertFalse(any(re.search(r"\+(?:149|[2-9]\d\d)", l) for l in lines[2:7]), lines)      # never more than the sell order brings
        self.assertRegex(next(l for l in lines if "half of the" in l), r"is gone by \w{3} 1/\d+\.")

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


class HoldOrSell(unittest.TestCase):
    P = dict(ticker="CRWV", expiry="2027-02-19", qty=2, legs=[dict(right="C", strike=70.0, side="long")])
    NOW = datetime(2026, 12, 24, 13, 0, tzinfo=ET)

    def line(self, bid, ask, sell_at, stock=57.11, then=None):
        quote = dict(bid=bid, ask=ask, updated_at="2026-12-24T18:00:00+00:00")
        t0 = datetime(2026, 9, 1, 4, tzinfo=timezone.utc)
        bars = [dict(t=t0 + timedelta(days=i), open=57, close=57 + i % 3, high=60, low=56, volume=1) for i in range(115)]
        tr = W.Trade([dict(self.P["legs"][0], bid=bid, ask=ask)], 57.11, "2027-02-19", self.NOW)
        with unittest.mock.patch.object(C, "pulls", lambda *a: {"day": bars}), unittest.mock.patch.object(W, "start", lambda *a: (tr, stock, self.NOW, then)), \
                unittest.mock.patch.object(I, "load_reports", lambda *a: {"CRWV": ["2026-08-11", "2026-11-10", "2027-02-25"]}), unittest.mock.patch.object(I, "load_dividends", lambda *a: {}):
            return C.hold_or_sell(self.P, quote, sell_at, self.NOW, "/nowhere")

    def test_the_target_is_already_reached(self):
        out = self.line(4.60, 4.80, 4.45)
        self.assertIn("already sells for 4.60", out); self.assertNotIn("nan", out)
        night = self.line(2.93, 3.10, 4.45, 75.0, 11.0)                          # an estimate from the night is not a sale
        self.assertIn("should sell for about 11.00", night); self.assertIn("nothing is sold yet", night); self.assertNotIn("already", night)

    def test_the_odds_follow_the_stock(self):
        chance = lambda s: int(re.search(r"about (\d+)% of the time", s)[1])  # noqa: E731
        a, b = self.line(2.93, 3.10, 4.45), self.line(2.93, 3.10, 4.45, 56.02, 2.40)
        self.assertIn("for one of 2", a)
        self.assertTrue(60 < chance(a) < 72 and 48 < chance(b) < 60, (a, b))      # a fair option gets to a price about as often as its own price over that one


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

    def test_no_last_close_means_not_found(self):
        q = {"NVDA": dict(price=141.0, time=datetime(2026, 12, 28, 1, tzinfo=timezone.utc), pulled=datetime(2026, 12, 28, 1, 4, tzinfo=timezone.utc), regular=False, close=None, close_date=None, bid=None, ask=None, day_price=None, day_time=None)}
        with unittest.mock.patch.object(M.C, "last_equity", lambda *a: q):
            out = M.report("NVDA", others=(), now=datetime(2026, 12, 28, 1, 5, tzinfo=timezone.utc))
        self.assertIn("Last close: not found", out); self.assertNotIn("0.0 of a normal day", out)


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
                with self.assertRaises(SystemExit):
                    S.main(args[:6] + ["2027-01-01", "open", "closed that day"], p, now)
                for day in ("12/29/2026", "Dec 29 2026", "20261229"):                             # a day the file cannot sort or find again
                    with self.assertRaises(SystemExit):
                        S.main(args[:6] + [day, "open", "news"], p, now)
                self.assertEqual(S.main(["--exit", "NVDA", "2026-12-28", "140.40"], p, now), 2)   # it is still Sunday in New York
                now += timedelta(hours=14)
                self.assertEqual(S.main(["--exit", "NVDA", "2026-12-28", "0"], p, now), 2)
                for when in ("open", "lunch"):                                                    # it is 10am: the open is known, lunch is no price
                    with self.assertRaises(SystemExit):
                        S.main(args[:6] + ["2026-12-28", when, "too late"], p, now)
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
