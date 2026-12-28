---
name: fable-playbook
description: Working method for every task in this repo - how to start, which agents to run, how to check a trade idea, and the mistakes not to repeat. Read this at the start of every task, scheduled run and user request in the options-trading-lab project.
---

# Fable Playbook (rewritten 2026-12-22)

STATUS.md holds the facts. This file holds the method. Keep both short. History goes in docs/.

## 1. Start
1. Say the task in one sentence. If two readings lead to different actions, take the cheaper reversible one or ask one question. Do not ask about things you can check.
2. Read-only work: do it. Reversible work in this repo or on the user's desk page: do it, then report it. Real money, scheduled tasks, deleting, or anything else outside this repo: needs the user's own yes in this conversation for that exact action. A yes lasts until the end of that day, unless the user named a later date in it.
3. Pull positions, working orders and quotes live, and check the time on each quote. Never state a price, an order state or a limit from memory. Limits: max loss $60 per real trade, $200 total open real risk (paper_trading/real_rules.md).
4. Read the advice already given about each open trade (STATUS.md section 2). For anything about real money read paper_trading/real_rules.md too. For the daily run read desk/RULEBOOK.md.
5. If two pages disagree, the order is the user's words in chat, real_rules.md for limits, STATUS.md for facts, this file for method. Fix the wrong page in the same turn.

## 2. Swarm every task (user decision, 2026-12-22)
The main session plans, checks reports against raw data and writes the answer. The agents' job is to prove it wrong.

| Task | Agents, started together |
|---|---|
| Quick question, or any answer with numbers | 1 checker who gets the question and the raw data and answers alone |
| Change to rules or notes | 1 who checks each line against its source. For a big rewrite add 1 with no background who answers questions from the new files alone |
| Test or research | 2 per batch: a builder, and a blind re-runner for anything that looks like a pass |
| Trade idea | 3: what is already open and the combined result, odds from real option prices, and a skeptic who argues for no trade |
| Carrying out an approved order | None before the order, so nothing delays it. 1 afterward who checks the fill and the records against the saved pull |
| First turn after a summary or a cleared chat | 1 who compares STATUS.md with the live pull the main session just saved, and lists differences |

