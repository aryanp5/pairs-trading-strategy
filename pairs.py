"""Pair selection: test every same-sector pair for cointegration on the formation window."""
import itertools
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.stattools import coint
from data import SECTORS


def half_life(spread):
    """Days for a gap in the spread to halve.

    Regress each day's change in the spread on the previous day's level:
        change_t = c + theta * spread_(t-1)
    theta < 0 means the spread is pulled back towards its mean; the half-life is -ln(2) / theta.
    """
    lagged = spread.shift(1).iloc[1:]      # drop day 1 from both, so the rows stay aligned
    change = spread.diff().iloc[1:]

    model = sm.OLS(change, sm.add_constant(lagged)).fit()
    theta = model.params.iloc[1]

    if theta >= 0:
        return np.inf                      # no pull back, so a gap never halves
    return -np.log(2) / theta


def test_pair(log_a, log_b):
    """Engle-Granger cointegration test, hedge ratio and spread statistics for one pair.

    Inputs are log prices from the formation window. Everything returned is reused,
    unchanged, in the trading window, so nothing is ever estimated on trading data.
    """
    # coint runs an ADF test on the regression residuals, with MacKinnon critical values
    # that allow for the hedge ratio having been estimated. Note: the result depends
    # slightly on which stock is on the left; each pair is tested in one direction only.
    p_value = coint(log_a, log_b)[1]

    # Hedge ratio: log(A) = intercept + hedge_ratio * log(B) + spread
    model = sm.OLS(log_a, sm.add_constant(log_b)).fit()
    intercept, hedge_ratio = model.params.iloc[0], model.params.iloc[1]
    spread = log_a - intercept - hedge_ratio * log_b

    return {
        "p_value": p_value,
        "intercept": intercept,
        "hedge_ratio": hedge_ratio,
        "spread_mean": spread.mean(),      # used for z-scores in the trading window
        "spread_std": spread.std(),
        "half_life": half_life(spread),
    }


def select_pairs(prices, n_pairs=5, p_max=0.05, max_hl=126):
    """Test all 168 same-sector pairs; keep the n_pairs with the lowest p-values.

    A pair qualifies if it is cointegrated (p < p_max) and reverts fast enough to be traded
    within the 6-month window (half-life < 126 trading days). Returns an empty table if no
    pair qualifies, rather than loosening the rules.
    """
    log_prices = np.log(prices)
    rows = []
    for sector, tickers in SECTORS.items():
        for a, b in itertools.combinations(tickers, 2):     # 28 pairs per sector
            result = test_pair(log_prices[a], log_prices[b])
            if result["p_value"] < p_max and result["half_life"] < max_hl:
                rows.append({"sector": sector, "ticker_a": a, "ticker_b": b, **result})

    if not rows:
        return pd.DataFrame()
    table = pd.DataFrame(rows)
    return table.sort_values("p_value").head(n_pairs).reset_index(drop=True)


if __name__ == "__main__":
    # Example: the pairs chosen from 2011 data (the first formation window)
    from data import load_prices
    pairs = select_pairs(load_prices().loc["2011"])
    print(f"Pairs chosen from 2011 data: {len(pairs)}")
    print(pairs[["sector", "ticker_a", "ticker_b", "p_value", "hedge_ratio", "half_life"]].round(3))