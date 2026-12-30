"""Tests for tools/idea_odds.py on made-up prices. No broker calls."""
import gzip, json, math, os, sys, tempfile, unittest
from datetime import datetime, timezone
from unittest import mock

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import idea_odds as I  # noqa: E402

NOW = datetime(2026, 12, 23, 16, 44, tzinfo=timezone.utc)
CALL = dict(symbol="X", kind="call", strike=13.5, expiry="2027-01-15", sell_by="2027-01-12", spot=13.255, bid=0.35, ask=0.38, earnings="none")
REPORTS = ["2025-05-13", "2025-08-14", "2025-11-13", "2026-02-25", "2026-05-14", "2026-08-13", "2026-11-12", "2027-02-24"]


def bars(close, wick=0.0):
    c = np.asarray(close, float)
    return pd.DataFrame(dict(high=c * (1 + wick), low=c * (1 - wick), close=c), index=pd.bdate_range(end="2026-12-22", periods=len(c)))


class Odds(unittest.TestCase):
    def test_a_day_without_a_session_counts_a_fifth(self):
        at = lambda d, h=16: datetime.fromisoformat(f"{d}T{h:02d}:00:00").replace(tzinfo=I.ET)
        year = 252 + 113 * 0.2
        one = lambda a, b: I.years(a, [b])[0] * year
        self.assertAlmostEqual(one(at("2027-01-05"), at("2027-01-06")), 1)                      # a weeknight
        self.assertAlmostEqual(one(at("2027-01-08"), at("2027-01-11")), 1.4)                    # a weekend
        self.assertAlmostEqual(one(at("2026-12-31"), at("2027-01-04")), 1.6)                    # with the holiday of 1/1
        self.assertAlmostEqual(one(at("2027-01-05", 10), at("2027-01-05")), 0.25)               # the rest of today: 6 of 24 hours
        self.assertAlmostEqual(one(at("2027-01-05", 10), at("2027-01-06")), 1.25)

    def test_sessions_skip_today_and_holidays(self):
        c = I.judge(CALL, bars(np.linspace(10, 13, 1300)), NOW)
        self.assertEqual(c["sessions"], 12)                 # 12/24, 12/28 to 12/31, 1/4 to 1/8, 1/11, 1/12
        self.assertEqual((c["sale"], c["cost"]), (0.57, 38.04))
        self.assertAlmostEqual(c["iv"], 0.3526, delta=0.002)       # 0.346 while the tool still counted calendar days

    def test_christmas_week_counts_as_quiet(self):
        rng = np.random.default_rng(4)
        x = np.exp(np.cumsum(rng.standard_normal(1300) * 0.03))
        c = I.judge(CALL, bars(x, 0.01), NOW)
        self.assertEqual(c["size"], [I.QUIET] * 5 + [1.0] * 7)                                 # 12/24, 12/28 to 12/31, then January
        f, days = bars(x, 0.01), [k / 365 for k in (1, 5, 6, 7, 8, 12, 13, 14, 15, 16, 19, 20)]
        quiet, normal = (I.windows(dict(c, size=z), f, days, None, False, False) for z in (c["size"], None))
        self.assertLess(quiet[0], normal[0])                                                   # smaller moves reach the sale less often
        flat = I.windows(dict(c, size=[0.0] * 12), f, days, None, False, False)
        self.assertEqual((flat[0], flat[3]), (0, normal[3]))                                   # no moves, no sale
        july = datetime(2026, 7, 8, 16, 44, tzinfo=timezone.utc)
        g = f.set_axis(pd.bdate_range(end="2026-07-07", periods=1300))
        self.assertEqual(set(I.judge(dict(CALL, expiry="2026-07-31", sell_by="2026-07-28"), g, july)["size"]), {1.0})

    def test_no_drift_keeps_the_average_price_flat_for_a_call(self):
        """2026-12-24: taking out the average log move left wild stocks creeping up, about $15 per contract here."""
        f = bars(10 * np.exp(np.cumsum(np.random.default_rng(8).standard_normal(1300) * 0.05 + 0.002)))
        c = dict(kind="call", strike=1.0, spot=10.0, T=0.1, iv=0.5, bid=9.0, ask=9.0, sale=1e9, reported=np.zeros(1300, bool), moves=np.log(f["close"]).diff().values)
        days = [k / 252 for k in range(1, 13)]
        for scale in (False, True):
            self.assertAlmostEqual(I.windows(c, f, days, None, False, False, scale)[1], 0, delta=5)      # an option that moves dollar for dollar with the stock
        self.assertGreater(I.windows(c, f, days, None, True, False)[1], 20)                               # its own rise is still in the other version

    def test_earnings_before_the_sale_day_are_refused(self):
        b, c = bars(np.linspace(10, 13, 1300)), dict(CALL, reports=REPORTS)
        for bad in (None, "", "2027-01-12", "2027-01-05", "2026-11-12", "soon"):
            with self.assertRaises(ValueError):
                I.judge(dict(c, earnings=bad), b, NOW)
        self.assertEqual(I.judge(dict(c, earnings="2027-01-13"), b, NOW)["sessions"], 12)
        for few in (None, [], ["2026-11-12"], ["2025-05-13", "2025-08-14"], REPORTS + ["2027-01-08"]):       # none, one, old ones only, one before the sale
            with self.assertRaises(ValueError):
                I.judge(dict(CALL, earnings="2027-02-24", reports=few), b, NOW)

    def test_past_reports_are_left_out(self):
        """A stock that only moves on reports: as a fund it looks tradable, as a stock with report dates it does not."""
        r = np.zeros(1300)
        days = pd.bdate_range(end="2026-12-22", periods=1300)
        for n, d in enumerate(REPORTS[:-1]):
            for back in range(6 if n < 4 else 1):                                    # one report a quarter
                k = days.searchsorted(pd.Timestamp(d) - pd.Timedelta(days=364 * back)) + 1
                if 1 < k < 1300:
                    r[k] = 0.25
        b = bars(10 * np.exp(np.cumsum(r)))
        fund = I.judge(CALL, b, NOW)["odds"]["all"][0]
        stock = I.judge(dict(CALL, earnings="2027-02-24", reports=REPORTS), b, NOW)["odds"]["all"][0]
        self.assertGreater(fund[0], 0.15)
        self.assertEqual(stock[0], 0)
        self.assertLess(stock[3], fund[3])

    def test_one_big_day_does_not_make_a_stock_wild(self):
        z = np.random.default_rng(1).standard_normal(1300) * 0.01
        z[-8] = 0.30
        c = I.judge(CALL, bars(np.exp(np.cumsum(z))), NOW)
        self.assertLess(max(c["rv20"], c["rv60"]), 0.20)
        self.assertEqual(c["verdict"], "SKIP")

    def test_report_dates_come_from_the_newest_saved_pull(self):
        row = lambda days: json.dumps(dict(id="x", ts_utc="t", tool="get_earnings_results", input={"symbol": "NU"}, output=json.dumps(
            {"data": {"results": [{"symbol": "NU", "report": {"date": d}} for d in days] + [{"symbol": "NU", "report": None}]}}))) + "\n"
        with tempfile.TemporaryDirectory() as d:
            for name, days in (("2026-12-22", ["2026-08-13"]), ("2026-12-23", REPORTS)):
                with gzip.open(os.path.join(d, name + ".jsonl.gz"), "wt") as f:
                    f.write('{"id": "y", "ts_utc": "t", "tool": "get_equity_quotes", "input": {}, "output": "{}"}\n' + row(days))
            self.assertEqual(I.load_reports(d), {"NU": REPORTS})

    def test_a_dividend_before_expiry_comes_out_of_the_price(self):
        """2026-12-25: BMY calls looked cheap (16% against 21%) because its 12/31 dividend was ignored."""
        f = bars(13 * np.exp(np.cumsum(np.random.default_rng(3).standard_normal(1300) * 0.02)), 0.005)
        plain = I.judge(CALL, f, NOW)
        paid = I.judge(dict(CALL, dividend=("2026-12-31", 0.20)), f, NOW)
        self.assertGreater(paid["iv"], plain["iv"] + 0.02)
        self.assertLess(paid["odds"]["all no drift"][0][1], plain["odds"]["all no drift"][0][1])
        self.assertIn("$0.20 dividend on 2026-12-31 taken out", I.text(paid))
        for ex in (None, "2026-12-23", "2026-11-24", "2027-01-18"):                       # none, already out of the price, old, after expiry
            c = I.judge(dict(CALL, dividend=(ex, 0.20)), f, NOW)
            self.assertEqual((c["iv"], c["odds"]), (plain["iv"], plain["odds"]))
        put = dict(CALL, kind="put", strike=13.0)
        self.assertLess(I.judge(dict(put, dividend=("2026-12-31", 0.20)), f, NOW)["iv"], I.judge(put, f, NOW)["iv"])
        self.assertIn("dividend not checked", I.text(plain))                              # funds pay too
        self.assertNotIn("dividend", I.text(I.judge(dict(CALL, dividend=(None, 0)), f, NOW)))

    def test_a_trade_sold_today_counts_only_the_rest_of_the_day(self):
        """2026-12-26: Monday's one-day odds were too good, because a third of a normal day was over (or came overnight)."""
        f, day = bars(13 * np.exp(np.cumsum(np.random.default_rng(3).standard_normal(1300) * 0.03)), 0.005), dict(CALL, sell_by="2026-12-23")
        early, late = (I.judge(day, f, NOW.replace(hour=h, minute=m)) for h, m in ((15, 10), (20, 0)))           # 10:10am and 3pm ET
        self.assertEqual((early["sessions"], early["same_day"]), (1, True))
        self.assertAlmostEqual(early["size"][0], 0.73, places=6)
        self.assertAlmostEqual(late["size"][0], 0.27, places=6)
        self.assertLess(late["odds"]["all"][0][0], early["odds"]["all"][0][0])
        self.assertIn("sold the same day", I.text(early))
        self.assertNotIn("sold the same day", I.text(I.judge(CALL, f, NOW)))
        with self.assertRaises(ValueError):
            I.judge(day, f, NOW.replace(hour=21, minute=5))                                                       # after the close

    def test_dividends_come_from_the_newest_saved_pull(self):
        with tempfile.TemporaryDirectory() as d:
            for day, ex in (("2026-12-21", "2026-10-01"), ("2026-12-22", "2026-12-31")):
                r = dict(tool="get_equity_fundamentals", input=dict(symbols=["X", "Y"]), output=json.dumps(dict(data=dict(results=[
                    dict(symbol="X", ex_dividend_date=ex, dividend_per_share="0.635"), dict(symbol="Y", ex_dividend_date=None, dividend_per_share=None)]))))
                with gzip.open(os.path.join(d, day + ".jsonl.gz"), "wt") as f:
                    f.write(json.dumps(r) + "\n")
            self.assertEqual(I.load_dividends(d), dict(X=("2026-12-31", 0.635), Y=(None, 0.0)))

    def test_flat_stock_loses_and_wild_stock_hits(self):
        flat = I.judge(CALL, bars(np.full(1300, 13.0)), NOW)
        self.assertEqual(flat["verdict"], "SKIP")
        self.assertEqual(flat["odds"]["all"][0][0], 0)
        self.assertLess(flat["odds"]["all"][0][1], -20)
        up = np.exp(np.cumsum(np.tile([0.06, -0.03], 650)) * 0.2) * 5
        call, put = (I.judge(dict(CALL, kind=k, strike=s), bars(up, 0.06), NOW) for k, s in (("call", 13.5), ("put", 13.0)))
        self.assertGreater(call["odds"]["all"][0][0], 0.99)
        self.assertGreater(put["odds"]["all no drift"][0][0], 0.9)   # a 6% daily wick reaches both sides

    @mock.patch.object(I, "QUIET", 1.0)                                                        # the option is priced fairly for normal weeks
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

    @mock.patch.object(I, "QUIET", 1.0)                                                        # normal weeks, so only the calm-stock rule is at work
    def test_a_stock_that_calmed_down_is_not_a_take(self):
        """2026-12-23 review: years at 55% volatility and 60 calm sessions made fairly priced options look good in 18% of tries."""
        def stock(vols, seed):
            z = np.random.default_rng(seed).standard_normal((1300, 13)) * (np.asarray(vols) / math.sqrt(252 * 13))[:, None]
            x = np.cumsum(z.ravel()).reshape(1300, 13)
            full = np.column_stack([np.concatenate([[0], x[:-1, -1]]), x])
            return pd.DataFrame(dict(high=np.exp(full.max(1)), low=np.exp(full.min(1)), close=np.exp(x[:, -1])), index=pd.bdate_range(end="2026-12-22", periods=1300))
        calmed = [I.judge(CALL, stock([.55] * 1240 + [.35] * 60, s), NOW) for s in range(12)]
        self.assertTrue(any(min(v[0][1] for v in c["odds"].values()) > 0 for c in calmed))     # the old rule would have liked some of these
        self.assertEqual({c["verdict"] for c in calmed}, {"SKIP"})
        takes = [c for c in (I.judge(CALL, stock([.70] * 1300, s), NOW) for s in range(6)) if c["verdict"] == "TAKE"]
        self.assertGreaterEqual(len(takes), 4)                                                 # an option priced at half the real moves is a TAKE
        self.assertTrue(all("not an edge" in I.text(c) for c in takes))                        # and the output says what that is worth
        self.assertNotIn("not an edge", I.text(calmed[0]))

    def test_old_prices_are_refused_and_today_is_left_out(self):
        b = bars(np.linspace(10, 13, 1300))
        with self.assertRaises(ValueError):
            I.judge(CALL, b[:-1], NOW)
        today = pd.concat([b, pd.DataFrame(dict(high=[99.0], low=[1.0], close=[50.0]), index=[pd.Timestamp("2026-12-23")])])
        self.assertEqual(I.judge(CALL, today, NOW)["last_bar"], "2026-12-22")

    def test_log(self):
        with tempfile.TemporaryDirectory() as d:
            f, b = bars(np.linspace(10, 13, 1300)), os.path.join(d, "b.json")
            json.dump({"data": {"results": [{"symbol": "X", "bars": [dict(begins_at=str(t.date()) + "T00:00:00Z", high_price=r.high, low_price=r.low,
                                                                          close_price=r.close) for t, r in f.iterrows()]}]}}, open(b, "w"))
            args = ["--cands", os.path.join(d, "c.json"), "--bars", b, "--now", "2026-12-23T16:44:00Z", "--log", os.path.join(d, "log.csv")]
            for strike, more in ((13.5, []), (13.5, []), (14.0, ["--said", "SKIP"])):       # the same idea twice a day is one row
                json.dump([dict(CALL, strike=strike)], open(os.path.join(d, "c.json"), "w"))
                I.main(args + more)
            rows = open(os.path.join(d, "log.csv")).read().splitlines()
            self.assertEqual(len(rows), 3)
            self.assertEqual([len(r.split(",")) for r in rows], [len(I.LOG)] * 3)
            self.assertEqual(rows[2].split(",")[I.LOG.index("told_user")], "SKIP")


if __name__ == "__main__":
    unittest.main()
