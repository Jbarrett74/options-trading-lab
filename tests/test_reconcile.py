"""Tests for tools/reconcile.py with mock broker data (no broker calls)."""
import csv, gzip, json, os, shutil, sys, tempfile, unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import reconcile as R  # noqa: E402

TODAY = date(2026, 12, 21)
HDR = ["date", "ticker", "action", "structure", "legs", "price", "max_loss", "max_gain", "pnl", "reason"]
RULES = {"sleeves": {"small": {"outside_count": ["IWM 2027-01-15 253/251 put spread"]}}}


def leg(oid, side, effect, strike, right, execs, expiry="2027-01-15", ratio=1):
    return {"option_id": oid, "side": side, "position_effect": effect, "ratio_quantity": ratio,
            "expiration_date": expiry, "strike_price": f"{strike:.4f}", "option_type": "put" if right == "P" else "call",
            "executions": [{"quantity": f"{q}", "price": f"{p}", "timestamp": ts} for q, p, ts in execs]}


def order(oid, state, direction, price, qty, done, legs, created="2026-12-15T17:53:38Z", tif="gfd", ticker="IWM"):
    return {"id": oid, "chain_symbol": ticker, "state": state, "direction": direction, "price": f"{price}",
            "quantity": f"{qty}", "processed_quantity": f"{done}", "time_in_force": tif, "placed_agent": "agentic",
            "created_at": created, "legs": legs, "processed_premium": None}


def pos(oid, typ, qty, avg, expiry="2027-01-15", ticker="IWM", **pending):
    p = {"option_id": oid, "chain_symbol": ticker, "type": typ, "quantity": f"{qty}", "average_price": f"{avg}",
         "expiration_date": expiry}
    p.update({k: f"{v}" for k, v in pending.items()})
    return p


TS = "2026-12-15T17:53:38.983Z"
OPEN = order("aaaaaaaa-0000", "filled", "debit", 0.56, 1, 1,
             [leg("L253", "buy", "open", 253, "P", [(1, 4.40, TS)]), leg("S251", "sell", "open", 251, "P", [(1, 3.85, TS)])])
TP = order("bbbbbbbb-0000", "confirmed", "credit", 1.10, 1, 0,
           [leg("L253", "sell", "close", 253, "P", []), leg("S251", "buy", "close", 251, "P", [])], tif="gtc")
POSITIONS = [pos("L253", "long", 1, 440), pos("S251", "short", 1, -385)]
OPEN_ROW = ["2026-12-15", "IWM", "open", "bear put debit spread 253/251 exp 2027-01-15 x1",
            "buy 253P @4.40 / sell 251P @3.85 (order aaaaaaaa)", "0.55 debit + $0.04 fees", "55.04", "144.96", "", ""]
TP_ROW = ["2026-12-15", "IWM", "take_profit_order", "bear put debit spread 253/251 exp 2027-01-15 x1",
          "limit 1.10 credit GTC (order bbbbbbbb)", "1.10 credit - $0.04 fees", "", "", "", ""]


def ledger(rows):
    f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="")
    w = csv.writer(f); w.writerow(HDR); w.writerows(rows); f.close()
    out = R.read_ledger(f.name)
    os.unlink(f.name)
    return out


def codes(out, sev=None):
    return [x["code"] for x in out["findings"] if sev is None or x["severity"] == sev]


