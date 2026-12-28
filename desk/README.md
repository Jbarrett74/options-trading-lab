# The desk

The shared workspace for the user and Claude, started 2026-12-13 (rules v2). Facts and open trades are in STATUS.md. The method and the agent swarm are in .claude/skills/fable-playbook/SKILL.md.

What lives here
- RULEBOOK.md: how a trading day runs.
- PREREG.md: the test every strategy must pass before it can trade as a strategy. Fixed in advance.
- registry.csv: strategy variants tested, pass or fail.
- ideas.csv: the daily idea, its odds, TAKE or SKIP, and later what it would have made.
- calls.csv: every up or down call given to the user, and how it turned out (tools/score_calls.py).
- idea_scan.json: the live market scan the daily idea starts from (steps in tools/idea_candidates.py).
- specs/: exact rules for each algorithm taken from the user's GitHub repo lists, one file each.
- lab/engine.py: data loader, option pricer (calibrated to real Robinhood quotes) and spread simulator.
- results/: one result file per strategy family.
- notes/: decisions, ideas to test, data quality.
- ../automation/scheduled_tasks.md: the two scheduled runs.
- ../dashboard/README.md: the user's live page. Open trades, gamma, delta and theta, morning prices, every test, and what each helper did.

Settings
- Single calls and puts on any big, heavily traded stock or fund. Robinhood account ending 8530, options Level 3.
- Max loss $60 per trade, $200 total open. Claude asks before every real order.
- Plain answers, numbers first, no hype. Say "not found" when data is missing.

How a day works
1. Claude runs the research and paper side on its own.
2. A real trade is proposed as a small trade (two at a time, $60 max loss each, +50% take-profit, last date to sell; see paper_trading/real_rules.md), or from a strategy that passed PREREG.md. None has. Every proposal gives the exact option, limit, max loss and odds.
3. The user says yes or no.
4. At the end of a run Claude saves the raw pulls (`python3 tools/archive_pulls.py`, which masks account details), commits, and refreshes the dashboard.
5. paper_trading/scorecard.md is the all-time real-money record. Update it whenever a real position is marked, opened or closed.