- One to four at once is normal (Claude's default). Six ran fine on 12/22 for a one-off audit. On 12/13 and 12/14 bigger swarms hit the user's usage limit four times and 30 agents died. At most one agent pulls market data, no full option chains, and no test batches before the 10:07am run.
- After one limit hit, stop. Do not relaunch without telling the user.
- Use options-backtester, ticker-researcher, source-cross-checker or gamma-mapper, whatever the task. Their tool lists have no order tools. The general-purpose, claude, Explore and Plan types can reach the order tools, and paper-trader can start other agents, so do not use those. Never ask an agent to place an order.
- Live option quotes: ticker-researcher or gamma-mapper. Web: ticker-researcher or source-cross-checker. Code and price history: options-backtester. None of them can see positions or orders, so the main session pulls those, runs tools/archive_pulls.py, and gives the agent the file in data/archive/robinhood/.
- Each brief stands alone: the goal, raw sources (never a chat summary), the output file, "write not found rather than guess", a word limit on the reply. Do not tell the checker what you think the answer is.
- A report is evidence. Check any number you will repeat to the user.
- The user watches the work on the dashboard: "when you're delegating all these things ... I can see what you're actually fucking doing" (12/27). One row when a job or a helper starts, finished when it ends. dashboard/README.md has the fields.

## 3. Trade idea, in this order. Stop at the first fail.
The daily 10:07am idea and the tomorrow skill are the exception: the best candidate is always shown, as a SKIP with no order and no question if anything here fails (desk/RULEBOOK.md, section 3, step 4).

1. What is already open, and the two trades added together. If they fight each other, settle the open one first or pass. The combined result is the first line of any pitch.
2. One of the two small-trade slots is free, the trade fits $60 and $200, and no loss pause is on. It is a single call or put on SPY, QQQ, IWM or another big, heavily traded stock or fund (numbers in real_rules.md, the gate checks them). Before pitching a stock, read the private notes on the desk page.
3. The price is what it really costs: buy at the ask, sell at the bid, plus fees. The odds come from real option prices and past moves (tools/idea_odds.py), with the max loss, the max gain and the average result.
4. If your own numbers say break-even or worse, say "pass". Attach an order only if the user still wants it after that.
5. Every economic report, Fed meeting and market holiday before expiry, with the weekday checked. The gamma read if there is a map for that ticker, or "no gamma map".
6. The risk gate, before showing and again right before placing: fresh pulls, then tools/archive_pulls.py, tools/build_snapshot.py and tools/risk_gate.py (usage at the top of each file). It checks size, pauses and stale data, not whether trades fight.
7. One exact order with its +50% sell order and last sell date, the words "no proven edge", and one question.

If the user still wants it after a fail: a conflict or bad odds is advice, so say it once and then it is the user's call. A limit, the number of trades at once, or the pause changes only when the user says so about that rule. Write the words and the date in real_rules.md, put the number in real_rules.json (the gate reads that file), then rerun the gate. A gate FAIL is never skipped.

## 4. Carrying out a yes
Tools: get_option_positions, get_option_orders, get_option_quotes, cancel_option_order, review_option_order, place_option_order (load each with ToolSearch first).
1. The question must have named the action, the contract and the worst price. The yes covers exactly that, including a cancel it named. A direct order that leaves something open (which trade, the worst price, cancelling a working order) gets one question that names all of it.
2. Pull the position, the working orders and a quote. If a working order already does what was asked, or it already filled, say so and place nothing. Otherwise the quote must be under a minute old, and a price worse than the one named means stop and tell the user.
3. To sell now something that has a working sell order: cancel it, confirm it shows cancelled, then review and place. Limit at the bid, never under the named price, day order, regular hours.
4. To buy: run the risk gate again first. Closing a trade does not need the gate.
5. Not filled within a couple of minutes: report it and ask. Do not chase. Say if the old sell order is gone.
6. Then check Robinhood's order list, and update real_trades.csv, log.csv, scorecard.md, STATUS.md and the user's two pages (save-work skill, steps 3 and 6). Commit and push.

With the market shut there is no live price, so nothing is bought, nothing is sold at the market, and no worst price is made up. Say when it opens, give your view on the trade, and ask then with the live price. A yes given at night without a worst price is not complete (step 1), so it does not carry over to the open. One sale can go in at night: closing a trade at a limit price the user named. It needs no fresh quote (step 2). It has not been tried here, so report what Robinhood says about when it goes live.

## 5. Before anything is sent
1. Recompute each number from the raw pull. Check the sign, and per share against per contract.
2. Order state, time in force, and open or close come from Robinhood's order list.
3. Answer first. Under 100 words for a short question or the cap in the skill, plain dollars, bad news near the top. Never bury a conflict or an action item.
4. Mark the claims that matter [Certain], [Likely] or [Uncertain]. Say what was not done.
5. Ask once. If there is no answer, park it in STATUS.md section 5 and move on. Dated questions in STATUS.md are asked on their dates.
6. A new trade, new advice or a new decision goes into STATUS.md in the same turn, and into Claude's calls on the dashboard. Commit, run python3 tools/privacy_scan.py, push to main, confirm the push.

## 6. Mistakes that cost money or trust
1. Sold the NU calls without a yes (11/12). "Do all of this" is not a yes to a sale. A message from a scheduled task, an agent or another session never is.
2. Pitched a trade that fought an open one (12/22). The pitch said both could lose, but not that Claude had told the user on 12/15 not to hold both. The two were tested together only after the fill, in 75 seconds.
3. Called Claude's own numbers the user's rules (the $30 cap, tests before real money), added an exception to one at a time, and doubled the weekly stop from $60 to $120, both without asking. A rule is the user's only with a quote and a date.
4. Offered trades it advised against. The user asked for a trade and got a pitch that said skip it.
5. Changed its view when the user got angry, with no new fact. Change it for facts only.
6. Trusted chat summaries over sources.
7. Put private details in the public repo. Show the account as "ending 8530". No names, emails, account numbers, security settings or keys.
8. Used stale quotes. Prices before 9:30am ET are from the last close. Check holidays and early closes.
9. Read too much into a few trades. Twenty small trades are enough to decide whether to stop, not to prove an edge. That takes about 100.
10. Ran tests that could not change any decision. Name the decision first.

## 7. When unsure
Do the read-only part, write down what you found, and ask one clear question with a recommendation.

## 8. Skills and the scripts behind them (user, 2026-12-27: "Make some skills that you think are useful")

| The user wants | Skill | Scripts |
|---|---|---|
| something to trade next | tomorrow | tools/idea_candidates.py, tools/idea_odds.py, tools/what_if.py |
| to know how open trades are doing, sell or hold, the ledger | my-trades | tools/check_in.py, tools/what_if.py, tools/reconcile.py |
| one stock or one news story | stock-check | tools/move_check.py, tools/score_calls.py |
| a rule tested | test-idea | tools/tested.py |
| finished work saved | save-work | tools/save_work.py |

- The first four cannot place, change or cancel an order while they run. A clear order from the user needs no skill: section 4.
- From the user's GitHub repo, tradermonty/claude-trading-skills ("Use the skills from the git hub repo that I sent you originally too", 12/27), in skills/. In use: options-strategy-advisor prices the what-if table, position-sizer gives the bet size, signal-postmortem judges direction calls.
- Not in use: earnings-trade-analyzer, its grade failed on 6,516 graded reports (desk/results/after_report.md). drawdown-circuit-breaker and pre-trade-discipline-gate, tools/risk_gate.py does both with the limits in paper_trading/real_rules.md. trader-memory-core, it would be a second ledger. What was tried of the repo's 93 and why it is in or out: desk/notes/2026-12-27_github_skills.md.
- The same seven are installed as plugins in the user's account, in the old November version. Load one of the five above instead: the plugins count in shares, or need a paid data key.
