"""Tests for tools/risk_gate.py (mock data only, no broker calls).  Run: python3 -m pytest -q tests"""
import copy, json, os, sys, tempfile, unittest
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import risk_gate as G  # noqa: E402

NOW = datetime(2026, 12, 21, 15, 30, tzinfo=timezone.utc)          # Monday 10:30am ET, market open
SAT = datetime(2026, 12, 19, 20, 55, tzinfo=timezone.utc)          # Saturday
FRESH = "2026-12-21T15:29:50Z"


def rules():
    with open(os.path.join(ROOT, "paper_trading", "real_rules.json")) as f:
        return json.load(f)


def iwm_position(sleeve="legacy"):
    return {"id": "IWM-253-251P", "ticker": "IWM", "expiry": "2027-01-15", "qty": 1, "net_debit": 0.55, "sleeve": sleeve,
            "legs": [{"right": "P", "strike": 253, "side": "long"}, {"right": "P", "strike": 251, "side": "short"}]}


def snapshot(**kw):
    s = {"as_of": FRESH, "spots": {"SPY": 727.32, "IWM": 266.79},
         "positions": [iwm_position()],
         "working_orders": [{"id": "6b217f14", "ticker": "IWM", "effect": "close", "qty": 1}],
         "closed_trades": [{"closed_at": "2026-11-16T17:55:54Z", "ticker": "SPY", "pnl": 43.84},
                           {"closed_at": "2026-12-03T18:15:15Z", "ticker": "SPY", "pnl": -28.04},
                           {"closed_at": "2026-12-08T17:43:39Z", "ticker": "NVDA", "pnl": -76.04}],
         "quotes": {"c739": {"bid": 3.10, "ask": 3.14, "updated_at": FRESH},
                    "c740": {"bid": 2.84, "ask": 2.88, "updated_at": FRESH},
                    "c734": {"bid": 6.74, "ask": 6.86, "updated_at": FRESH},
                    "c735": {"bid": 6.28, "ask": 6.35, "updated_at": FRESH}},
         "reconciliation": {"status": "clean", "as_of": FRESH}}
    s.update(kw)
    return s


def proposal(**kw):
    p = {"id": "2026-12-21-SPY-739-740C", "stage": "propose", "sleeve": "small", "ticker": "SPY",
         "expiry": "2026-12-31", "qty": 1, "direction": "debit", "limit": 0.28, "take_profit": 0.42,
         "time_stop": "2026-12-29T15:00:00-05:00",
         "legs": [{"right": "C", "strike": 739, "side": "long", "instrument_id": "c739"},
                  {"right": "C", "strike": 740, "side": "short", "instrument_id": "c740"}]}
    p.update(kw)
    return p


def small_cap(dollars):
    """The live rules with the small-trade cap pinned, so these tests do not move when the real cap does."""
    r = rules()
    r["sleeves"]["small"]["max_loss"] = float(dollars)
    return r


def p734(**kw):
    d = dict(id="2026-12-19-SPY-734-735C", expiry="2027-01-08", limit=0.49, take_profit=0.74,
             time_stop="2027-01-07T15:00:00-05:00",
             legs=[{"right": "C", "strike": 734, "side": "long", "instrument_id": "c734"},
                   {"right": "C", "strike": 735, "side": "short", "instrument_id": "c735"}])
    d.update(kw)
    return proposal(**d)


