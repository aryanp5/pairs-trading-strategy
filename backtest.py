"""Trading one pair over one trading window: signals, positions, returns and costs."""
import numpy as np
import pandas as pd


def positions_from_z(z, entry_z=2.0, exit_z=0.0):
    """Position decided at each day's close: +1 long the spread, -1 short it, 0 flat.

    Long the spread = buy A, sell B. It profits if the spread rises, so it is opened when
    the spread is unusually LOW (z < -2) and closed once it is back at its mean (z >= 0).
    Short the spread is the mirror image.
    """
    pos = np.zeros(len(z))
    current = 0
    for t, value in enumerate(z):
        if current == 0:
            if value > entry_z:
                current = -1               # spread too high: bet it falls
            elif value < -entry_z:
                current = 1                # spread too low: bet it rises
        elif current == 1 and value >= -exit_z:
            current = 0
        elif current == -1 and value <= exit_z:
            current = 0
        pos[t] = current
    return pd.Series(pos, index=z.index)


def pair_returns(prices, pair, entry_z=2.0, exit_z=0.0, cost=0.001):
    """Daily return on the capital given to one pair over a trading window.

    prices: trading-window prices.  pair: one row from select_pairs (formation-window results).
    Returns (daily returns after costs, position actually held each day).
    """
    a, b = pair["ticker_a"], pair["ticker_b"]
    hedge = pair["hedge_ratio"]

    # Spread and z-score use the FORMATION intercept, hedge ratio, mean and std:
    # recalculating any of them from trading-window data would be look-ahead
    spread = np.log(prices[a]) - pair["intercept"] - hedge * np.log(prices[b])
    z = (spread - pair["spread_mean"]) / pair["spread_std"]

    signal = positions_from_z(z, entry_z, exit_z)
    signal.iloc[-2:] = 0       # no new trades at the very end, so every trade closes in the window

    # Timing: signal at day t's close -> traded at day t+1's close -> earns returns from t+2.
    # Trading at the same close that produced the signal would be unrealistically optimistic.
    executed = signal.shift(1).fillna(0)
    held = executed.shift(1).fillna(0)

    # Hold £1 of A against £hedge of B; dividing by (1 + hedge) gives a return on capital
    ret_a = prices[a].pct_change().fillna(0)
    ret_b = prices[b].pct_change().fillna(0)
    gross = held * (ret_a - hedge * ret_b) / (1 + abs(hedge))

    # Costs: `cost` per unit of capital traded, charged whenever the executed position changes
    costs = cost * executed.diff().abs().fillna(0)
    return gross - costs, executed


if __name__ == "__main__":
    # Example: pairs chosen on 2011, traded over the first half of 2012
    from data import load_prices
    from pairs import select_pairs
    prices = load_prices()
    pairs = select_pairs(prices.loc["2011"])
    trading = prices.loc["2012-01":"2012-06"]
    for _, pair in pairs.iterrows():
        rets, executed = pair_returns(trading, pair)
        n_trades = int((executed.diff().abs() > 0).sum()) // 2
        print(f"{pair['ticker_a']}/{pair['ticker_b']}: {n_trades} trades, "
              f"return {(1 + rets).prod() - 1:+.2%}")