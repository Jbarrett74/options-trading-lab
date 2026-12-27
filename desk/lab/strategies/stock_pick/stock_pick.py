"""Which stock to pick for a three-week option. Plan: desk/specs/batch_2026-12-27.md, test 2 (family stock_pick).

python3 -I stock_pick.py DESIGN.csv VALIDATION.pkl OUT.csv      (validation is opened only if a rule passes design)

Readings and data handling, fixed before any result was computed:
- 252 sessions of history: the stock has a close 252 sessions before t. A missing session carries the last close,
  but a trade needs a real open on the buy day and a real close on the sell day, or it is dropped everywhere.
- Top or bottom 5%: rank / number of stocks <= 0.05. Equal values share the better rank, so on days when more than
  5% of all stocks sit at their 252-session high, S1 picks all of them.
- Daily returns are close to close. The 2-day RSI is Wilder's. The average stock (S12) is the plain average return of
  every name with a close that day. S8 needs 252 values of the 20-session range, so 272 sessions.
- t: the average over days divided by its standard error, with days grouped in blocks of 30 sessions of the calendar.
"""
import sys, time
import numpy as np, pandas as pd

HISTORY, HOLD, BLOCK, SHARE = 252, 15, 30, 0.05
RULES = {'S1': (1, 'closest to the 252-session high'), 'S2': (1, 'best return, 252 to 21 sessions ago'),
         'S3': (-1, 'worst return, 252 to 21 sessions ago'), 'S4': (1, 'worst 5-session return'),
         'S5': (-1, 'best 5-session return'), 'S6': (1, 'gap up 4% that held, twice the volume'),
         'S7': (-1, 'gap down 4% that held, twice the volume'), 'S8': (1, '60-session high out of a tight range'),
         'S9': (1, 'above the 200-session average, 2-day RSI under 10'), 'S10': (-1, 'largest one-day gain in 21 sessions'),
         'S11': (1, 'highest volume in 50 sessions, small move'), 'S12': (1, 'best on days the average stock fell 0.5%')}

# Design file, one-day moves beyond -40% or +60%. VRTX +62% on 2013-04-19 is real and stays.
# Spin-offs and a share dividend the file does not adjust for: the name starts a new history on that day.
NEW_HISTORY = {'DISCA': '2014-08-07', 'DISCK': '2014-08-07', 'BAX': '2015-07-01', 'NI': '2015-07-02', 'EBAY': '2015-07-20'}
# Wrong prices, treated as empty: two single cells at half the price, and two whole rows (-30% and +35% for one day, then back).
COLUMNS = ['open', 'high', 'low', 'close', 'volume']
WRONG = [('LNT', '2016-05-19', ['close']), ('CHD', '2014-05-19', ['open']), ('NWL', '2017-09-14', COLUMNS), ('MRO', '2017-09-14', COLUMNS)]
FUNDS = set('ARKK ASHR EEM EWC EWT EWZ FXI GDX IAU IWM KWEB MAGS MTUM QQQ QTUM SLV SPCX SPY TLT XLB XLE XLF XLP XLU'.split())


def load_design(path):
    rows = pd.read_csv(path)
    P = {k: rows.pivot(index='date', columns='Name', values=k).astype(float) for k in COLUMNS}
    for name, day, cells in WRONG:
        for k in cells:
            P[k].loc[day, name] = np.nan
    for name, day in NEW_HISTORY.items():
        for x in P.values():
            x[name + ' new'] = x[name].where(x.index >= day)
            x[name] = x[name].where(x.index < day)
    return P


def load_validation(path):
    tables = {name: x for name, x in pd.read_pickle(path).items() if name not in FUNDS}
    return {k: pd.DataFrame({name: x[k[0]] for name, x in tables.items()}).sort_index().astype(float) for k in COLUMNS}


def signals(P):
    """Uses rows up to the close of t only. Returns the stocks with enough history, the normal daily move and each rule's picks."""
    real, C, O, V = P['close'].notna(), P['close'].ffill(), P['open'], P['volume']
    H, L = P['high'].fillna(C), P['low'].fillna(C)
    ok = real & C.shift(HISTORY).notna()
    r = C / C.shift(1) - 1
    sd = r.rolling(60).std()
    top = lambda x: x.where(ok).rank(axis=1, ascending=False, method='min', pct=True) <= SHARE
    bottom = lambda x: x.where(ok).rank(axis=1, method='min', pct=True) <= SHARE

    year, week = C.shift(21) / C.shift(252) - 1, C / C.shift(5) - 1
    gap, busy = O / C.shift(1) - 1, V >= 2 * V.shift(1).rolling(20).mean()
    width = (H.rolling(20).max() - L.rolling(20).min()) / C
    tight = width.rolling(252).rank(pct=True) <= 0.20
    gain, loss = (C.diff().mul(s).clip(lower=0).ewm(alpha=1 / 2, adjust=False).mean() for s in (1, -1))
    rsi = 100 * gain / (gain + loss)
    fell = (r.where(real).mean(axis=1) <= -0.005).astype(float)
    n_fell = fell.rolling(60).sum()
    on_bad_days = r.mul(fell, axis=0).rolling(60).sum().div(n_fell.where(n_fell >= 5), axis=0)

    picks = {'S1': top(C / C.rolling(252).max()), 'S2': top(year), 'S3': bottom(year), 'S4': bottom(week), 'S5': top(week),
             'S6': (gap >= 0.04) & (P['close'] >= O) & busy, 'S7': (gap <= -0.04) & (P['close'] <= O) & busy,
             'S8': (C >= C.rolling(60).max()) & tight.shift(1, fill_value=False),
             'S9': (C > C.rolling(200).mean()) & (rsi < 10), 'S10': top(r.rolling(21).max()),
             'S11': (V >= V.rolling(50).max()) & (r.abs() < sd), 'S12': top(on_bad_days)}
    return ok.to_numpy(), sd.to_numpy(), {k: (x & ok).to_numpy() for k, x in picks.items()}


