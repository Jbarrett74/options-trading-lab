"""Tests for tools/idea_candidates.py and the --saved half of tools/idea_odds.py, on made-up pulls. No broker calls."""
import contextlib, csv, gzip, io, json, os, sys, tempfile, unittest
from datetime import date, datetime, timezone
from unittest import mock

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import idea_candidates as C  # noqa: E402
import idea_odds as I  # noqa: E402

NOW = datetime(2026, 12, 23, 20, 32, tzinfo=timezone.utc)
TODAY, EXPIRY, LAST = date(2026, 12, 23), date(2027, 1, 15), date(2027, 1, 12)


def stock(symbol, iv=0.40, rv=0.50, price=20, open_=5e5, report="20270224", size=2e10):
    cols = {"Last": price, "Market cap": size, "Implied volatility": iv, "RV20": rv, "RV60": rv + 0.02, "Option open interest": open_, "Earnings date": report}
    return {"ticker": symbol, "columns": {k: str(v) for k, v in cols.items() if v is not None}}


def bars(sessions, daily):
    r = np.tile([daily, -daily], sessions)[:sessions]
    days = pd.bdate_range(end="2026-12-22", periods=sessions)
    return pd.DataFrame({k: np.exp(np.cumsum(r)) for k in ("high", "low", "close")}, index=days)


class Archive:
    """A throwaway archive folder with the given pulls: (time, tool, input, data)."""
    def __init__(self, pulls=(), facts=()):
        self.pulls, self.facts = pulls, facts

    def __enter__(self):
        self.d = tempfile.TemporaryDirectory()
        os.mkdir(os.path.join(self.d.name, "robinhood"))
        with gzip.open(os.path.join(self.d.name, "robinhood", "2026-12-23.jsonl.gz"), "wt") as f:
            for t, tool, i, data in self.pulls:
                f.write(json.dumps({"id": "x", "ts_utc": f"2026-12-23T{t}+00:00", "tool": tool, "input": i, "output": json.dumps({"data": data})}) + "\n")
        with gzip.open(os.path.join(self.d.name, "option_instruments.csv.gz"), "wt", newline="") as f:
            w = csv.DictWriter(f, ["id", "symbol", "strike", "type", "expiration_date"])
            w.writeheader()
            w.writerows(dict(id=k, symbol=s, strike=x, type=r, expiration_date="2027-01-15") for k, s, x, r in self.facts)
        self.p = mock.patch.object(I, "ARCHIVE", self.d.name)
        self.p.start()

    def __exit__(self, *_):
        self.p.stop()
        self.d.cleanup()


def scans(rows, total=None, at="20:11:00"):
    return at, "preview_scan", {}, {"result": {"total_items": total or len(rows), "results": rows}}


class Candidates(unittest.TestCase):
    def test_expiry_and_last_sale_day(self):
        for today, want in ((TODAY, EXPIRY), (date(2027, 1, 4), date(2027, 1, 29)), (date(2027, 3, 4), date(2027, 3, 19)),
                            (date(2026, 12, 9), date(2026, 12, 31))):              # no monthly in reach, then the last session of the week
            self.assertEqual(C.expiry(today), want, today)
        self.assertEqual(I.sell_day(EXPIRY), LAST)
        self.assertEqual(I.sell_day("2026-12-31"), date(2026, 12, 28))

    def test_a_missing_or_cut_off_scan_stops(self):
        with Archive(), self.assertRaises(SystemExit):
            C.scan(NOW)
        with Archive([scans([stock("A")], total=226)]), self.assertRaises(SystemExit):
            C.scan(NOW)
        with Archive([scans([stock("A")], at="20:11:00"), scans([stock("B")], at="20:15:00"), scans([stock("C")], at="20:40:00")]):
            self.assertEqual([r["symbol"] for r in C.scan(NOW)], ["B"])             # the newest one, nothing from the future

    def test_which_stocks_are_kept(self):
        rows = [stock("OK"), stock("MOST", open_=9e5), stock("DEAR", price=41), stock("CHEAP", price=2.9), stock("SMALL", size=9.9e9), stock("NOSIZE", size=None),
                stock("XLF", iv=0.16, rv=0.18, price=55, size=None, report=None), stock("QQQM", size=None, report=None), stock("QUIET", iv=0.15, rv=0.165, price=80), stock("THIN", open_=3e5), stock("CALM", rv=0.39),
                stock("REPORTS", report="20270112"), stock("AFTER", report="2.0270113e+07"), stock("NODATE", report=None), stock("SKIPPED"), stock("OLDSKIP")]
        with Archive([scans(rows)]), tempfile.TemporaryDirectory() as d:
            log = os.path.join(d, "ideas.csv")
            with open(log, "w") as f:
                f.write("symbol,told_user\nOLDSKIP,SKIP\nSKIPPED,SKIP\n" + "X,TAKE\n" * 4)
            with mock.patch.object(C, "LOG", log):
                self.assertEqual([r["symbol"] for r in C.keep(C.scan(NOW), TODAY, EXPIRY, LAST)], ["MOST", "OK", "QUIET", "CALM", "AFTER", "NODATE", "OLDSKIP", "XLF"])

    def test_names_without_an_option_price_are_told(self):
        """12/27: seven of the ten had no price and the list did not say so."""
        q = {"results": [{"quote": {"instrument_id": "a"}}, {"error": "x"}]}
        with Archive([("20:30:00", "get_option_quotes", {}, q)], [("a", "NU", 14, "call"), ("b", "SOFI", 20, "call")]):
            self.assertEqual(C.unpriced([{"symbol": "NU"}, {"symbol": "SOFI"}, {"symbol": "NOK"}], NOW, date(2027, 1, 15)), ["SOFI", "NOK"])
            self.assertEqual(C.unpriced([{"symbol": "NU"}], NOW, date(2027, 1, 22)), ["NU"])          # a quote for another expiry, such as one we hold

    def test_rank_needs_fresh_prices_and_keeps_the_order(self):
        rows = [{"symbol": s, "iv": 0.40} for s in ("WILD", "WILDER", "CALM", "SHORT", "OLD", "NONE")]
        b = {"WILD": bars(80, 0.03), "WILDER": bars(80, 0.04), "CALM": bars(80, 0.02), "SHORT": bars(50, 0.04), "OLD": bars(80, 0.04)[:-1]}
        out = C.rank(rows, b, {}, date(2026, 12, 22))
        self.assertEqual([r["symbol"] for r in out], ["WILD", "WILDER", "CALM"])            # calm ones stay since 2026-12-27
        self.assertAlmostEqual(out[0]["ratio"], 0.03 * 252 ** 0.5 / 0.40, delta=0.05)

    def test_strikes_fit_the_limit(self):
        T = 23 / 365
        for kind, S, iv in (("call", 26.39, 0.21), ("put", 26.39, 0.21), ("call", 13.23, 0.56), ("put", 13.23, 0.56)):
            ks = [float(k) for k in C.strikes(kind, S, iv, T).split()]
            self.assertTrue(ks)
            for k in ks:
                self.assertTrue(0.15 <= float(I.price(kind, S, k, T, iv)) <= 0.55, (kind, S, k))
        self.assertEqual(C.strikes("call", 5.1, 0.05, T), "none")                   # the 4.5 costs too much and the 5 is nearly worthless