class Reconcile(unittest.TestCase):
    def test_clean(self):
        out = R.reconcile([OPEN, TP], POSITIONS, ledger([OPEN_ROW, TP_ROW]), equity=[], today=TODAY, rules=RULES)
        self.assertEqual(out["status"], "clean", out["findings"])
        p = out["snapshot_fragment"]["positions"][0]
        self.assertEqual(p["sleeve"], "legacy")
        self.assertAlmostEqual(p["net_debit"], 0.55)
        self.assertEqual({l["side"] for l in p["legs"]}, {"long", "short"})
        self.assertEqual(out["snapshot_fragment"]["working_orders"][0]["effect"], "close")

    def test_two_trades_same_expiry_stay_separate(self):
        """2026-12-22: a 278 call bought next to the 253/251 put spread was merged with it into one three-leg position."""
        ts = "2026-12-22T17:55:06.662Z"
        call = order("dddddddd-0000", "filled", "debit", 0.59, 1, 1, [leg("C278", "buy", "open", 278, "C", [(1, 0.59, ts)])], created=ts)
        row = ["2026-12-22", "IWM", "open", "long call 278 exp 2027-01-15 x1", "buy 278C @0.59 (order dddddddd)",
               "0.59 debit + $0.02 fees", "59.02", "", "", ""]
        out = R.reconcile([call, OPEN, TP], POSITIONS + [pos("C278", "long", 1, 59)], ledger([OPEN_ROW, TP_ROW, row]), today=TODAY, rules=RULES)
        self.assertEqual(out["status"], "clean", out["findings"])
        got = {p["sleeve"]: p for p in out["snapshot_fragment"]["positions"]}
        self.assertEqual(sorted(got), ["legacy", "small"])
        self.assertEqual([len(got["legacy"]["legs"]), len(got["small"]["legs"])], [2, 1])
        self.assertAlmostEqual(got["legacy"]["net_debit"], 0.55)
        self.assertAlmostEqual(got["small"]["net_debit"], 0.59)

    def test_same_contract_bought_twice_is_one_position(self):
        ts = "2026-12-22T17:55:06.662Z"
        buy = lambda i: order(f"{i}", "filled", "debit", 0.59, 1, 1, [leg("C278", "buy", "open", 278, "C", [(1, 0.59, ts)])], created=ts)
        out = R.reconcile([buy("eeeeeeee-0000"), buy("ffffffff-0000")], [pos("C278", "long", 2, 59)], ledger([]), today=TODAY, rules=RULES)
        got = out["snapshot_fragment"]["positions"]
        self.assertEqual([(p["qty"], p["sleeve"], p["trades"]) for p in got], [(2, "small", 2)])   # one position, two trades
        one = R.reconcile([order("gggggggg-0000", "filled", "debit", 0.29, 2, 2, [leg("C278", "buy", "open", 278, "C", [(2, 0.29, ts)])], created=ts)],
                          [pos("C278", "long", 2, 29)], ledger([]), today=TODAY, rules=RULES)["snapshot_fragment"]["positions"]
        self.assertEqual([(p["qty"], p.get("trades", 1)) for p in one], [(2, 1)])                    # two contracts, one trade

    def test_orders_that_can_still_fill_are_working(self):
        """2026-12-23 review: a buy order being cancelled vanished from the count although it can still fill."""
        for state, n in (("pending_cancelled", 1), ("partially_filled", 1), ("a state we never saw", 1), ("cancelled", 0), ("rejected", 0)):
            buy = order("hhhhhhhh-0000", state, "debit", 0.30, 1, 0, [leg("C280", "buy", "open", 280, "C", [])])
            got = [o for o in R.reconcile([OPEN, TP, buy], POSITIONS, ledger([OPEN_ROW, TP_ROW]), today=TODAY, rules=RULES)["snapshot_fragment"]["working_orders"]
                   if o["effect"] == "open"]
            self.assertEqual([o["sleeve"] for o in got], ["small"] * n, state)

    def test_half_a_list_or_a_missing_price_is_refused(self):
        with self.assertRaises(ValueError):
            R.unwrap({"data": {"orders": [OPEN], "next": "cursor"}}, "orders")
        self.assertEqual(len(R.unwrap({"data": {"orders": [OPEN], "next": None}}, "orders")), 1)
        bad = [{k: v for k, v in POSITIONS[0].items() if k != "average_price"}, POSITIONS[1]]
        p = R.reconcile([OPEN, TP], bad, ledger([OPEN_ROW, TP_ROW]), today=TODAY, rules=RULES)["snapshot_fragment"]["positions"][0]
        self.assertNotIn("net_debit", p)                    # the gate then says it cannot compute the risk

    def test_missing_ledger_row_and_unknown_working_order(self):
        out = R.reconcile([OPEN, TP], POSITIONS, ledger([]), today=TODAY)
        self.assertIn("fill_missing_from_ledger", codes(out, "block"))
        self.assertIn("working_order_not_in_ledger", codes(out, "block"))
        self.assertIn("position_not_in_ledger", codes(out, "block"))

    def test_price_mismatch(self):
        row = list(OPEN_ROW); row[5] = "0.56 debit + $0.04 fees"
        out = R.reconcile([OPEN, TP], POSITIONS, ledger([row, TP_ROW]), today=TODAY)
        self.assertIn("price_mismatch", codes(out, "block"))

    def test_match_without_order_id_uses_date_and_price(self):
        row = list(OPEN_ROW); row[4] = "buy 253P / sell 251P"
        out = R.reconcile([OPEN, TP], POSITIONS, ledger([row, TP_ROW]), today=TODAY)
        self.assertEqual(out["status"], "clean", out["findings"])
        row[0] = "2026-12-16"
        out = R.reconcile([OPEN, TP], POSITIONS, ledger([row, TP_ROW]), today=TODAY)
        self.assertIn("ledger_row_unmatched", codes(out, "block"))

    def test_partial_and_uneven_fills(self):
        part = order("cccccccc-0000", "cancelled", "debit", 0.56, 2, 1,
                     [leg("L253", "buy", "open", 253, "P", [(1, 4.40, TS)]), leg("S251", "sell", "open", 251, "P", [(1, 3.85, TS)])])
        row = list(OPEN_ROW); row[3] = row[3].replace("x1", "x2"); row[4] = "(order cccccccc)"
        out = R.reconcile([part, TP], POSITIONS, ledger([row, TP_ROW]), today=TODAY)
        self.assertIn("partial_fill", codes(out, "warn"))
        self.assertIn("qty_mismatch", codes(out, "block"))
        uneven = order("dddddddd-0000", "filled", "debit", 0.56, 1, 1,
                       [leg("L253", "buy", "open", 253, "P", [(1, 4.40, TS)]), leg("S251", "sell", "open", 251, "P", [])])
        out = R.reconcile([uneven], [pos("L253", "long", 1, 440)], ledger([]), today=TODAY)
        self.assertIn("uneven_leg_fill", codes(out, "block"))

    def test_expiry_assignment_and_shares(self):
        out = R.reconcile([OPEN, TP], [pos("L253", "long", 1, 440), pos("S251", "short", 1, -385, pending_assignment_quantity=1)],
                          ledger([OPEN_ROW, TP_ROW]), equity=[{"symbol": "IWM", "quantity": "-100"}], today=TODAY)
        self.assertIn("pending_assignment_quantity", codes(out, "block"))
        self.assertIn("shares_in_underlying", codes(out, "block"))
        out = R.reconcile([OPEN, TP], POSITIONS, ledger([OPEN_ROW, TP_ROW]), today=date(2027, 1, 16))
        self.assertIn("past_expiry_position", codes(out, "block"))
        out = R.reconcile([OPEN, TP], POSITIONS, ledger([OPEN_ROW, TP_ROW]), today=date(2027, 1, 14))
        self.assertIn("short_leg_near_expiry", codes(out, "warn"))

    def test_position_gone_after_expiry_and_orphan_order(self):
        out = R.reconcile([OPEN, TP], [], ledger([OPEN_ROW, TP_ROW]), today=date(2027, 1, 19))
        self.assertIn("expired_or_assigned", codes(out, "block"))
        self.assertIn("orphan_closing_order", codes(out, "block"))
        self.assertIn("ledger_open_not_at_broker", codes(out, "block"))

    def test_realized_fifo_history_and_ledger_pnl(self):
        o = order("eeeeeeee-0000", "filled", "debit", 0.37, 1, 1,
                  [leg("P760", "buy", "open", 760, "P", [(1, 5.32, "2026-11-12T17:50:48Z")], "2026-11-20"),
                   leg("P759", "sell", "open", 759, "P", [(1, 4.95, "2026-11-12T17:50:48Z")], "2026-11-20")],
                  created="2026-11-12T17:50:47Z", ticker="SPY")
        c = order("ffffffff-0000", "filled", "credit", 0.78, 1, 1,
                  [leg("P760", "sell", "close", 760, "P", [(1, 17.71, "2026-11-16T17:55:54Z")], "2026-11-20"),
                   leg("P759", "buy", "close", 759, "P", [(1, 16.90, "2026-11-16T17:55:54Z")], "2026-11-20")],
                  created="2026-11-16T17:55:53Z", ticker="SPY")
        rows = [["2026-11-12", "SPY", "open", "put debit spread exp 2026-11-20 x1", "buy 760P / sell 759P",
                 "0.37 debit + $0.08 fees", "", "", "", ""],
                ["2026-11-16", "SPY", "close", "put debit spread exp 2026-11-20 x1", "sell 760P / buy 759P",
                 "0.81 credit - $0.08 fees", "", "", "43.84", ""]]
        hist = [{"symbol": "SPY", "timestamp": "2026-11-16T17:55:54Z", "realized_gain": "44"}]
        out = R.reconcile([o, c], [], ledger(rows), history=hist, today=TODAY)
        self.assertEqual(out["status"], "clean", out["findings"])
        self.assertAlmostEqual(out["closed_trades"][0]["pnl_gross"], 44.0)
        self.assertAlmostEqual(out["closed_trades"][0]["pnl"], 43.84)
        self.assertIn("ledger_fee_netting", codes(out, "info"))
        rows[1][8] = "40.00"
        self.assertIn("ledger_pnl_mismatch", codes(R.reconcile([o, c], [], ledger(rows), today=TODAY), "block"))
        hist[0]["realized_gain"] = "30"
        self.assertIn("realized_mismatch", codes(R.reconcile([o, c], [], ledger(rows), history=hist, today=TODAY), "block"))

    def test_a_cancelled_order_in_the_ledger(self):
        row = list(TP_ROW); row[4] = "limit 1.10 credit GTC (order bbbbbbbb, cancelled 12/20, never filled)"
        gone = dict(TP, state="cancelled")
        self.assertNotIn("ledger_working_order_done", codes(R.reconcile([OPEN, gone], POSITIONS, ledger([OPEN_ROW, row]), today=TODAY, rules=RULES)))
        self.assertIn("ledger_working_order_done", codes(R.reconcile([OPEN, gone], POSITIONS, ledger([OPEN_ROW, TP_ROW]), today=TODAY, rules=RULES)))
        for text in (row[4], "limit 1.10 (order bbbbbbbb) was cancelled", "limit 1.10 (order bbbbbbbb has been cancelled)", "limit 1.10 (order bbbbbbbb, canceled)", "limit 1.10 (order bbbbbbbb, which I cancelled)"):
            self.assertIn("ledger_says_cancelled", codes(R.reconcile([OPEN, TP], POSITIONS, ledger([OPEN_ROW, [*row[:4], text, *row[5:]]]), today=TODAY, rules=RULES), "block"), text)
        for text in ("limit 1.10 credit GTC (order bbbbbbbb, not cancelled)", "limit 1.10 credit GTC (replaces the 1.00 order, which was cancelled; order bbbbbbbb, working)",
                     "limit 1.10 credit GTC (order bbbbbbbb, not filled or cancelled)", "limit 1.10 credit GTC (order bbbbbbbb has not yet been cancelled)",
                     "limit 1.10 credit GTC (order bbbbbbbb replaces the cancelled 0.89 order)"):
            row[4] = text
            self.assertEqual(codes(R.reconcile([OPEN, TP], POSITIONS, ledger([OPEN_ROW, row]), today=TODAY, rules=RULES), "block"), [], text)

    def test_an_option_that_ran_out_gets_its_own_row(self):
        """IWM 253/251, exp 1/15: Robinhood shows no closing order for an option that expires, and no row could settle it."""
        day = date(2027, 1, 19)
        go = lambda *rows, pos=(), today=day: R.reconcile([OPEN], list(pos), ledger([OPEN_ROW, *rows]), today=today, rules=RULES)  # noqa: E731
        row = lambda price, pnl, oid="aaaaaaaa": ["2027-01-15", "IWM", "expired", OPEN_ROW[3], f"order {oid}, seen in the account on 1/19", price, "", "", pnl, ""]  # noqa: E731
        out = go()
        self.assertIn("expired_or_assigned", codes(out, "block")); self.assertEqual(out["closed_trades"], [])
        self.assertEqual([(x["order"], x["cost"]) for x in out["expired"]], [("aaaaaaaa-0000", 55.0)])
        out = go(row("0.00 credit", "-55.04"))
        self.assertEqual((out["status"], out["expired"]), ("clean", []), out["findings"])
        self.assertEqual([(c["closed_at"], c["pnl_gross"]) for c in out["closed_trades"]], [("2027-01-15T21:00:00Z", -55.0)])
        self.assertEqual(go(row("2.00 credit", "144.96"))["closed_trades"][0]["pnl_gross"], 145.0)          # under 251 at the end it is worth 2.00
        self.assertIn("ledger_pnl_mismatch", codes(go(row("0.00 credit", "-20")), "block"))
        early = row("0.00 credit", "-55.04"); early[0] = "2020-01-01"
        for bad in (go(row("0.00 credit", "-55.04", "cccccccc")), go(row("", "-55.04")), go(row("0.00 credit", "-55.04"), pos=POSITIONS), go(row("0.00 credit", "-55.04"), pos=POSITIONS, today=TODAY),
                    go(row("0.40 debit", "-15.04")), go(row("9.00 credit", "844.96")), go(row("0.00 credit", "")), go(early)):    # wrong side, wider than the spread, no result, wrong day
            self.assertIn("expired_row_wrong", codes(bad, "block")); self.assertEqual(bad["closed_trades"], [])

    def test_a_sale_in_the_history_beats_an_expired_row(self):
        row = ["2027-01-15", "IWM", "expired", OPEN_ROW[3], "order aaaaaaaa", "0.00 credit", "", "", "-55.04", ""]
        go = lambda *gains: codes(R.reconcile([OPEN], [], ledger([OPEN_ROW, row]), today=date(2027, 1, 19), rules=RULES,  # noqa: E731
                                              history=[{"symbol": "IWM", "timestamp": t, "realized_gain": g} for t, g in gains]), "block")
        self.assertIn("realized_mismatch", go(("2027-01-05T15:00:00Z", "45")))                       # it was sold, so it did not run out
        self.assertEqual(go(("2027-01-16T01:00:00Z", "-55")), [])
        self.assertEqual(go(("2027-01-16T01:00:00Z", "-440"), ("2027-01-16T01:00:00Z", "385")), [])  # both sides listed on their own
        self.assertEqual(go(("2026-12-01T15:00:00Z", "12")), [])                                     # from before it was bought

    def test_two_trades_in_one_expiry_after_selling_half_of_each(self):
        o = lambda oid, strike, eff, at: order(oid, "filled", "debit" if eff == "open" else "credit", 3, 2 if eff == "open" else 1, 2 if eff == "open" else 1,  # noqa: E731
                                               [leg(f"C{strike}", "buy" if eff == "open" else "sell", eff, strike, "C", [(2 if eff == "open" else 1, 3.00, at)], "2027-02-19")], ticker="XYZ")
        r = lambda act, strike, oid, n: ["2026-12-15", "XYZ", act, f"long call {strike} exp 2027-02-19 x{n}", f"(order {oid})", "3.00 " + ("debit" if act == "open" else "credit"), "", "", "", ""]  # noqa: E731
        orders = [o("a1aaaaaa", 100, "open", TS), o("a2aaaaaa", 110, "open", TS), o("a3aaaaaa", 100, "close", "2026-12-15T18:53:38Z"), o("a4aaaaaa", 110, "close", "2026-12-15T18:54:38Z")]
        rows = [r("open", 100, "a1aaaaaa", 2), r("open", 110, "a2aaaaaa", 2), r("close", 100, "a3aaaaaa", 1), r("close", 110, "a4aaaaaa", 1)]
        held = [pos("C100", "long", 1, 300, "2027-02-19", "XYZ"), pos("C110", "long", 1, 300, "2027-02-19", "XYZ")]
        self.assertEqual(codes(R.reconcile(orders, held, ledger(rows), today=TODAY, rules=RULES), "block"), [])
        self.assertIn("position_qty_mismatch", codes(R.reconcile(orders, held, ledger(rows[:3]), today=TODAY, rules=RULES), "block"))

    def test_the_ledger_must_have_the_same_count_and_sale_price(self):
        go = lambda *rows, orders=(OPEN, TP): codes(R.reconcile(list(orders), POSITIONS, ledger(list(rows)), today=TODAY, rules=RULES), "block")  # noqa: E731
        self.assertEqual(go(OPEN_ROW, TP_ROW), [])
        self.assertIn("ledger_duplicate_row", go(OPEN_ROW, OPEN_ROW, TP_ROW))
        self.assertIn("position_qty_mismatch", go(OPEN_ROW, OPEN_ROW, TP_ROW))
        row = list(TP_ROW); row[4] = "limit 1.20 credit GTC (order bbbbbbbb, state confirmed)"
        self.assertIn("working_order_price_mismatch", go(OPEN_ROW, row))

    def test_later_changes_are_laid_over_the_full_order_list(self):
        """2026-12-27: a "changed since" pull is far smaller than the full list, but it must never hide a change."""
        def arch(*pulls):
            d = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, d)
            with gzip.open(os.path.join(d, "2026-12-21.jsonl.gz"), "wt") as f:
                for i, (at, inp, orders) in enumerate(pulls):
                    f.write(json.dumps(dict(id=str(i), ts_utc=f"2026-12-21T{at}+00:00", tool="get_option_orders", input=inp,
                                            output=orders if isinstance(orders, str) else json.dumps({"data": {"orders": orders}}))) + "\n")
            return R.archived_orders(d)
        acct, since = {"account_number": "ending-8530"}, lambda t: {"account_number": "ending-8530", "updated_at_gte": f"2026-12-21T{t}Z"}
        full, gone = ("15:00:00", acct, [OPEN, TP]), dict(TP, state="cancelled")
        state = lambda got: {o["id"][:4]: o["state"] for o in got[0]}
        got = arch(full, ("16:00:00", since("14:50:00"), [gone]))
        self.assertEqual((state(got), got[1][11:16]), ({"aaaa": "filled", "bbbb": "cancelled"}, "16:00"))
        got = arch(full, ("16:00:00", since("14:50:00"), []), ("17:00:00", since("15:54:00"), [gone]))          # one after the other
        self.assertEqual((state(got)["bbbb"], got[1][11:16]), ("cancelled", "17:00"))
        for later in (("16:00:00", since("14:58:00"), [gone]),                                                  # starts under five minutes before
                      ("16:00:00", since("15:30:00"), []),                                                      # a hole between the two
                      ("16:00:00", dict(since("14:50:00"), states=["filled"]), []),                             # a filter hides changes
                      ("16:00:00", {"account_number": "ending-0000", "updated_at_gte": "2026-12-21T14:50:00Z"}, []),
                      ("16:00:00", since("14:50:00"), "error, output cut off")):
            got = arch(full, later)
            self.assertEqual((state(got)["bbbb"], got[1][11:16]), ("confirmed", "15:00"), later)                # the old time stays, so stale checks still refuse
        self.assertEqual(arch(("16:00:00", since("14:50:00"), [gone])), (None, None))                           # no full list at all

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            op, pp, lp = (os.path.join(d, n) for n in ("o.json", "p.json", "l.csv"))
            json.dump({"data": {"orders": [OPEN, TP]}}, open(op, "w"))
            json.dump({"data": {"positions": POSITIONS}}, open(pp, "w"))
            with open(lp, "w", newline="") as f:
                w = csv.writer(f); w.writerow(HDR); w.writerows([OPEN_ROW, TP_ROW])
            args = ["--orders", op, "--positions", pp, "--ledger", lp, "--today", "2026-12-21", "--json"]
            self.assertEqual(R.main(args + ["--as-of", "2026-12-21T15:00:00Z"]), 0)
            self.assertEqual(R.main(["--orders", op, "--ledger", lp]), 2)
            self.assertEqual(R.main(["--orders", os.path.join(d, "none.json"), "--positions", pp]), 2)


if __name__ == "__main__":
    unittest.main()
