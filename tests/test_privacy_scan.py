import importlib.util, os, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("privacy_scan", os.path.join(ROOT, "tools/privacy_scan.py"))
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)


class Scan(unittest.TestCase):
    def test_finds_private_details(self):
        fake = "1" * 9
        for line, kind in ((f"account {fake}", "account number"), (f'"account_number": "{fake}"', "account number"), (f"use {fake} here", "nine-digit number"),
                           ("call 555" + "-010-1234", "phone number"), ("write to someone" + "@school.edu", "email address"),
                           ("ghp_" + "a" * 20, "key or token"), ('customer_approval_required": ' + "false", "broker approval setting")):
            self.assertIn(kind, P.hits(line), line)

    def test_leaves_normal_lines_alone(self):
        for line in ("Robinhood account ending 8530", "Co-Authored-By: Claude <noreply@anthropic.com>", "order 6b217f14-89b7-4fc5-be6e-f8e4c4829dcf",
                     "2026-12-22T18:56:08.188417691Z", "git@github.com:owner/repo.git", "spot 265.965000, about $25,300"):
            self.assertEqual(P.hits(line), [], line)
        self.assertEqual(P.hits("2026-12-01,123456789", "desk/lab/data/x.csv"), [])


if __name__ == "__main__":
    unittest.main()
