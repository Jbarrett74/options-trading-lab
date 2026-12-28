# The skills of tradermonty/claude-trading-skills, tried 12/27/2026

User, 12/27: "Use the skills from the git hub repo that I sent you originally too". The raw chat log does not hold the message that first sent a repo. This one is taken to be it, because skills/ has held seven of its skills since November and no other repo here has any.

Version tried: commit 9d63d60, 93 skills. 40 of them name an outside data key (FMP, FinViz or Alpaca) in their text or code. No key was used.

In use:
- options-strategy-advisor: its option pricing is behind tools/what_if.py. Its own default volatility is not used, it missed real December middle prices by 67% to 118% in the middle case.
- position-sizer: its Kelly formula gives the bet size in tools/idea_odds.py. Never its share mode: it does not know that a contract is 100 shares, and gives 162 "shares" for a 0.38 option.
- signal-postmortem: its right, wrong or flat rule is behind tools/score_calls.py.
- data-quality-checker, the idea only: weekday and date must match. In tests/test_skills.py.
- lookahead-bias-tester, the idea only: cut the data off at an earlier date and every earlier signal must stay the same. In the test-idea skill, step 5.

Tried and left out:
- earnings-trade-analyzer: its grade does not pick stocks (desk/results/after_report.md).
- pre-trade-discipline-gate and drawdown-circuit-breaker: tools/risk_gate.py does both with our limits.
- trader-memory-core: a second ledger. Its script also starts "uv run" by itself, which can download packages.
- exit-manager: sells at 3% down, 6% up or 2% off the high unless told otherwise. A call bought at 0.59 gets SELL at 0.57, which is within the bid and ask.
- weekly-performance-digest: needs the records of trader-memory-core.
- backtest-expert: a score out of 100 for a test. desk/PREREG.md is stricter.

Not tried: the other 81, read by name and one line only. Most are stock screens that need a key. A screen is a rule like any other, so one of these goes through the test-idea skill before it picks anything.
