"""Tests for tools/tested.py and tools/save_work.py. Nothing is committed or pushed here."""
import csv, os, subprocess, sys, tempfile, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import save_work as S  # noqa: E402
import tested as T  # noqa: E402

HEAD = "family,variant,source,period,n,win_rate,mean_pnl,t_stat,cost_x1.5_mean,max_loss,verdict,date,notes".split(",")


def repo(d, rows, page="# Drift after a jump\n\nIt did not go on.\n"):
    os.makedirs(os.path.join(d, "desk", "results")); os.makedirs(os.path.join(d, "desk", "specs"))
    with open(os.path.join(d, "desk", "registry.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, HEAD); w.writeheader(); w.writerows(dict(dict.fromkeys(HEAD, ""), **r) for r in rows)
    with open(os.path.join(d, "desk", "results", "jump.md"), "w") as f:
        f.write(page)


class Tested(unittest.TestCase):
    def test_search_finds_rows_and_pages(self):
        with tempfile.TemporaryDirectory() as d:
            repo(d, [dict(family="calm", variant="calls after a calm stretch", verdict="fail: loses", date="2026-12-21")])
            self.assertEqual([h[1] for h in T.search(["calm", "calls"], d)], ["desk/registry.csv:2"])
            self.assertEqual(T.search(["drift", "go on"], d)[0][:2], (2, "desk/results/jump.md:3"))      # a line counts with the heading above it
            self.assertEqual(T.search(["gamma"], d), [])

    def test_count_adds_new_option_tests_only(self):
        with tempfile.TemporaryDirectory() as d:
            repo(d, [dict(family="a", variant="1", max_loss="55", verdict="fail", date="2026-12-20"), dict(family="b", variant="1", max_loss="55", verdict="PASS", date="2026-12-29"),
                     dict(family="b", variant="1", max_loss="55", verdict="fail", date="2026-12-29"), dict(family="c", variant="1", verdict="fail: PASS missed", date="2026-12-29")])
            self.assertEqual(T.count(T.registry(d)), dict(rows=4, versions=3, priced=T.BY_HAND + 1, passed=1))

    def test_status_page_has_the_right_count(self):
        c = T.count(T.registry())
        with open(os.path.join(ROOT, "STATUS.md")) as f:
            self.assertIn(f"hold {c['rows']} rows, {c['versions']} variants, {c['priced']} of them priced as option trades", f.read())
        self.assertEqual(c["passed"], 0, "a rule passed: STATUS.md, the skills and every pitch say that nothing has")


class SaveWork(unittest.TestCase):
    def go(self, args, **fail):
        """Runs main with every command faked. Returns (exit code, commands)."""
        seen = []

        def run(*cmd):
            seen.append(" ".join(cmd))
            key = next((k for k in fail if k in seen[-1]), None)
            out = "abc1234" if "rev-parse --short" in seen[-1] else "main" if "--abbrev-ref" in seen[-1] else "0 found"
            code = fail[key] if key else 1 if "--cached" in seen[-1] else 0
            return subprocess.CompletedProcess(cmd, code, out, "refused, rejected" if key else "")
        with mock.patch.object(S, "run", run), mock.patch.object(S, "tests", lambda: (not fail.get("tests"), ["tests"])), mock.patch("sys.stdout"), mock.patch("sys.stderr"):
            return S.main(args), seen

    def test_saves_and_pushes_once_everything_passes(self):
        code, seen = self.go(["-m", "x", "--trailer", "A: b", "f.md"])
        self.assertEqual(code, 0)
        self.assertIn("git add -- data/archive dashboard/data f.md", seen); self.assertIn("git push -u origin main", seen)
        self.assertIn("git commit -q -m x\n\nA: b -- data/archive dashboard/data f.md", seen)          # only what was named, whatever else was staged before
        self.assertFalse([s for s in seen if "--force" in s or " -f" in s])

    def test_nothing_is_committed_after_a_failure(self):
        for fail in ({"tests": 1}, {"privacy_scan": 1}, {"archive_pulls": 1}):
            code, seen = self.go(["-m", "x", "f.md"], **fail)
            self.assertEqual(code, 1, fail)
            self.assertFalse([s for s in seen if s.startswith(("git add", "git commit", "git push"))], fail)

    def test_a_failed_dashboard_build_does_not_lose_the_work(self):
        code, seen = self.go(["-m", "x", "f.md"], **{"dashboard/build.py": 1})
        self.assertEqual(code, 0)
        self.assertIn("git push -u origin main", seen)

    def test_a_refused_push_is_not_called_saved(self):
        self.assertEqual(self.go(["-m", "x", "f.md"], push=1)[0], 1)

    def test_check_changes_nothing(self):
        code, seen = self.go(["--check"])
        self.assertEqual(code, 0)
        self.assertFalse([s for s in seen if s.startswith(("git add", "git commit", "git push"))])

    def test_a_message_and_files_are_needed(self):
        for args in ([], ["-m", "x"], ["f.md"]):
            with self.assertRaises(SystemExit):
                self.go(args)


if __name__ == "__main__":
    unittest.main()
