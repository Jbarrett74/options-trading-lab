---
name: test-idea
description: "Tests a trading rule on past prices, from plan to verdict. Use when the user says test, backtest or try it, wants a real strategy or an edge, or asks if a rule, indicator, signal or bot works, and when the daily run reaches its research step. Examples: test the sell rule, a real strategy you havent tested before, does this actually make money. Not for picking a trade to place (tomorrow)."
argument-hint: "[rule to test]"
disallowed-tools:
  - mcp__Robinhood_Trading__place_option_order
  - mcp__Robinhood_Trading__place_equity_order
  - mcp__Robinhood_Trading__place_advanced_order
  - mcp__Robinhood_Trading__place_crypto_order
  - mcp__Robinhood_Trading__replace_option_order
  - mcp__Robinhood_Trading__cancel_option_order
  - mcp__Robinhood_Trading__cancel_equity_order
  - mcp__Robinhood_Trading__cancel_advanced_order
  - mcp__Robinhood_Trading__cancel_crypto_order
  - mcp__Robinhood_Trading__exercise_option
  - mcp__Robinhood_Trading__cancel_option_exercise
  - mcp__Robinhood_Trading__decline_trade_approval
---

# Test a rule

More than 500 versions have been tested here and none passed. With that many tries some will look good by luck, so the work is in making luck hard. The bar is desk/PREREG.md and it does not move.

No orders here. The order tools are off until the turn ends, so a question can never turn into a trade. If the user says yes to an order while this is running, stop, finish with the exact order in one line, and ask them to say yes to it once more. Only that second yes sends it. If it is not clear which trade they mean, or the market is shut, answer as in playbook section 4.

## Steps

1. **Name the decision.** One sentence: "If it passes we will..., if it fails we will...". If both ends are the same, do not run it, and tell the user why.
2. **Has it been done?** `python3 tools/tested.py WORDS` with two or three different wordings, then the queue and the "Closed" line at the top of desk/notes/idea_backlog.md and the "Considered and not run" lists in desk/specs. The same rule on the same days is not a test. New stocks, years or days are. Retired kinds stay retired.
3. **Pick the data.** Read desk/notes/data_quality.md first: wrong highs, times that are already New York time, closes that are really 4:15pm, files sorted newest first. Real prices of expired options: any stock that expired from January 2025 with desk/lab/strategies/earnings_run/pull/harvest.py, and daily closes for SPY, QQQ and IWM from January 2018 (desk/PREREG.md, the 12/14 amendment). Say in the plan what has already been seen of this data.
4. **Write the plan before any result.** desk/specs/, commit and push it, then run. It holds the exact rule, the minute you know the signal, the price you then pay, the exit, the costs, every version you will try, the bar, and what would stop it early.
5. **Build it.** Reuse the nearest script in desk/lab/strategies. Buy only after the signal is known. In exit_rule/real.py use gap=False, because the other setting invents good sales at the open. Then run three controls: a version that cheats by knowing tomorrow must win big, random days must lose about the costs, and with the data cut off at three earlier dates every earlier signal must come out the same (`checks()` in desk/lab/strategies/after_report/after_report.py has the first and the third to copy). If one is off, the code is wrong and there is no result yet.
6. **Swarm.** A builder, and a blind re-runner who gets the plan and the data and not your numbers. Give it every rule in full, the sale at +50% included.
7. **Judge.** Design years first, stop at the first fail. No extra version after seeing a result. Validation and holdout get one look each.
8. **Log every version**, passed or not, in desk/registry.csv, with a write-up in desk/results and a plain name for each new code (dashboard/README.md, Refresh, step 1, the user reads those). Update the count in STATUS.md section 4 from `python3 tools/tested.py --count`, and mark the line in the backlog. Then the save-work skill.

On a market day no test batch starts before the trade part of the 10:07am run is done. Keep each script near a minute and run independent parts at the same time, at most four.

## The answer

Under 120 words. Pass or fail first, then what was tested in one sentence, how many trades, the average per trade in dollars after costs, what it lost to (random days, doing nothing), and what changes now. A near miss is a fail. Never call it an edge.

## Traps

- A result that looks great is a bug until the re-runner gets it too. Look-ahead, wrong time zones and bad option highs have each produced one here.
- More than 20 versions in a kind raises the bar (desk/PREREG.md, pass bar 4).
- Stock moves are not option results. Say which one was tested.