def outcomes(P, sd):
    """Buy at the open of t+1, sell at the close of the 15th session, buy day first. Raw return, and in normal 15-session moves."""
    raw = (P['close'].shift(-HOLD) / P['open'].shift(-1) - 1).to_numpy()
    return raw, raw / (sd * HOLD ** 0.5)


def day_average(x, who):
    good = who & np.isfinite(x)
    n = good.sum(axis=1)
    return np.where(good, x, 0).sum(axis=1) / np.where(n > 0, n, np.nan), n


def block_t(x):
    day = np.flatnonzero(np.isfinite(x))
    block, mean = day // BLOCK, x[day].mean()
    sums, g = np.bincount(block, x[day] - mean), len(np.unique(block))
    return mean * len(day) / np.sqrt((sums ** 2).sum() * g / (g - 1))


def evaluate(who, side, ok, raw, move):
    mine, n = day_average(move, who)
    excess = side * (mine - day_average(move, ok)[0])
    return {'days': int((n > 0).sum()), 'picks_per_day': n[n > 0].mean(), 'average_move': side * np.nanmean(mine),
            'excess': np.nanmean(excess), 't': block_t(excess), 'raw_return_pct': 100 * side * np.nanmean(day_average(raw, who)[0])}


def verdict(e, t_bar):
    if not e['excess'] > 0:
        return 'fail: excess not above zero'
    if not e['t'] >= t_bar:
        return f'fail: t under {t_bar}'
    return 'pass' if e['average_move'] >= 0.10 else 'fail: average move under 0.10'


def run_checks(P, ok, sd, picks, raw, move):
    future = pd.DataFrame(raw).where(ok).rank(axis=1, ascending=False, method='min', pct=True).to_numpy() <= SHARE
    cheat = evaluate(future, 1, ok, raw, move)
    print(f"check 1, cheating rule: excess {cheat['excess']:+.2f}, t {cheat['t']:.1f} (must be above 10)")

    ts = []
    for seed in range(200):
        u = np.where(ok, np.random.default_rng(seed).random(ok.shape), 2)
        who = np.zeros_like(ok)
        np.put_along_axis(who, np.argpartition(u, 25, axis=1)[:, :25], True, axis=1)
        ts.append(evaluate(who & ok, 1, ok, raw, move)['t'])
    calm = np.mean(np.abs(ts) < 2)
    print(f'check 2, 200 random picks: {calm:.1%} stay under t 2 either way (must be 90%), t from {min(ts):.2f} to {max(ts):.2f}')

    days = np.sort(np.random.default_rng(0).choice(np.flatnonzero(ok.any(axis=1)), 20, replace=False))
    same = compared = 0
    for i in days:
        ok2, sd2, picks2 = signals({k: x.iloc[:i + 1] for k, x in P.items()})
        same += np.array_equal(ok2[i], ok[i]) and np.array_equal(sd2[i], sd[i], equal_nan=True) and all(np.array_equal(picks2[k][i], picks[k][i]) for k in picks)
        compared += sum(int(picks[k][i].sum()) for k in picks)
    print(f'check 3, data cut off at 20 random days: {same} of 20 days unchanged, {compared} picks compared')
    if not (cheat['t'] > 10 and calm >= 0.90 and same == 20):
        sys.exit('A check failed. No rule was read.')


def main(design_path, validation_path, out_path):
    start = time.time()
    P = load_design(design_path)
    ok, sd, picks = signals(P)
    raw, move = outcomes(P, sd)
    dates, live = P['close'].index, np.flatnonzero((ok & np.isfinite(move)).any(axis=1))
    print(f'design: {len(dates)} sessions, signals {dates[live[0]]} to {dates[live[-1]]}, {len(live)} days, '
          f'{(ok & np.isfinite(move)).sum() / len(live):.0f} stocks a day, {(ok & ~np.isfinite(move))[live].sum()} stock-days dropped for a missing buy or sell price')
    run_checks(P, ok, sd, picks, raw, move)
    everyone, everyone_raw = np.nanmean(day_average(move, ok)[0]), 100 * np.nanmean(day_average(raw, ok)[0])
    print(f'all stocks: average move {everyone:+.3f} for calls, {-everyone:+.3f} for puts (raw {everyone_raw:+.2f}% and {-everyone_raw:+.2f}%)')

    table = []
    for k, (side, text) in RULES.items():
        e = evaluate(picks[k], side, ok, raw, move)
        table.append({'rule': k, 'side': 'call' if side > 0 else 'put', 'pick': text, **{'design_' + a: b for a, b in e.items()}, 'design_verdict': verdict(e, 3.0)})
    passed = [row for row in table if row['design_verdict'] == 'pass']
    if passed:
        P = load_validation(validation_path)
        ok, sd, picks = signals(P)
        raw, move = outcomes(P, sd)
        for row in passed:
            e = evaluate(picks[row['rule']], RULES[row['rule']][0], ok, raw, move)
            row.update({**{'validation_' + a: b for a, b in e.items()}, 'validation_verdict': verdict(e, 2.0)})
    out = pd.DataFrame(table).round(4)
    out.to_csv(out_path, index=False)
    print(out.drop(columns='pick').to_string(index=False))
    print('validation opened for', [row['rule'] for row in passed] if passed else 'no rule, the file was not opened')
    print(f'{time.time() - start:.0f} seconds')


if __name__ == '__main__':
    main(*sys.argv[1:])
