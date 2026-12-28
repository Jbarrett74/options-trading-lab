"""The dashboard page: it can only look, holds nothing private, names every tested rule in plain words, and counts gamma like the log."""
import glob, json, os, re, shutil, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "dashboard"), os.path.join(ROOT, "tools")]
import build  # noqa: E402
import pack  # noqa: E402
import tested  # noqa: E402

READ_ONLY = {"get_accounts", "get_option_positions", "get_option_orders", "get_option_quotes", "get_option_instruments", "get_option_chains", "get_equity_quotes", "get_equity_historicals"}


def text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class Dashboard(unittest.TestCase):
    def test_the_page_can_only_look(self):
        page = "\n".join(text(p) for p in glob.glob(os.path.join(ROOT, "dashboard", "page", "*")))
        self.assertEqual(set(re.findall(r"call\('(\w+)'", page)) | {x[2] for x in pack.LIVE.values()}, READ_ONLY)
        self.assertEqual(len(re.findall(r"\bcall\(", page)), len(re.findall(r"\bcall\('\w+'", page)) + len(re.findall(r"call\((?!')\w", page)))
        self.assertFalse(re.findall(r"\b(?:place|cancel|replace|review|exercise|update|create|delete|add|remove)_(?:option|equity|advanced|crypto|order|alert|watchlist)\w*", page))

    def test_nothing_private_in_the_page_or_its_files(self):
        for p in glob.glob(os.path.join(ROOT, "dashboard", "*.*")) + glob.glob(os.path.join(ROOT, "dashboard", "page", "*")) + glob.glob(os.path.join(ROOT, "dashboard", "data", "*")):
            t = text(p)
            self.assertFalse(re.findall(r"claude\.ai/artifact/\w|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", t), p)
            self.assertFalse(re.findall(r"account_number['\": =]+\d", t), p)
        self.assertIn("private/", text(os.path.join(ROOT, "dashboard", ".gitignore")))

    def test_every_rule_has_a_plain_name(self):
        rows = build.tests()                                                    # stops by itself when a new code has no name
        self.assertEqual(len(rows), tested.count(tested.registry())["versions"])
        self.assertFalse([r["rule"] for r in rows if re.search(r"\w_\w|==|>=|<=", r["rule"])][:5])

    def test_the_data_files_are_the_ones_the_page_reads(self):
        there = {os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ROOT, "dashboard", "data", "*.json"))}
        self.assertEqual(there | {"agents"}, set(pack.FILES))                   # the agent log is private and lives on the page only
        for name in there:
            self.assertTrue(json.loads(text(os.path.join(ROOT, "dashboard", "data", name + ".json")))["rows"], name)

    @unittest.skipUnless(shutil.which("node"), "node is not installed here")
    def test_the_page_counts_gamma_like_the_log(self):
        r = subprocess.run(["node", os.path.join(ROOT, "dashboard", "check_math.js")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout[-600:] + r.stderr[-600:])


if __name__ == "__main__":
    unittest.main()