class Saved(unittest.TestCase):
    def test_saved_quotes_become_candidates(self):
        q = lambda k, bid, ask, oi=900, t="20:31:00": {"quote": {"instrument_id": k, "bid_price": str(bid), "ask_price": str(ask), "open_interest": oi, "updated_at": f"2026-12-23T{t}.123456789Z"}}
        s = lambda k, bid, ask, t="20:31:05": {"quote": {"symbol": k, "bid_price": str(bid), "ask_price": str(ask), "venue_bid_time": f"2026-12-23T{t}.5Z"}}
        facts = [("ok", "PFE", "26.0000", "put"), ("old", "PFE", "27.0000", "put"), ("dear", "PFE", "28.0000", "put"), ("wide", "PFE", "25.0000", "put"),
                 ("thin", "PFE", "24.0000", "put"), ("nobid", "PFE", "20.0000", "put"), ("iwm", "IWM", "278.0000", "call"), ("lost", "RIG", "5.0000", "call"),
                 ("late", "F", "13.0000", "call"), ("fund", "XLF", "57.0000", "call")]
        pulls = [("20:20:00", "get_option_quotes", {}, {"results": [q("ok", 0.10, 0.11, t="20:20:00")]}),
                 ("20:31:10", "get_option_quotes", {}, {"results": [q("ok", 0.30, 0.32), q("old", 0.30, 0.32, t="20:11:00"), q("dear", 0.60, 0.61), q("wide", 0.30, 0.34),
                                                                    q("thin", 0.30, 0.32, 499), q("nobid", 0, 0.01), q("iwm", 0.55, 0.56), q("lost", 0.12, 0.13),
                                                                    q("late", 0.23, 0.25), q("fund", 0.33, 0.35), q("unknown", 0.3, 0.31), {"close": {}}]}),
                 ("20:31:11", "get_equity_quotes", {}, {"results": [s("PFE", 26.38, 26.39), s("XLF", 55.48, 55.50), s("F", 12.60, 12.61, "20:25:00")]}),
                 ("20:45:00", "get_option_quotes", {}, {"results": [q("ok", 0.50, 0.52, t="20:45:00")]})]
        with Archive(pulls, facts):
            got, left = I.saved_cands(NOW)
        self.assertEqual([(c["symbol"], c["kind"], c["strike"], c["bid"], c["ask"], c["sell_by"], c["id"], c["earnings"]) for c in got],
                         [("PFE", "put", 26.0, 0.30, 0.32, "2027-01-12", "ok", None), ("XLF", "call", 57.0, 0.33, 0.35, "2027-01-12", "fund", "none")])
        self.assertAlmostEqual(got[0]["spot"], 26.385)
        self.assertEqual(sorted(x.split(" (")[1][:4] for x in left), ["cost", "gap ", "gap ", "no s", "no s", "open"])

    def test_saved_prices_are_daily_split_ones(self):
        day = lambda d, c: {"begins_at": d + "T00:00:00Z", "high_price": c, "low_price": c, "close_price": c}
        pull = lambda t, more, c: (t, "get_equity_historicals", dict({"interval": "day"}, **more), {"results": [{"symbol": "PFE", "bars": [day("2026-12-21", c), day("2026-12-22", c)]}]})
        with Archive([pull("15:00:00", {}, "26"), pull("16:00:00", {"adjustment_type": "none"}, "99"), pull("16:30:00", {"interval": "5minute"}, "98"),
                      pull("17:00:00", {"bounds": "extended"}, "97"), pull("21:00:00", {}, "96")]):
            self.assertEqual(I.saved_bars(NOW)["PFE"]["close"].tolist(), [26.0, 26.0])

    def test_nothing_saved_says_so(self):
        out = io.StringIO()
        with Archive(), contextlib.redirect_stdout(out):
            self.assertEqual(I.main(["--saved", "--now", "2026-12-23T20:32:00Z"]), 0)
        self.assertIn("nothing to judge", out.getvalue())


if __name__ == "__main__":
    unittest.main()
