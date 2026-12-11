"""Rolling pairs-trading backtest, 2012-2024, with results saved to results/.

Every 6 months: choose pairs on the previous 12 months (formation), then trade them for
the next 6 months (trading). Formation and trading never overlap, so every trade is out
of sample. All rules are fixed in advance; nothing is tuned on the results.

Run:   python main.py
Saves: results/daily_returns.csv   daily portfolio returns after and before costs (before interest)
       results/pairs_log.csv       one row per pair per trading window
       results/summary.csv         performance table
       results/by_sector.csv       results grouped by sector
"""
import os
import pandas as pd
from data import load_prices, load_risk_free
from pairs import select_pairs
from backtest import pair_returns
from evaluate import metrics

N_PAIRS = 5                                             # pairs traded per window
COST = 0.001                                            # 0.1% of capital traded
FIRST_TRADE, LAST_TRADE = "2012-01-01", "2024-07-01"    # first and last trading-window starts


def make_windows():
    """(formation_start, formation_end, trade_start, trade_end) for each 6-month window."""
    windows = []
    for trade_start in pd.date_range(FIRST_TRADE, LAST_TRADE, freq="6MS"):    # 1 Jan and 1 Jul
        formation_start = trade_start - pd.DateOffset(years=1)
        formation_end = trade_start - pd.DateOffset(days=1)
        trade_end = trade_start + pd.DateOffset(months=6) - pd.DateOffset(days=1)
        windows.append((formation_start, formation_end, trade_start, trade_end))
    return windows


def run_window(prices, window, cost):
    """Choose pairs on the formation period and trade them over the trading period.

    Capital is split into N_PAIRS equal slots. If fewer pairs qualify, the empty slots
    stay in cash and earn 0, so the result isn't flattered by concentrating capital.
    """
    f_start, f_end, t_start, t_end = window
    pairs = select_pairs(prices.loc[f_start:f_end], n_pairs=N_PAIRS)
    trading = prices.loc[t_start:t_end]

    slots = pd.DataFrame(0.0, index=trading.index, columns=range(N_PAIRS))
    log = []
    for i, (_, pair) in enumerate(pairs.iterrows()):
        rets, executed = pair_returns(trading, pair, cost=cost)
        slots[i] = rets
        log.append({
            "trade_start": t_start,
            "sector": pair["sector"],
            "pair": f"{pair['ticker_a']}/{pair['ticker_b']}",
            "p_value": pair["p_value"],
            "half_life": pair["half_life"],
            "trades": int((executed.diff().abs() > 0).sum()) // 2,    # entry + exit = 1 trade
            "return": (1 + rets).prod() - 1,
        })

    portfolio = slots.mean(axis=1)          # equal weight across all slots, each day
    return portfolio, log


def run_backtest(prices, cost):
    """Every window in turn. Returns (daily portfolio returns, pairs log)."""
    daily, logs = [], []
    for window in make_windows():
        portfolio, log = run_window(prices, window, cost)
        daily.append(portfolio)
        logs.extend(log)
    return pd.concat(daily), pd.DataFrame(logs)


if __name__ == "__main__":
    prices = load_prices()

    # Same pairs and trades in both runs: only the costs differ
    daily, log = run_backtest(prices, cost=COST)
    gross, _ = run_backtest(prices, cost=0.0)

    os.makedirs("results", exist_ok=True)
    # Saved before interest; after-costs first, so evaluate.py's .iloc[:, 0] still reads it
    pd.DataFrame({"after_costs": daily, "before_costs": gross}).to_csv("results/daily_returns.csv")
    log.to_csv("results/pairs_log.csv", index=False)

    # ---- Performance table -------------------------------------------------------------
    # A long/short pair is roughly self-financing: the capital sits as collateral and earns
    # the T-bill rate, so rf is added to the strategy's returns. Its Sharpe ratio then
    # measures the pairs profit itself, the standard way to judge a market-neutral strategy.
    rf = load_risk_free(daily.index)
    spy = prices["SPY"].pct_change().reindex(daily.index).fillna(0)
    rows = {
        "Pairs (after 0.1% costs)": metrics(daily + rf, rf),
        "Pairs (before costs)": metrics(gross + rf, rf),
        "SPY": metrics(spy, rf),
        "Cash (T-bills)": metrics(rf, rf),
    }
    table = pd.DataFrame(rows).T
    table.to_csv("results/summary.csv")

    print(f"{len(log)} pair-windows, {log['trades'].sum()} trades, 2012-2024\n")
    print(table.to_string(formatters={
        "total_return": "{:+.1%}".format, "annual_return": "{:+.2%}".format,
        "annual_vol": "{:.2%}".format, "sharpe": "{:.2f}".format,
        "max_drawdown": "{:.1%}".format}))

    # ---- Results by sector -------------------------------------------------------------
    # Descriptive only: with 17-27 pair-windows per sector these differences may be noise,
    # and dropping sectors because of them would be fitting to the results.
    by_sector = log.groupby("sector").agg(
        pair_windows=("pair", "size"),
        trades=("trades", "sum"),
        avg_return=("return", "mean"),
        share_positive=("return", lambda x: (x > 0).mean()),
    ).sort_values("avg_return", ascending=False)
    by_sector.to_csv("results/by_sector.csv")

    print("\nBy sector (pair returns per 6-month window, after costs):")
    print(by_sector.to_string(formatters={"avg_return": "{:+.2%}".format,
                                          "share_positive": "{:.0%}".format}))