class StructureRisk(unittest.TestCase):
    def test_debit_call_spread(self):
        ml, bounded, fees = G.structure_risk([{"right": "C", "strike": 734, "side": "long"},
                                              {"right": "C", "strike": 735, "side": "short"}], 0.49, 1, 0.04)
        self.assertAlmostEqual(ml, 49.08, places=6)
        self.assertTrue(bounded)
        self.assertAlmostEqual(fees, 0.08)

    def test_credit_put_spread(self):
        ml, bounded, _ = G.structure_risk([{"right": "P", "strike": 700, "side": "short"},
                                           {"right": "P", "strike": 699, "side": "long"}], -0.30, 1, 0.04)
        self.assertAlmostEqual(ml, 70.08, places=6)
        self.assertTrue(bounded)

    def test_naked_call_unbounded(self):
        _, bounded, _ = G.structure_risk([{"right": "C", "strike": 700, "side": "short"}], -1.0, 1, 0.04)
        self.assertFalse(bounded)

    def test_iron_condor(self):
        legs = [{"right": "P", "strike": 690, "side": "long"}, {"right": "P", "strike": 691, "side": "short"},
                {"right": "C", "strike": 760, "side": "short"}, {"right": "C", "strike": 761, "side": "long"}]
        ml, bounded, _ = G.structure_risk(legs, -0.40, 1, 0.04)
        self.assertTrue(bounded)
        self.assertAlmostEqual(ml, 60.16, places=6)


