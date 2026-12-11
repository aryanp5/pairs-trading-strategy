"""Performance metrics from daily simple returns."""
import numpy as np


def metrics(returns, rf):
    """Standard performance measures.

    returns, rf: daily simple returns on the same dates (rf = risk-free rate).
    Sharpe uses returns in excess of the risk-free rate, annualised with sqrt(252).
    """
    wealth = (1 + returns).cumprod()
    years = len(returns) / 252
    excess = returns - rf
    sd = excess.std()
    return {
        "total_return": wealth.iloc[-1] - 1,
        "annual_return": wealth.iloc[-1] ** (1 / years) - 1,
        "annual_vol": returns.std() * np.sqrt(252),
        # undefined for cash itself, whose excess return is zero every day
        "sharpe": excess.mean() / sd * np.sqrt(252) if sd > 0 else np.nan,
        "max_drawdown": (wealth / np.maximum.accumulate(wealth) - 1).min(),
    }


if __name__ == "__main__":
    # Quick check on saved results (run main.py first). The pairs strategy's capital
    # earns the T-bill rate as collateral, so rf is added to its daily returns.
    import pandas as pd
    from data import load_prices, load_risk_free
    daily = pd.read_csv("results/daily_returns.csv", index_col=0, parse_dates=True).iloc[:, 0]
    rf = load_risk_free(daily.index)
    spy = load_prices()["SPY"].pct_change().reindex(daily.index).fillna(0)
    for name, r in [("Pairs strategy", daily + rf), ("SPY", spy), ("Cash (T-bills)", rf)]:
        m = metrics(r, rf)
        print(f"{name:15s} total {m['total_return']:+8.1%}  annual {m['annual_return']:+6.2%}  "
              f"vol {m['annual_vol']:6.2%}  Sharpe {m['sharpe']:5.2f}  max DD {m['max_drawdown']:6.1%}")