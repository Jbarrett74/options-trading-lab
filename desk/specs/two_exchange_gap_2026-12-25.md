# The same 15-minute Bitcoin bet on two exchanges: is there free money in the gap? (written 2026-12-25, before any recording)

Kalshi (KXBTC15M) and Polymarket US (cpc-btc-updown-15m) both ask whether the 60-second average of CF Benchmarks' BRTI at the end of the window is at or above the average at the start. Same index, same average, a tie pays Yes on both. So Yes on one plus No on the other always pays exactly $1.

## What is recorded
- Best bid and ask with sizes on both, asked for at the same moment, every 2 seconds for at least four full windows. Public pages, no login, no orders.
- A sample counts only if both answers arrive within 1 second of each other.
- The start price of each window on both, to prove it is the same bet.

## What counts as a lock
- Buy Yes on one and No on the other for less than $1 including both taker fees. Kalshi 0.07 x P x (1-P). Polymarket US 0.0695 x P x (1-P) by API (the 70% rebate that ends 12/31 is shown on its own line), 0.11 x P x (1-P) in the app.
- It must still be there in the next sample at least 2 seconds later, at the later prices. That is what a small bot could get.

## What is reported
- Share of samples with a lock, before and after fees. Number of separate locks an hour that last. Cents per contract, contracts on offer, and the dollars all of them together would have paid with $100 a side at most.

## What the answer changes
- Fewer than four lasting locks an hour worth 1 cent or more each: drop it.
- Four or more: a one-week paper run with the full order book, then the user decides. No account, deposit or order from this test.
- One hour on a holiday night is a small sample. It can rule the idea in for more testing, not prove it.

## Changed after the first minute (12/25, 11:42pm ET)
- The first samples looked like locks of up to 9 cents. They were fake. Polymarket's public order book is a stored copy that is refreshed only about every 30 seconds, and Bitcoin had moved in between. Live data there needs an account key.
- So now each fresh Polymarket copy carries its own time stamp, and it is compared with the Kalshi book recorded in that same second (Kalshi is read every second). That gives about 120 fair comparisons an hour.
- "Still there 2 seconds later" can only be checked on the Kalshi side. The drop rule becomes: fewer than 5% of fair comparisons with a lock of 1 cent or more after API fees means drop it.