class Gate(unittest.TestCase):
    def run_gate(self, p, s=None, r=None, now=NOW, root=ROOT):
        return G.check_proposal(p, s or snapshot(), r or rules(), now=now, root=root)

    def test_small_trade_passes(self):
        out = self.run_gate(proposal())
        self.assertEqual(out["result"], "PASS", out["reasons"])
        self.assertAlmostEqual(out["numbers"]["max_loss"], 28.08)
        self.assertAlmostEqual(out["numbers"]["open_risk_after"], 55.08 + 28.08, places=2)
        self.assertEqual(out["numbers"]["loss_streak"], 2)

    def test_734_fails_small_cap(self):
        out = self.run_gate(p734(), r=small_cap(30))
        self.assertEqual(out["result"], "FAIL")
        self.assertTrue(any("small-trade cap" in r for r in out["reasons"]), out["reasons"])

    def test_single_call_stops_at_the_60_dollar_limit(self):
        """2026-12-22: small trades may use the full $60 per trade. A 0.59 call fits, a 0.60 call is $60.04 with the fee."""
        for limit, want in ((0.59, "PASS"), (0.60, "FAIL")):
            p = proposal(limit=limit, take_profit=round(limit * 1.5 + 1e-9, 2),
                         legs=[{"right": "C", "strike": 739, "side": "long", "instrument_id": "c739"}])
            s = snapshot()
            s["quotes"]["c739"] = {"bid": limit - 0.01, "ask": limit + 0.01, "updated_at": FRESH}
            out = self.run_gate(p, s=s)
            self.assertEqual(out["result"], want, (limit, out["reasons"]))
            self.assertAlmostEqual(out["numbers"]["max_loss"], limit * 100 + 0.04, places=2)

    def test_recorded_override_applies_and_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "paper_trading"))
            with open(os.path.join(d, "paper_trading", "real_rules.md"), "w") as f:
                f.write("Override OVR-2026-12-21-01: the user allowed $50 for the 734/735 only.\n")
            r = small_cap(30)
            r["overrides"] = [{"id": "OVR-2026-12-21-01", "path": "sleeves.small.max_loss", "value": 50,
                               "proposal_id": "2026-12-19-SPY-734-735C", "approved_quote": "yes, 50 for that one",
                               "approved_at": "2026-12-21T15:00:00Z", "recorded_in": "paper_trading/real_rules.md"}]
            out = self.run_gate(p734(), r=r, root=d)
            self.assertEqual(out["result"], "PASS", out["reasons"])
            self.assertEqual(len(out["overrides"]), 1)

    def test_override_not_written_down_fails(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "paper_trading"))
            open(os.path.join(d, "paper_trading", "real_rules.md"), "w").close()
            r = small_cap(30)
            r["overrides"] = [{"id": "OVR-X", "path": "sleeves.small.max_loss", "value": 50,
                               "proposal_id": "2026-12-19-SPY-734-735C", "approved_quote": "ok",
                               "approved_at": "2026-12-21T15:00:00Z", "recorded_in": "paper_trading/real_rules.md"}]
            out = self.run_gate(p734(), r=r, root=d)
            self.assertEqual(out["result"], "FAIL")
            self.assertTrue(any("not written" in x for x in out["reasons"]))

    def test_hard_limits_cannot_be_overridden(self):
        r = rules()
        r["overrides"] = [{"id": "OVR-Y", "path": "per_trade_max_loss", "value": 100, "proposal_id": proposal()["id"],
                           "approved_quote": "ok", "approved_at": "2026-12-21T15:00:00Z",
                           "recorded_in": "paper_trading/real_rules.md"}]
        out = self.run_gate(proposal(), r=r)
        self.assertEqual(out["result"], "FAIL")

    def test_stale_quotes_fail_at_propose_and_draft_never_passes(self):
        s = snapshot()
        for q in s["quotes"].values():
            q["updated_at"] = "2026-12-18T21:15:00Z"
        out = self.run_gate(proposal(), s=s)
        self.assertEqual(out["result"], "FAIL")
        self.assertTrue(any("old" in x for x in out["reasons"]))
        out = self.run_gate(proposal(stage="draft"), s=s)
        self.assertEqual(out["result"], "DRAFT")

    def test_market_closed(self):
        s = snapshot(as_of="2026-12-19T20:54:00Z", reconciliation={"status": "clean", "as_of": "2026-12-19T20:54:00Z"})
        for q in s["quotes"].values():
            q["updated_at"] = "2026-12-19T20:54:00Z"
        out = self.run_gate(proposal(), s=s, now=SAT)
        self.assertEqual(out["result"], "FAIL")
        self.assertTrue(any("market not open" in x for x in out["reasons"]))

    def test_missing_inputs_fail_closed(self):
        s = snapshot()
        del s["closed_trades"]
        self.assertEqual(self.run_gate(proposal(), s=s)["result"], "FAIL")
        s = snapshot(quotes={})
        self.assertEqual(self.run_gate(proposal(), s=s)["result"], "FAIL")
        s = snapshot(reconciliation={"status": "mismatch", "as_of": FRESH})
        self.assertEqual(self.run_gate(proposal(), s=s)["result"], "FAIL")
        self.assertEqual(G.check_proposal(proposal(), None, rules(), now=NOW)["result"], "FAIL")

    def test_loss_streak_pause_ends_with_the_week(self):
        """Three losses in a row pause new trades for the rest of that week, not forever."""
        old = [{"closed_at": d + "T17:00:00Z", "ticker": "SPY", "pnl": -10.0} for d in ("2026-12-15", "2026-12-16", "2026-12-17")]
        out = G.check_proposal(proposal(), snapshot(closed_trades=old), rules(), now=NOW)
        self.assertEqual(out["numbers"]["loss_streak"], 3)
        self.assertFalse(any("losses in a row" in r for r in out["reasons"]), out["reasons"])
        self.assertTrue(any("pause is over" in w for w in out["warnings"]))
        this_week = old[:2] + [{"closed_at": "2026-12-21T14:45:00Z", "ticker": "SPY", "pnl": -10.0}]
        out = G.check_proposal(proposal(), snapshot(closed_trades=this_week), rules(), now=NOW)
        self.assertTrue(any("3 losses in a row" in r for r in out["reasons"]))

    def test_loss_streak_and_weekly_kill_switch(self):
        s = snapshot()
        s["closed_trades"].append({"closed_at": "2026-12-21T14:35:00Z", "ticker": "SPY", "pnl": -10.0})   # third loss, this week
        out = self.run_gate(proposal(), s=s)
        self.assertTrue(any("losses in a row" in x for x in out["reasons"]), out["reasons"])
        # week-to-date realized: -119.50 is under the $120 line, -120.00 trips it (rule: "$120 realized loss")
        base = [{"closed_at": "2026-12-21T14:40:00Z", "ticker": "SPY", "pnl": 5.0},
                {"closed_at": "2026-12-21T15:00:00Z", "ticker": "SPY", "pnl": -60.0},
                {"closed_at": "2026-12-21T15:10:00Z", "ticker": "SPY", "pnl": 1.0},
                {"closed_at": "2026-12-21T15:20:00Z", "ticker": "QQQ", "pnl": -66.0}]
        s = snapshot()
        s["closed_trades"] += base + [{"closed_at": "2026-12-21T15:25:00Z", "ticker": "IWM", "pnl": 0.5}]
        out = self.run_gate(proposal(), s=s)
        self.assertAlmostEqual(out["numbers"]["week_realized"], -119.5)
        self.assertFalse(any("kill switch" in x for x in out["reasons"]), out["reasons"])
        s = snapshot()
        s["closed_trades"] += base + [{"closed_at": "2026-12-21T15:25:00Z", "ticker": "IWM", "pnl": 0.0}]
        out = self.run_gate(proposal(), s=s)
        self.assertAlmostEqual(out["numbers"]["week_realized"], -120.0)
        self.assertTrue(any("kill switch" in x for x in out["reasons"]), out["reasons"])
        # last week's losses do not count toward this week
        s = snapshot()
        s["closed_trades"].append({"closed_at": "2026-12-18T20:00:00Z", "ticker": "SPY", "pnl": 10.0})
        s["closed_trades"].append({"closed_at": "2026-12-18T20:30:00Z", "ticker": "SPY", "pnl": -150.0})
        out = self.run_gate(proposal(), s=s)
        self.assertEqual(out["numbers"]["week_realized"], 0)

    def test_naked_and_unlisted_and_calendar(self):
        out = self.run_gate(proposal(direction="credit", limit=1.0, legs=[{"right": "C", "strike": 739, "side": "short", "instrument_id": "c739"}]))
        self.assertEqual(out["result"], "FAIL")
        out = self.run_gate(proposal(direction="credit", limit=1.0, legs=[{"right": "P", "strike": 700, "side": "short", "instrument_id": "c739"}]))
        self.assertTrue(any("naked short put" in x for x in out["reasons"]), out["reasons"])
        out = self.run_gate(proposal(ticker="NVDA"))                       # a spread, with no size or volume on file
        self.assertTrue(any("only one bought call or put" in x for x in out["reasons"]), out["reasons"])
        self.assertTrue(any("size and volume" in x for x in out["reasons"]), out["reasons"])
        legs = copy.deepcopy(proposal()["legs"])
        legs[1]["expiry"] = "2027-01-08"
        self.assertEqual(self.run_gate(proposal(legs=legs))["result"], "FAIL")

    def test_total_open_risk(self):
        s = snapshot()
        s["positions"].append({"id": "big", "ticker": "SPY", "expiry": "2027-01-15", "qty": 3, "net_debit": 0.50,
                               "sleeve": "legacy", "legs": [{"right": "C", "strike": 750, "side": "long"},
                                                            {"right": "C", "strike": 751, "side": "short"}]})
        out = self.run_gate(proposal(), s=s)
        self.assertTrue(any("total open risk" in x for x in out["reasons"]), out["reasons"])

    def test_small_sleeve_bookkeeping(self):
        tiny = dict(iwm_position("small"), net_debit=0.10)                   # two at once since 2026-12-23
        s = snapshot(positions=[iwm_position(), dict(tiny, id="small-1")])
        self.assertEqual(self.run_gate(proposal(), s=s)["result"], "PASS")
        s = snapshot(positions=[iwm_position(), dict(tiny, id="small-1"), dict(tiny, id="small-2")])
        self.assertTrue(any("already open" in x for x in self.run_gate(proposal(), s=s)["reasons"]))
        pos = iwm_position(); del pos["sleeve"]
        self.assertTrue(any("no sleeve tag" in x for x in self.run_gate(proposal(), s=snapshot(positions=[pos]))["reasons"]))
        self.assertTrue(any("take-profit" in x for x in self.run_gate(proposal(take_profit=0.56))["reasons"]))
        self.assertTrue(any("time stop" in x for x in self.run_gate(proposal(time_stop="2027-01-05T15:00:00-05:00"))["reasons"]))
        self.assertTrue(any("PASS verdict" in x for x in self.run_gate(proposal(sleeve="prereg", strategy_id="nope"))["reasons"]))
        self.assertTrue(any("not allowed" in x for x in self.run_gate(proposal(sleeve="discretionary"))["reasons"]))

    def test_other_big_liquid_stock(self):
        def run(p=None, r=None, **change):
            s = snapshot()
            s["quotes"]["nu"] = {"bid": 0.35, "ask": 0.38, "updated_at": FRESH, "open_interest": 717, "open_interest_at": FRESH}
            s["fundamentals"] = {"NU": {"as_of": FRESH, "market_cap": 64e9, "average_volume": 40e6}}
            s["contracts"] = {"nu": {"symbol": "NU", "expiry": "2027-01-15", "right": "C", "strike": 13.5}}
            for path, v in change.items():
                a, b, c = path.split("__")
                if v is None:
                    del s[a][b][c]
                else:
                    s[a][b][c] = v
            leg = {"right": "C", "strike": 13.5, "side": "long", "instrument_id": "nu"}
            q = proposal(id="nu", ticker="NU", expiry="2027-01-15", limit=0.38, take_profit=0.57,
                         time_stop="2027-01-12T15:00:00-05:00", legs=[leg], **(p or {}))
            return G.check_proposal(q, s, r or rules(), now=NOW)
        out = run()
        self.assertEqual(out["result"], "PASS", out["reasons"])
        old, ahead = "2026-12-14T15:00:00Z", "2026-12-28T15:00:00Z"
        for word, change in (("size in dollars", dict(fundamentals__NU__market_cap=9.9e9)),
                             ("size in dollars not found", dict(fundamentals__NU__market_cap=float("nan"))),
                             ("average daily shares", dict(fundamentals__NU__average_volume=900000)),
                             ("average daily shares not found", dict(fundamentals__NU__average_volume=None)),
                             ("missing or not from", dict(fundamentals__NU__as_of=old)),
                             ("missing or not from", dict(fundamentals__NU__as_of=ahead)),
                             ("bid/ask gap", dict(quotes__nu__bid=0.30)),
                             ("under 500", dict(quotes__nu__open_interest=499)),
                             ("open interest missing", dict(quotes__nu__open_interest=None)),
                             ("open interest missing", dict(quotes__nu__open_interest_at=old)),
                             ("open interest missing", dict(quotes__nu__open_interest_at=ahead)),
                             ("belongs to", dict(contracts__nu__symbol="NUE")),
                             ("belongs to", dict(contracts__nu__strike=14.0)),
                             ("belongs to", dict(contracts__nu__right="P"))):
            out = run(**change)
            self.assertEqual(out["result"], "FAIL", change)
            self.assertTrue(any(word in x for x in out["reasons"]), (word, out["reasons"]))
        r = rules(); del r["other_tickers"]                                  # rule removed: back to the standing list only
        self.assertTrue(any("not an allowed ticker" in x for x in run(r=r)["reasons"]))

    def test_place_needs_exact_approval(self):
        p = proposal(stage="place")
        out = self.run_gate(p)
        self.assertEqual(out["result"], "FAIL")
        p["approval"] = {"approved_text": "yes place the 739/740", "at": "2026-12-21T15:25:00Z",
                         "order_text": G.describe_order(p)}
        out = self.run_gate(p)
        self.assertEqual(out["result"], "PASS", out["reasons"])
        p["approval"]["order_text"] = G.describe_order(dict(p, limit=0.30))
        self.assertEqual(self.run_gate(p)["result"], "FAIL")

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            sp, pp = os.path.join(d, "s.json"), os.path.join(d, "p.json")
            json.dump(snapshot(), open(sp, "w")); json.dump(proposal(), open(pp, "w"))
            self.assertEqual(G.main(["--snapshot", sp, "--proposal", pp, "--now", "2026-12-21T15:30:00Z"]), 0)
            json.dump(p734(limit=0.61, take_profit=0.92), open(pp, "w"))   # $61.08, over the $60 per-trade limit
            self.assertEqual(G.main(["--snapshot", sp, "--proposal", pp, "--now", "2026-12-21T15:30:00Z"]), 1)
            self.assertEqual(G.main(["--snapshot", os.path.join(d, "missing.json"), "--proposal", pp]), 1)


if __name__ == "__main__":
    unittest.main()
