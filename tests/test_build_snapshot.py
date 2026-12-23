"""End-to-end with a mock archive: archive -> tools/build_snapshot.py -> tools/risk_gate.py."""
import csv, gzip, json, os, sys, tempfile, unittest
from datetime import date, datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import build_snapshot as B  # noqa: E402
import risk_gate as G  # noqa: E402
from test_reconcile import HDR, OPEN, OPEN_ROW, POSITIONS, TP, TP_ROW  # noqa: E402

NOW = datetime(2026, 12, 21, 15, 30, tzinfo=timezone.utc)


def gz_csv(path, header, rows):
    with gzip.open(path, "wt", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.tmp.name
        os.makedirs(os.path.join(d, "robinhood"))
        recs = [dict(id="a", ts_utc="2026-12-21T15:29:00+00:00", tool="get_option_orders", input={},
                     output=json.dumps({"data": {"orders": [OPEN, TP]}})),
                dict(id="b", ts_utc="2026-12-21T15:29:05+00:00", tool="get_option_positions", input={},
                     output=json.dumps({"data": {"positions": POSITIONS}}))]
        with gzip.open(os.path.join(d, "robinhood", "2026-12-21.jsonl.gz"), "wt") as f:
            f.write("".join(json.dumps(r) + "\n" for r in recs))
        gz_csv(os.path.join(d, "option_quotes.csv.gz"), ["instrument_id", "updated_at", "bid_price", "ask_price"],
               [["c739", "2026-12-18T21:14:59Z", "0.54", "0.60"], ["c739", "2026-12-21T15:29:30.123456789Z", "0.27", "0.28"]])
        gz_csv(os.path.join(d, "option_instruments.csv.gz"), ["id", "symbol", "expiration_date", "type", "strike", "state"],
               [["c739", "SPY", "2026-12-31", "call", "739.0000", "active"]])
        gz_csv(os.path.join(d, "equity_quotes.csv.gz"), ["symbol", "last_trade_price", "venue_last_trade_time"],
               [["SPY", "730.10", "2026-12-21T15:29:00Z"], ["IWM", "266.00", "2026-12-21T15:29:00Z"]])
        self.ledger = os.path.join(d, "ledger.csv")
        with open(self.ledger, "w", newline="") as f:
            w = csv.writer(f); w.writerow(HDR); w.writerows([OPEN_ROW, TP_ROW])
        self.prop = {"id": "p1", "stage": "propose", "sleeve": "small", "ticker": "SPY", "expiry": "2026-12-31", "qty": 1,
                     "direction": "debit", "limit": 0.28, "take_profit": 0.42, "time_stop": "2026-12-29T15:00:00-05:00",
                     "legs": [{"right": "C", "strike": 739, "side": "long", "instrument_id": "c739"}]}

    def tearDown(self):
        self.tmp.cleanup()

    def test_snapshot_then_gate(self):
        snap = B.build(self.prop, arch_root=self.tmp.name, ledger=self.ledger, today=date(2026, 12, 21))
        self.assertEqual(snap["reconciliation"]["status"], "clean", snap["reconciliation_findings"])
        self.assertEqual(snap["quotes"]["c739"]["bid"], 0.27)              # newest quote wins
        self.assertEqual(snap["positions"][0]["sleeve"], "legacy")
        self.assertEqual(snap["spots"]["SPY"], 730.10)
        out = G.check_proposal(self.prop, snap, G.load_rules(), now=NOW)
        self.assertEqual(out["result"], "PASS", out["reasons"])

    def test_other_ticker_facts_and_partial_order_lists(self):
        d = self.tmp.name
        extra = [dict(id="c", ts_utc="2026-12-21T15:29:40+00:00", tool="get_option_orders", input={"state_group": "open"},
                      output=json.dumps({"data": {"orders": [TP]}})),            # newer, but only part of the list
                 dict(id="d", ts_utc="2026-12-21T15:28:00+00:00", tool="get_equity_fundamentals", input={"symbols": ["NU"]},
                      output=json.dumps({"data": {"results": [{"symbol": "NU", "market_date": "2026-12-21", "market_cap": "64000000000",
                                                               "average_volume_30_days": "40000000"}]}}))]
        with gzip.open(os.path.join(d, "robinhood", "2026-12-21.jsonl.gz"), "at") as f:
            f.write("".join(json.dumps(r) + "\n" for r in extra))
        gz_csv(os.path.join(d, "option_quotes.csv.gz"), ["instrument_id", "updated_at", "bid_price", "ask_price", "open_interest"],
               [["nu", "2026-12-21T15:20:00Z", "0.34", "0.37", "717"], ["nu", "2026-12-21T15:29:30Z", "0.35", "0.38", ""]])
        gz_csv(os.path.join(d, "option_instruments.csv.gz"), ["id", "symbol", "expiration_date", "type", "strike", "state"],
               [["nu", "NU", "2027-01-15", "call", "13.5000", "active"]])
        prop = dict(self.prop, ticker="NU", expiry="2027-01-15", limit=0.38, take_profit=0.57, time_stop="2027-01-12T15:00:00-05:00", earnings="2027-02-24",
                    legs=[{"right": "C", "strike": 13.5, "side": "long", "instrument_id": "nu"}])
        snap = B.build(prop, arch_root=d, ledger=self.ledger, today=date(2026, 12, 21))
        self.assertEqual(snap["reconciliation"]["status"], "clean", snap["reconciliation_findings"])
        self.assertEqual((snap["quotes"]["nu"]["ask"], snap["quotes"]["nu"]["open_interest"]), (0.38, 717.0))
        out = G.check_proposal(prop, snap, G.load_rules(), now=NOW)
        self.assertEqual(out["result"], "PASS", out["reasons"])

    def test_unreconciled_or_stale_archive_fails_the_gate(self):
        with open(self.ledger, "w", newline="") as f:                       # ledger lost the open row
            w = csv.writer(f); w.writerow(HDR); w.writerow(TP_ROW)
        snap = B.build(self.prop, arch_root=self.tmp.name, ledger=self.ledger, today=date(2026, 12, 21))
        self.assertEqual(snap["reconciliation"]["status"], "mismatch")
        self.assertEqual(G.check_proposal(self.prop, snap, G.load_rules(), now=NOW)["result"], "FAIL")
        later = datetime(2026, 12, 22, 15, 30, tzinfo=timezone.utc)        # next day: archive is a day old
        with open(self.ledger, "w", newline="") as f:
            w = csv.writer(f); w.writerow(HDR); w.writerows([OPEN_ROW, TP_ROW])
        snap = B.build(self.prop, arch_root=self.tmp.name, ledger=self.ledger, today=date(2026, 12, 22))
        out = G.check_proposal(self.prop, snap, G.load_rules(), now=later)
        self.assertEqual(out["result"], "FAIL")
        self.assertTrue(any("old" in r for r in out["reasons"]))


if __name__ == "__main__":
    unittest.main()
