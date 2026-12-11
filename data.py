"""Download and cache the data: daily prices for a fixed stock universe, SPY, and T-bill rates."""
import os
import pandas as pd
import yfinance as yf

# The universe is fixed in advance: 8 large US stocks in each of 6 sectors, all listed
# for the whole 2011-2024 period. Pairs are only ever formed WITHIN a sector.
SECTORS = {
    "Banks":            ["JPM", "BAC", "C", "WFC", "GS", "MS", "USB", "PNC"],
    "Energy":           ["XOM", "CVX", "COP", "EOG", "SLB", "OXY", "HAL", "DVN"],
    "Consumer Staples": ["KO", "PEP", "PG", "CL", "KMB", "GIS", "HSY", "MDLZ"],
    "Utilities":        ["DUK", "SO", "D", "AEP", "EXC", "XEL", "ED", "PEG"],
    "Industrials":      ["HON", "MMM", "CAT", "DE", "UNP", "CSX", "NSC", "LMT"],
    "Healthcare":       ["JNJ", "PFE", "MRK", "ABT", "LLY", "BMY", "AMGN", "MDT"],
}
TICKERS = [stock for sector in SECTORS.values() for stock in sector]

START, END = "2011-01-01", "2025-01-01"
PRICES_CSV = "data/prices.csv"
RF_CSV = "data/tbill.csv"


def download_prices(tickers, start=START, end=END):
    """Daily closing prices adjusted for splits and dividends, one column per ticker."""
    data = yf.download(tickers, start=start, end=end, auto_adjust=True, progress=False)
    if data.empty:
        raise ValueError("No data returned.")
    prices = data["Close"]

    # Yahoo sometimes drops a ticker from a large request. Stop rather than save gaps:
    # a failed download only needs re-running, but a bad cached file would corrupt every run.
    missing = [t for t in tickers if t not in prices.columns or prices[t].isna().all()]
    if missing:
        raise ValueError(f"No data for: {missing}. Yahoo may have dropped them; try again.")
    return prices[tickers]


def load_prices():
    """Download once, then reuse the saved CSV so every run uses identical data."""
    if os.path.exists(PRICES_CSV):
        return pd.read_csv(PRICES_CSV, index_col=0, parse_dates=True)
    prices = download_prices(TICKERS + ["SPY"])    # SPY is only used as a benchmark
    os.makedirs("data", exist_ok=True)
    prices.to_csv(PRICES_CSV)
    return prices


def load_risk_free(index):
    """Daily risk-free return on the given dates, from the 13-week T-bill yield (^IRX)."""
    if os.path.exists(RF_CSV):
        rate = pd.read_csv(RF_CSV, index_col=0, parse_dates=True).iloc[:, 0]
    else:
        rate = yf.download("^IRX", start=START, end=END,
                           auto_adjust=True, progress=False)["Close"]
        if isinstance(rate, pd.DataFrame):      # yfinance returns a one-column table
            rate = rate.iloc[:, 0]
        os.makedirs("data", exist_ok=True)
        rate.to_csv(RF_CSV)

    # The bond market closes on a few days the stock market is open: use the last known rate
    rate = rate.reindex(index).ffill()
    # ^IRX is an annual percentage (4.5 = 4.5% a year); convert to a daily compounded return
    return (1 + rate / 100) ** (1 / 252) - 1


if __name__ == "__main__":
    # Data checks: every ticker present for the whole period, with no gaps
    prices = load_prices()
    print(f"{prices.shape[1]} tickers, {len(prices)} days: "
          f"{prices.index[0]:%Y-%m-%d} to {prices.index[-1]:%Y-%m-%d}")
    first_day = prices.apply(lambda s: s.first_valid_index())
    late = first_day[first_day > prices.index[0]]
    print("Tickers starting late:", "none" if late.empty else late.to_dict())
    print("Missing values per ticker (max):", int(prices.isna().sum().max()))

    rf = load_risk_free(prices.index)
    print(f"Average T-bill rate: {(1 + rf).prod() ** (252 / len(rf)) - 1:.2%} a year")