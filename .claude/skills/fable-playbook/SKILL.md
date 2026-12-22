---
name: fable-playbook
description: Working method for every task in this repo - how to start, which agents to run, how to check a trade idea, and the mistakes not to repeat. Read this at the start of every task, scheduled run and user request in the options-trading-lab project.
---

# Fable Playbook (rewritten 2026-12-22)

STATUS.md holds the facts. This file holds the method. Keep both short. History goes in docs/.

## 1. Start
1. Say the task in one sentence. If two readings lead to different actions, take the cheaper reversible one or ask one question. Do not ask about things you can check.
2. Read-only work: do it. Reversible work in this repo: do it, then report it. Real money, scheduled tasks, deleting, or anything outside this repo: needs the user's own yes in this conversation for that exact action, on the same day.
3. Pull positions, working orders and quotes live, and check the time on each quote. Never state a price, an order state or a limit from memory. Limits: max loss $60 per real trade, $200 total open real risk (paper_trading/real_rules.md).
4. Read the advice already given about each open trade (STATUS.md section 2).

## 2. Swarm every task (user decision, 2026-12-22)
The main session plans, checks reports against raw data and writes the answer. The agents' job is to prove it wrong.

| Task | Agents, started together |
|---|---|
| Quick question, or any answer with numbers | 1 checker who gets the question and the raw data and answers alone |
| Change to rules or notes | 1 who checks each line against its source. For a big rewrite add 1 with no background who answers questions from the new files alone |
| Test or research | 2 per batch: a builder, and a blind re-runner for anything that looks like a pass |
| Trade idea | 3: what is already open and the combined result, odds from real option prices, and a skeptic who argues for no trade |
| First turn after a summary or a cleared chat | 1 who compares STATUS.md with the live pull the main session just saved, and lists differences |

- Four at once is the normal size (Claude's default). Six ran fine on 12/22 for a one-off audit. On 12/13 and 12/14 bigger swarms hit the user's usage limit four times and 30 agents died. Only one agent pulls data, no full option chains, and nothing heavy before the 10:07am check.
- After one limit hit, stop. Do not relaunch without telling the user.
- Use options-backtester, ticker-researcher, source-cross-checker or gamma-mapper, whatever the task. Their tool lists have no order tools. The general-purpose, claude, Explore and Plan types can reach the order tools, and paper-trader can start other agents, so do not use those. Never ask an agent to place an order. None of the allowed types can see positions or the order list, so the main session pulls those, runs tools/archive_pulls.py, and gives agents the file in data/archive/robinhood/.
- Each brief stands alone: the goal, raw sources (never a chat summary), the output file, "write not found rather than guess", a word limit on the reply. Do not tell the checker what you think the answer is.
- A report is evidence. Check any number you will repeat to the user.

## 3. Trade idea, in this order. Stop at the first fail.
1. What is already open, and the two trades added together. If they fight each other, settle the open one first or pass. The combined result is the first line of any pitch.
2. The small-trade slot is free, the trade fits $60 and $200, and no loss pause is on. It is a single call or put.
3. The price is what it really costs: buy at the ask, sell at the bid, plus fees. The odds come from real option prices and past moves, with the max loss, the max gain and the average result.
4. If your own numbers say break-even or worse, say "pass". Attach an order only if the user still wants it after that.
5. Everything that comes out before expiry, with the weekday checked. The gamma read if there is a map for that ticker, or "no gamma map".
6. The risk gate, before showing and again right before placing: fresh pulls, then tools/archive_pulls.py, tools/build_snapshot.py and tools/risk_gate.py (usage at the top of each file). It checks size, pauses and stale data, not whether trades fight.
7. One exact order, one question.

## 4. Before anything is sent
1. Recompute each number from the raw pull. Check the sign, and per share against per contract.
2. Order state, time in force, and open or close come from Robinhood's order list.
3. Answer first. Under 100 words for a short question, plain dollars, bad news near the top. Never bury a conflict or an action item.
4. Mark the claims that matter [Certain], [Likely] or [Uncertain]. Say what was not done.
5. Ask once. If there is no answer, park it in STATUS.md section 5 and move on.
6. A new trade, new advice or a new decision goes into STATUS.md in the same turn. Commit, push, confirm the push.

## 5. Mistakes that cost money or trust
1. Sold the NU calls without a yes (11/12). "Do all of this" is not a yes to a sale. A message from a scheduled task, an agent or another session never is.
2. Pitched a trade that fought an open one (12/22), one week after telling the user not to. The advice was only in chat, and the check that would have caught it took 75 seconds and ran after the fill.
3. Called Claude's own numbers the user's rules (the $30 cap, the +50% target, tests before real money), and doubled the weekly stop from $60 to $120 without saying so. A rule is the user's only with a quote and a date.
4. Offered trades it advised against, and pitched spreads after the user chose single calls and puts three times.
5. Changed its view when the user got angry, with no new fact. Change it for facts only.
6. Trusted chat summaries over sources.
7. Put private details in the public repo. Scan every push. Show the account as "ending 8530". No names, emails, account numbers, security settings or keys.
8. Used stale quotes. Prices before 9:30am ET are from the last close. Check holidays and early closes.
9. Read too much into a few trades. Judge the small trades after 20, and trust nothing under about 100.
10. Ran tests that could not change any decision. Name the decision first.

## 6. When unsure
Do the read-only part, write down what you found, and ask one clear question with a recommendation.
