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
2. A real trade is proposed from a strategy that passed PREREG.md, or, since 2026-12-18, as a small trade (one at a time, $60 max loss, +50% take-profit, time-stop date; see paper_trading/real_rules.md). Every proposal gives the exact spread, limit, max loss and odds.
3. Jack says yes or no.
4. At the end of every run or chat session, Claude saves every pull: `python3 tools/archive_pulls.py`, then commits data/archive. Raw Robinhood calls per day are in data/archive/robinhood/, web searches in data/archive/web/, and flat tables of every option quote, option contract and stock quote seen are in data/archive/*.csv.gz. Over time the option quote table becomes our own bid/ask history.
5. paper_trading/scorecard.md is the all-time real-money record, from Robinhood's realized P&L. Update it whenever a real position is marked, opened or closed.
