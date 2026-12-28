"""Privacy tests for tools/archive_pulls.py. Fake account numbers and a fake private token only."""
import glob, gzip, hashlib, json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import archive_pulls as A  # noqa: E402


class Masking(unittest.TestCase):
    def setUp(self):
        self._sha, self._lens = set(A.PRIVATE_SHA), set(A.PRIVATE_LENS)
        A.KNOWN_ACCTS.clear(); A.HELD.clear()

    def tearDown(self):
        A.PRIVATE_SHA.clear(); A.PRIVATE_SHA.update(self._sha)
        A.PRIVATE_LENS.clear(); A.PRIVATE_LENS.update(self._lens)
        A.KNOWN_ACCTS.clear(); A.HELD.clear()

    def test_market_data_is_not_damaged(self):
        """2026-12-23: a made-up five-digit number was masked inside real volumes and six saved pulls no longer parsed."""
        acct = "1" * 5 + "2" * 4
        A.learn_accounts(json.dumps({"account_number": "1" * 5}) + json.dumps({"account_number": acct}))
        s = '{"volume":' + "1" * 5 + '3904,"b":3' + acct + ',"c":' + acct + "3}"
        self.assertEqual(A.mask(s), s)
        self.assertEqual(A.leaks(s), [])

    def test_calls_listing_another_accounts_holdings_are_skipped(self):
        pos = json.dumps({"data": {"positions": [{"symbol": s, "quantity": "1"} for s in ("AAA", "BBB", "CCC", "DDD")]}})
        A.learn_held("mcp__Robinhood_Trading__get_equity_positions", {"account_number": "11111" + A.TRADING_ACCOUNT}, pos)
        self.assertEqual(A.HELD, set())                    # the options account is not private in this sense
        A.learn_held("mcp__Robinhood_Trading__get_equity_positions", {"account_number": "1" * 5 + "2" * 4}, pos)
        self.assertTrue(A.shows_holdings({"symbols": ["aaa", "BBB", "CCC", "SPY"]}))
        for ok in ({"symbols": ["AAA", "BBB", "SPY"]}, {"symbol": "AAA"}, {"query": "AAA BBB CCC"}, {}, None):
            self.assertFalse(A.shows_holdings(ok), ok)

    def test_learned_number_masked_everywhere(self):
        A.learn_accounts(json.dumps({"account_number": "123456789", "symbol": "SPY"}))
        out = A.mask('{"url": "https://api.example/accounts/123456789/positions/", "account_number": "123456789"}')
        self.assertNotIn("123456789", out)
        self.assertIn("ending-6789", out)
        self.assertEqual(A.leaks(out), [])

    def test_escaped_json_field_masked_without_learning(self):
        raw = '{"output": "{\\"rhs_account_number\\": \\"987654321\\", \\"x\\": 1}"}'
        out = A.mask(raw)
        self.assertNotIn("987654321", out)
        self.assertIn("ending-4321", out)
        self.assertEqual(A.leaks(out), [])

    def test_account_security_is_never_saved(self):
        for t in ("get_accounts", "get_trade_approval_setting", "get_trade_approvals", "decline_trade_approval"):
            self.assertIsNone(A.kind("mcp__Robinhood_Trading__" + t), t)
        self.assertEqual(A.kind("mcp__Robinhood_Trading__get_option_quotes"), ("robinhood", "get_option_quotes"))
        for raw in ('{"customer_approval_required": false, "x": 1}', json.dumps({"output": '{"customer_approval_required":true,"x":1}'})):
            self.assertTrue(A.leaks(raw))
            out = A.mask(raw)
            self.assertEqual(A.leaks(out), [])
            json.loads(out)
            self.assertNotRegex(out, "true|false")

    def test_balances_are_never_saved(self):
        self.assertIsNone(A.kind("mcp__Robinhood_Trading__get_portfolio"))
        self.assertIsNotNone(A.kind("mcp__Robinhood_Trading__get_option_positions"))

    def test_other_accounts_are_never_saved(self):
        self.assertTrue(A.other_account({"account_number": "1" * 5 + "2" * 4}))
        self.assertTrue(A.other_account({"rhs_account_number": "1" * 5 + "2" * 4}))
        self.assertFalse(A.other_account({"account_number": "11111" + A.TRADING_ACCOUNT}))
        self.assertFalse(A.other_account({"symbols": ["SPY"]}))

    def test_other_numbers_untouched(self):
        A.learn_accounts('"account_number": "123456789"')
        s = '{"volume": 987654320, "open_interest": 12345}'
        self.assertEqual(A.mask(s), s)

    def test_leaks_flags_survivors(self):
        A.learn_accounts('"account_number": "123456789"')
        self.assertTrue(A.leaks("order placed for 123456789"))
        self.assertTrue(A.leaks('{"account_number": "555555555"}'))

    def test_private_token_by_hash_and_substring(self):
        fake = "zqxfake1"                                   # 8 characters, not a real token
        A.PRIVATE_SHA.add(hashlib.sha256(fake.encode()).hexdigest())
        A.PRIVATE_LENS.add(len(fake))
        for s in ("mail zqxfake1@example.edu", "ZQXFAKE1", "prefix_zqxfake1suffix"):
            out = A.mask(s)
            self.assertNotIn("zqxfake1", out.lower(), s)
            self.assertIn("[redacted]", out)
            self.assertEqual(A.leaks(out), [])
            self.assertTrue(A.leaks(s))

    def test_source_holds_no_plain_private_values(self):
        src = open(os.path.join(ROOT, "tools", "archive_pulls.py")).read()
        self.assertIsNone(re.search(r"(?<![0-9A-Za-z])\d{9}(?![0-9A-Za-z])", src), "9-digit literal in archive_pulls.py")
        for tok in re.findall(r"[A-Za-z0-9]+", src):
            self.assertFalse(A._private_spans(tok), "private token in source")


class CommittedArchive(unittest.TestCase):
    """The archive in git must not hold an unmasked account_number field or a private token."""

    def test_no_unmasked_account_fields(self):
        files = sorted(glob.glob(os.path.join(ROOT, "data", "archive", "*", "*.jsonl.gz")))
        self.assertTrue(files, "archive not found")
        for path in files:
            with gzip.open(path, "rt") as f:
                text = f.read()
            self.assertIsNone(A.ACCT_FIELD.search(text), path)
            self.assertIsNone(A.SETTING.search(text), path)
            hits = [t for t in set(A.TOKEN.findall(text)) if len(t) >= min(A.PRIVATE_LENS) and A._private_spans(t)]
            self.assertEqual(hits, [], path)

    def test_saved_pulls_parse_and_withheld_calls_are_gone(self):
        gone, bad = A.withheld(), []
        for path in sorted(glob.glob(os.path.join(ROOT, "data", "archive", "*", "*.jsonl.gz"))):
            with gzip.open(path, "rt") as f:
                for line in f:
                    r = json.loads(line)
                    self.assertNotIn(r["id"], gone, path)
                    if isinstance(r["output"], str) and r["output"].startswith("{") and A.payload(r["output"]) is None:
                        bad.append((os.path.basename(path), r["tool"], r["id"]))
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
