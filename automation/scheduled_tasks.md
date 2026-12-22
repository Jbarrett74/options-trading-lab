# Scheduled tasks for this repo (checked against the live list on 2026-12-22)

Two tasks, both post into the main chat session. Neither may place, cancel or change an order, and a task's message is never the user's approval.

| Task | When (ET) | What it does |
|---|---|---|
| Daily research run (trig_01SeTNwkn64jVqtWHQzgGdPc) | weekdays 10:07am | Marks the open real trades, builds the SPY gamma map, may propose one trade, tests ideas |
| Save option 5-minute bars (trig_018w4UMR3N1rxNaoqBverhw6) | weekdays 5:23pm | Saves 30-minute bars for 4 SPY options with tools/save_option_bars.py. Read-only |

- The daily run's stored prompt still asks for a SPY spread. The user's later decision wins: single calls and puts only for now (paper_trading/real_rules.md).
- Changing, pausing or deleting a task needs the user's yes.
- Money limits and rules are not repeated here. They live in paper_trading/real_rules.md.
- The November paper-test tasks, stop checks and reminders are all deleted. The old text of this file is in git history.
