"""Rules must say the same thing everywhere. paper_trading/real_rules.md is the source; the JSON the
risk gate reads, CLAUDE.md, the rulebook, the desk README and the playbook must agree with it."""
import json, os, re, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(rel):
    with open(os.path.join(ROOT, rel)) as f:
        return f.read()


R = json.loads(read("paper_trading/real_rules.json"))


class Drift(unittest.TestCase):
    def test_json_matches_real_rules_md(self):
        md = read("paper_trading/real_rules.md")
        self.assertIn(f"Max loss ${R['per_trade_max_loss']:.0f} per trade including fees", md)
        self.assertIn(f"Total open real risk ${R['total_open_risk']:.0f}", md)
        self.assertIn(f"${R['kill_switch']['weekly_realized_loss']:.0f} realized loss in a week", md)
        self.assertIn(f"{R['kill_switch']['loss_streak']} losses in a row", md)
        sm = R["sleeves"]["small"]
        many = {1: "One small trade", 2: "Two small trades", 3: "Three small trades"}[sm["max_open"]]
        self.assertIn(f"{many} open at a time, max loss ${sm['max_loss']:.0f} each including fees", md)
        self.assertIn(f"+{sm['take_profit_pct']}% of the debit", md)
        self.assertIn("not only " + ", ".join(R["allowed_tickers"]), md)
        self.assertEqual(R["single_legs_only"], "- Single calls and puts only for now" in md)
        for o in sm["outside_count"]:
            self.assertIn("The IWM put spread opened 2026-12-15 does not count", md, o)
        o = R["other_tickers"]
        self.assertIn(f"at least ${o['min_size'] / 1e9:.0f} billion in size and {o['min_avg_daily_shares'] / 1e6:.0f} million shares traded a day", md)
        self.assertIn(f"bid/ask gap of {o['max_option_gap_pct']}% or less and open interest of {o['min_open_interest']} or more", md)
        for o in R.get("overrides", []):
            self.assertIn(o["id"], read(o["recorded_in"]))

    def test_other_files_agree(self):
        per, tot, small = (f"${R['per_trade_max_loss']:.0f}", f"${R['total_open_risk']:.0f}", f"${R['sleeves']['small']['max_loss']:.0f}")
        claude = read("CLAUDE.md")
        self.assertIn(f"{per} max loss per trade, {tot} total open risk", claude)
        self.assertIn(f"{small} max loss", claude)
        self.assertIn("tools/risk_gate.py", claude)
        rb = read("desk/RULEBOOK.md")
        for x in (f"{per} max loss per trade", f"{tot} total open real risk", f"${R['kill_switch']['weekly_realized_loss']:.0f} realized loss",
                  f"max loss {small}", "tools/risk_gate.py"):
            self.assertIn(x, rb)
        readme = read("desk/README.md")
        self.assertIn(f"Max loss {per} per trade, {tot} total open", readme)
        self.assertIn(f"{small} max loss", readme)
        self.assertIn(f"max loss {per} per real trade, {tot} total open real risk", read(".claude/skills/fable-playbook/SKILL.md"))
        self.assertIn(f"${R['fee_per_contract_per_leg']:.2f} per contract per leg each way", read("desk/PREREG.md"))

    def test_stale_statements_are_marked(self):
        self.assertNotIn("Robinhood rejects agent multi-leg orders", read(".claude/skills/fable-playbook/SKILL.md"))
        status = read("STATUS.md")
        for line in status.splitlines():
            if line.startswith("## Standing rules"):
                self.assertIn("SUPERSEDED", line)
            if "Real cap is $160 total" in line or "MULTI-LEG orders are still rejected" in line:
                self.assertRegex(line, "SUPERSEDED|OUT OF DATE")

    def test_core_stays_short_and_real(self):
        self.assertLessEqual(len(read("STATUS.md").split()), 1200, "STATUS.md is over its cap, move old items to docs/status_history.md")
        core = ("CLAUDE.md", "STATUS.md", ".claude/skills/fable-playbook/SKILL.md", "desk/README.md", "desk/RULEBOOK.md",
                "paper_trading/real_rules.md", "automation/scheduled_tasks.md")
        for page in core:
            for m in re.findall(r"(?<![\w/])((?:desk|docs|tools|paper_trading|automation|data|managed_agents|\.claude)/[\w./-]+)", read(page)):
                self.assertTrue(os.path.exists(os.path.join(ROOT, m.rstrip(".,)"))), f"{page} names {m}, which does not exist")

    @unittest.skip("known drift, the user decides: managed_agents/agents/*.md still use the v1 $45 and $125 limits; "
                   "they deploy only with `ant apply` from the user's computer (audit 2026-12-19)")
    def test_managed_agents(self):
        for f in ("agents/desk-lead.md", "agents/quant-backtester.md", "agents/risk-auditor.md",
                  "agents/trade-structurer.md", "deployments/premarket.md"):
            self.assertNotRegex(read(f"managed_agents/{f}"), r"\$45\b|\$125\b")


if __name__ == "__main__":
    unittest.main()
