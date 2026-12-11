# Sector Pairs Trading: Does Cointegration Still Pay?

A cointegration-based pairs trading strategy on 48 large US stocks in six sectors, tested out of sample over 2012–2024 with 26 rolling windows, next-day execution and transaction costs.

**Main finding:** after 0.1% costs the strategy earned **about 0.6% a year more than cash**, with a **Sharpe ratio of 0.15**, which is not statistically distinguishable from zero. Costs took roughly half of the gross edge, and almost all of what remained came from a single six-month window (H1 2021). This is consistent with published evidence that simple pairs trading has largely stopped paying.

![Growth of £1](figures/equity.png)

---

## Why this project

Pairs trading is one of the oldest statistical arbitrage ideas: find two stocks whose prices move together, wait for them to drift apart, then bet on the gap closing. The classic study (Gatev, Goetzmann & Rouwenhorst, 2006) reported annualised excess returns of up to 11%, but later work found those profits declining sharply. The aim here was to test a standard version of the strategy honestly on recent data, with every rule fixed before looking at any results.

## Method

| | |
|---|---|
| **Universe** | 48 large US stocks, 8 in each of 6 sectors (Banks, Energy, Consumer Staples, Utilities, Industrials, Healthcare), chosen in advance. Daily adjusted closes from Yahoo Finance, 2011–2024 |
| **Rolling windows** | Choose pairs on 12 months of data (formation), trade them for the next 6 months (trading), then roll forward 6 months. 26 trading windows, 2012–2024, all out of sample |
| **Pair selection** | Every same-sector pair (168 per window) is tested with the Engle–Granger cointegration test on log prices. Keep pairs with p < 0.05 and a mean-reversion half-life under 126 trading days; trade the 5 with the lowest p-values |
| **Spread** | `log(A) − a − b·log(B)`, with intercept `a` and hedge ratio `b` estimated by OLS in the formation window and never re-estimated |
| **Trading rule** | z-score of the spread, using the formation mean and standard deviation. Enter when \|z\| > 2, exit when z returns to 0, and close any open trade at the end of the window |
| **Execution** | A signal at one day's close is traded at the next day's close, so a trade never uses the price that triggered it |
| **Costs** | 0.1% of capital traded, on every entry and exit |
| **Portfolio** | Capital split equally across 5 slots; unused slots stay in cash |
| **Benchmarks** | Cash (13-week T-bills) and SPY |

Because a long/short pair is roughly self-financing, the strategy's capital is assumed to sit as collateral earning the T-bill rate. Its Sharpe ratio therefore measures the pairs profit itself.

## Results (2012–2024)

| Strategy | Total return | Annual return | Volatility | Sharpe | Max drawdown |
|---|---|---|---|---|---|
| Pairs, after 0.1% costs | +28.3% | +1.94% | 4.67% | **0.15** | −10.6% |
| Pairs, before costs | +38.7% | +2.55% | 4.67% | 0.28 | −10.3% |
| SPY | +491.0% | +14.67% | 16.44% | 0.83 | −33.7% |
| Cash (T-bills) | +19.0% | +1.35% | 0.11% | – | 0% |

130 pair-windows and 194 round-trip trades in total.

## What the results show

**1. The edge is small and not statistically significant.** After costs the strategy beat cash by about 0.6% a year. A Sharpe ratio of 0.15 over 13 years gives a t-statistic of roughly 0.15 × √13 ≈ 0.5, far below the ~2 needed to rule out luck.

**2. Transaction costs took about half of it.** Before costs the Sharpe ratio was 0.28 (about 1.2% a year above cash). The same pairs and trades were used in both runs, so the difference is purely costs.

**3. It is no better than a coin flip window by window, and its best result was one concentrated bet.** 13 of the 26 windows were positive. One window, H1 2021, returned +8.4%; the other 25 windows combined returned about −0.5% before interest. Without that single period the strategy would have earned nothing over cash. And that window was not diversified: three of its five pairs were 3M (MMM) against a railroad (UNP, NSC and CSX), returning +8.6%, +12.5% and +15.1%. In effect the portfolio made the same bet on MMM three times. It paid off, but the same concentration could just as easily have produced the worst window.

![Return per window](figures/windows.png)

**4. How it makes and loses money.** The best and worst pairs of the first window show both sides. C/MS (Banks) opened when the spread reached z ≈ −3 and closed when it returned to the mean: the textbook case. EXC/ED (Utilities) opened at z ≈ −2.3, but the spread kept widening to about −7 and never came back, and the trade was closed at a loss when the window ended. The relationship estimated in 2011 simply stopped holding in 2012. That breakdown risk is what offsets the profitable convergences.

