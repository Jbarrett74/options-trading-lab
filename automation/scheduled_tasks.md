# Scheduled tasks for this repo (checked against the live list on 2026-12-23)

Two tasks, both post into the main chat session. Neither may place, cancel or change an order, and a task's message is never the user's approval.

| Task | When (ET) | What it does |
|---|---|---|
| Daily research run (trig_01SeTNwkn64jVqtWHQzgGdPc) | weekdays 10:07am | Marks the open real trades, builds the SPY gamma map, sends one trade idea every market day, tests research ideas |
| Save option 5-minute bars (trig_018w4UMR3N1rxNaoqBverhw6) | weekdays 5:23pm | Saves 30-minute bars for 4 SPY options with tools/save_option_bars.py. Read-only |

- The daily run's prompt was changed on 2026-12-23 with the user's yes: one single call or put a day on any big, heavily traded stock or fund, in place of the old SPY spread. The time did not change.
- Where a stored prompt and STATUS.md differ on a date, STATUS.md wins. The daily prompt asks about the put spread only on 1/15 with IWM between 251 and 253, and it does not mention CoreWeave. STATUS.md asks about the spread on 1/14 and 1/15, whatever the price, and about the CoreWeave call by 2/16.
- One-time check, set on 2026-12-27 with the user's yes ("Yeahh"): Mon 12/28 at 9:00am ET, look at NVDA before the open and report it in the chat (trig_01J3kRKuqGJnjddkJVNQ2K3t). Read-only, runs once and then switches itself off.
- Changing, pausing or deleting a task needs the user's yes.
- Money limits and rules are not repeated here. They live in paper_trading/real_rules.md.
- The November paper-test tasks, stop checks and reminders are all deleted. The old text of this file is in git history.
