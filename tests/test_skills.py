"""The skills in .claude/skills: they load, they name real files, and the ones that only look cannot place an order."""
import glob, os, re, unittest
from datetime import date

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOOK = ("tomorrow", "my-trades", "stock-check", "test-idea")
OURS = LOOK + ("save-work", "fable-playbook")
# Every Robinhood tool that places, changes or ends an order, an exercise or an approval.
ORDER = {"mcp__Robinhood_Trading__" + t for t in ("place_option_order", "place_equity_order", "place_advanced_order", "place_crypto_order", "replace_option_order",
         "cancel_option_order", "cancel_equity_order", "cancel_advanced_order", "cancel_crypto_order", "exercise_option", "cancel_option_exercise", "decline_trade_approval")}


def load(name):
    with open(os.path.join(ROOT, ".claude", "skills", name, "SKILL.md"), encoding="utf-8") as f:
        _, head, body = f.read().split("---\n", 2)
    return yaml.safe_load(head), body


class Skills(unittest.TestCase):
    def test_every_skill_loads(self):
        self.assertEqual({os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(ROOT, ".claude", "skills", "*", "SKILL.md"))}, set(OURS))
        for n in OURS:
            head, body = load(n)
            self.assertEqual(head["name"], n)
            self.assertLessEqual(len(head["description"]), 1024, n)
            self.assertLessEqual(len(body.splitlines()), 200, n)
            if n != "fable-playbook":
                self.assertIn("Use ", head["description"][:170], f"{n}: the list of skills may cut the text there, so when to use it comes first")

    def test_look_only_skills_cannot_order(self):
        for n in LOOK:
            head, body = load(n)
            self.assertEqual(set(head["disallowed-tools"]), ORDER, n)
            self.assertNotIn("allowed-tools", head, n)
            self.assertIn("No orders here", body, n)
            self.assertFalse(re.findall(r"\b(?:place|replace|cancel|review)_\w*order\b", body), n)
        for n in ("save-work", "fable-playbook"):
            self.assertNotIn("allowed-tools", load(n)[0], n)            # nothing is approved ahead of time

    def test_files_and_options_named_are_real(self):
        for n in OURS:
            _, body = load(n)
            for m in set(re.findall(r"(?<![\w/])((?:desk|docs|tools|paper_trading|automation|data|skills|\.claude)/[\w./-]+)", body)):
                self.assertTrue(os.path.exists(os.path.join(ROOT, m.rstrip(".,)"))), f"{n} names {m}, which does not exist")
            for script, rest in re.findall(r"python3 (tools/\w+\.py)([^`&]*)", body):
                with open(os.path.join(ROOT, script)) as f:
                    src = f.read()
                for flag in re.findall(r"--[a-z]+", rest):
                    self.assertIn(f'"{flag}"', src, f"{n} uses {script} {flag}, which does not exist")

    def test_weekdays_next_to_dates_are_right(self):
        names, pages = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"), ["STATUS.md", "desk/RULEBOOK.md", "desk/README.md", "automation/scheduled_tasks.md", "paper_trading/real_rules.md"]
        for page in pages + [f".claude/skills/{n}/SKILL.md" for n in OURS]:
            with open(os.path.join(ROOT, page), encoding="utf-8") as f:
                for day, mo, d in re.findall(r"\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*,? (\d{1,2})/(\d{1,2})\b", f.read()):
                    year = 2026 if int(mo) >= 9 else 2027                # the desk opened in November 2026; needs a year in the text after August 2027
                    self.assertEqual(names[date(year, int(mo), int(d)).weekday()], day, f"{page}: {day} {mo}/{d}")

    def test_money_limits_live_in_one_place(self):
        for n in OURS[:-1]:                                             # the playbook's own line is checked in test_rules_drift.py
            self.assertNotRegex(load(n)[1], r"\$(?:60|120|200)\b", n)

    def test_the_github_skills_behind_ours_are_there(self):
        for path in ("options-strategy-advisor/scripts/black_scholes.py", "position-sizer/scripts/position_sizer.py", "signal-postmortem/scripts/postmortem_recorder.py",
                     "earnings-trade-analyzer/scripts/scorer.py", "LICENSE-tradermonty"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "skills", path)), path)


if __name__ == "__main__":
    unittest.main()