![Example trades](figures/example_trades.png)

**5. Results varied by sector, but the samples are small.** Industrials and Banks averaged about +1.5–1.9% per pair-window; Healthcare averaged −2.5%. With 17–27 pair-windows per sector these differences may well be noise, and choosing sectors because of them would be fitting to the results. One plausible explanation for Healthcare is that company-specific events such as drug-trial results can permanently break a pair's relationship.

![By sector](figures/sectors.png)

These results agree with Do & Faff (2010, 2012), who found pairs-trading profits falling steadily over time and becoming largely unprofitable after 2002 once trading costs are included.

## Assumptions and limitations

- **Survivorship bias.** The universe is today's large companies, which are known to have survived to 2024; an investor in 2011 could not have known that.
- **Multiple testing.** Testing 168 pairs at the 5% level would pass about 8 pairs per window by chance even if none were truly cointegrated. Keeping only the 5 lowest p-values and requiring a short half-life reduces, but does not remove, false positives.
- **Simplified costs and financing.** A flat 0.1% cost at daily closing prices, collateral earning the T-bill rate, and no fees for borrowing the shorted stock. Borrowing fees and market impact would lower returns further.
- **One-direction Engle–Granger test.** The test result depends slightly on which stock is regressed on the other; each pair is tested in one direction only.
- **No limit on repeated stocks.** Pairs are ranked by p-value alone, so one stock can appear in several pairs at once (MMM in three pairs in H1 2021), concentrating risk.
- **No stop-loss.** Trades that diverge are held until they converge or the window ends, as in the standard academic setup.
- **No unseen hold-out period.** All rules were fixed before any results were seen and every trade is out of sample, but all 13 years have now been examined, so any future change would need testing on new data.

## Lessons from an earlier version

An earlier version of this project picked AAPL/MSFT after seeing that it lost the least of five pairs, grid-searched 108 parameter combinations on the same data, and reduced the transaction cost from 0.1% to 0.025%, producing a reported +1.45% return. Every choice was made on the data being reported, so that number was not a valid out-of-sample result. This rebuild fixes the universe and rules in advance, selects pairs only from past data, and reports whatever the out-of-sample test shows.

## Possible extensions

- Limit each stock to one pair per window, for a more diversified portfolio
- The Johansen test (direction-free, and allows groups of more than two stocks)
- A survivorship-free universe from historical index constituents
- Testing sector selection or a stop-loss on a separate period
- Short-borrowing costs and intraday execution prices
- Distance-method pair selection (Gatev et al., 2006) as a comparison

## How to run

```bash
pip install -r requirements.txt
python main.py     # downloads data once, runs both backtests, prints and saves all tables (a few minutes)
python plots.py    # makes the figures in figures/ from the saved results
```

Each module also has a small self-check: `python data.py`, `python pairs.py`, `python backtest.py`, `python evaluate.py`.

## Project structure

```
data.py         the stock universe, prices and T-bill rates (downloaded once, then cached)
pairs.py        cointegration test, hedge ratio, half-life, pair selection
backtest.py     trading rule, next-day execution, returns and costs for one pair
evaluate.py     return, volatility, Sharpe ratio, max drawdown
main.py         rolling formation/trading windows, results tables
plots.py        figures for this README
results/        daily returns, pairs log, summary and sector tables (CSV)
figures/        the figures above
```

## References

- Gatev, E., Goetzmann, W. & Rouwenhorst, K. (2006). Pairs trading: Performance of a relative-value arbitrage rule. *Review of Financial Studies*, 19(3), 797–827.
- Do, B. & Faff, R. (2010). Does simple pairs trading still work? *Financial Analysts Journal*, 66(4), 83–95.
- Do, B. & Faff, R. (2012). Are pairs trading profits robust to trading costs? *Journal of Financial Research*, 35(2), 261–287.
- Engle, R. & Granger, C. (1987). Co-integration and error correction: Representation, estimation, and testing. *Econometrica*, 55(2), 251–276.
- MacKinnon, J. (1994). Approximate asymptotic distribution functions for unit-root and cointegration tests. *Journal of Business & Economic Statistics*, 12(2), 167–176.

---

*Aryan Patel · MSc Mathematical Finance, University of Exeter*
