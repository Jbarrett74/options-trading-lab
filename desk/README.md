# Jack's desk

The shared workspace for Jack and Claude, started 2026-12-13 (rules v2).

What lives here
- PREREG.md: the test every strategy must pass before real money. Fixed in advance.
- registry.csv: every strategy variant ever tested, pass or fail.
- specs/: exact rules for each algorithm taken from Jack's GitHub repo lists, one file each.
- lab/engine.py: shared data loader, option pricer (calibrated to real Robinhood quotes) and spread simulator.
- results/: one result file per strategy family.
- notes/: decisions, questions for Jack, daily plans.

Jack's settings
- Tickers SPY, QQQ, IWM. Robinhood account ending 8530, options Level 3.
- Max loss $60 per trade, $200 total open. Claude asks before every real order.
- Gamma checks stay in every live decision.
- Plain answers, numbers first, no hype. Say "not found" when data is missing.

How a day works
1. Claude runs the research and paper side on its own.
2. A real trade is proposed only from a strategy that passed PREREG.md, with the exact spread, limit and max loss.
3. Jack says yes or no.
