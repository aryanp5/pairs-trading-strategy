"""Make the README figures from the results that main.py saves.

Run:   python main.py      (once, to create results/)
       python plots.py
Saves to figures/:
    equity.png          growth of £1: pairs strategy vs cash, and vs SPY
    windows.png         strategy return in each 6-month trading window
    sectors.png         average pair return by sector
    example_trades.png  how the strategy trades: the best and worst pair of the first window
"""
import os
import matplotlib
matplotlib.use("Agg")      # just write PNG files; no on-screen window needed
import matplotlib.dates
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np
import pandas as pd

from data import load_prices, load_risk_free

RESULTS, FIGURES = "results", "figures"

# Colours and styling (same scheme as the RL project; readable for colour-blind readers)
SURFACE, GRID, AXIS = "#fcfcfb", "#e1e0d9", "#c3c2b7"
TEXT, TEXT_2 = "#0b0b0b", "#52514e"
BLUE, ORANGE, GREEN, YELLOW = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": AXIS, "axes.labelcolor": TEXT_2, "axes.titlecolor": TEXT,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "xtick.color": TEXT_2, "ytick.color": TEXT_2, "text.color": TEXT,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False,
    "font.size": 10, "legend.frameon": False,
})


def finish(fig, name):
    """Save the figure to figures/ and free its memory."""
    fig.savefig(f"{FIGURES}/{name}.png", dpi=150)
    plt.close(fig)


def label_end(ax, series, colour_text=TEXT_2, dy=0):
    """Write a line's final total return at its right end."""
    ax.annotate(f"{series.iloc[-1] - 1:+.0%}", xy=(series.index[-1], series.iloc[-1]),
                xytext=(6, dy), textcoords="offset points", va="center",
                fontsize=9, color=colour_text, annotation_clip=False)


def equity():
    """Growth of £1, 2012-2024. The strategy's capital earns the T-bill rate as collateral."""
    daily = pd.read_csv(f"{RESULTS}/daily_returns.csv", index_col=0, parse_dates=True)
    rf = load_risk_free(daily.index)
    spy = load_prices()["SPY"].pct_change().reindex(daily.index).fillna(0)

    after = (1 + daily["after_costs"] + rf).cumprod()
    before = (1 + daily["before_costs"] + rf).cumprod()
    cash = (1 + rf).cumprod()
    market = (1 + spy).cumprod()

    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 4.5))

    # Left: the strategy against cash, on a scale where the differences are visible
    left.plot(before.index, before, color=GREEN, linewidth=2, label="Pairs, before costs")
    left.plot(after.index, after, color=BLUE, linewidth=2, label="Pairs, after 0.1% costs")
    left.plot(cash.index, cash, color=TEXT_2, linewidth=1.5, linestyle="--", label="Cash (T-bills)")
    for s, dy in [(before, 6), (after, 0), (cash, -6)]:
        label_end(left, s, dy=dy)
    left.set_title("Pairs strategy vs cash")
    left.legend(loc="upper left")

    # Right: the same strategy against the stock market (its own panel, its own scale)
    right.plot(market.index, market, color=ORANGE, linewidth=2, label="SPY (S&P 500)")
    right.plot(after.index, after, color=BLUE, linewidth=2, label="Pairs, after costs")
    label_end(right, market)
    label_end(right, after)
    right.set_title("Pairs strategy vs the stock market")
    right.legend(loc="upper left")

    for ax in (left, right):
        ax.axhline(1, color=AXIS, linewidth=1)
        ax.set_ylabel("Value of £1")
        ax.margins(x=0.06)
    fig.suptitle("Growth of £1, 2012–2024 (out of sample, 26 rolling windows)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.tight_layout()
    finish(fig, "equity")


def windows():
    """Strategy return in each 6-month trading window, after costs, excluding interest."""
    daily = pd.read_csv(f"{RESULTS}/daily_returns.csv", index_col=0, parse_dates=True)["after_costs"]
    half = daily.index.year.astype(str) + np.where(daily.index.month <= 6, " H1", " H2")
    per_window = (1 + daily).groupby(half).prod() - 1

    fig, ax = plt.subplots(figsize=(12, 4))
    colours = [BLUE if r >= 0 else ORANGE for r in per_window]
    ax.bar(range(len(per_window)), per_window, color=colours, width=0.7)
    ax.axhline(0, color=AXIS, linewidth=1)
    ax.set_xticks(range(len(per_window)), per_window.index, rotation=90)
    ax.grid(axis="x", visible=False)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    positive = (per_window > 0).sum()
    ax.set_title(f"Return in each 6-month window, after costs "
                 f"({positive} of {len(per_window)} windows positive)")
    ax.set_ylabel("Return (excluding interest)")
    fig.tight_layout()
    finish(fig, "windows")


def sectors():
    """Average pair return per 6-month window, by sector (descriptive only)."""
    table = pd.read_csv(f"{RESULTS}/by_sector.csv", index_col=0).sort_values("avg_return")

    fig, ax = plt.subplots(figsize=(9, 4))
    colours = [BLUE if r >= 0 else ORANGE for r in table["avg_return"]]
    ax.barh(table.index, table["avg_return"], color=colours, height=0.6)
    ax.axvline(0, color=AXIS, linewidth=1)
    for y, (_, row) in enumerate(table.iterrows()):
        ax.annotate(f"{row['avg_return']:+.1%}  (n = {int(row['pair_windows'])}, "
                    f"{row['share_positive']:.0%} positive)",
                    xy=(row["avg_return"], y), xytext=(6 if row["avg_return"] >= 0 else -6, 0),
                    textcoords="offset points", va="center",
                    ha="left" if row["avg_return"] >= 0 else "right", fontsize=9, color=TEXT_2)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    lo, hi = table["avg_return"].min(), table["avg_return"].max()
    ax.set_xlim(min(lo, 0) * 2.6, max(hi, 0) * 2.6)          # room for the labels
    ax.set_title("Average pair return per 6-month window, by sector")
    ax.set_xlabel("After costs. Small samples (n): differences may be noise.")
    fig.tight_layout()
    finish(fig, "sectors")


def example_trades():
    """The best and worst pair of the first trading window, showing how trades work."""
    from main import make_windows, N_PAIRS
    from pairs import select_pairs
    from backtest import pair_returns

    prices = load_prices()
    f_start, f_end, t_start, t_end = make_windows()[0]
    pairs = select_pairs(prices.loc[f_start:f_end], n_pairs=N_PAIRS)
    trading = prices.loc[t_start:t_end]

    runs = []
    for _, pair in pairs.iterrows():
        rets, executed = pair_returns(trading, pair)
        runs.append(((1 + rets).prod() - 1, pair, executed))
    runs.sort(key=lambda run: run[0])
    chosen = [("Best", runs[-1]), ("Worst", runs[0])]

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    for ax, (label, (ret, pair, executed)) in zip(axes, chosen):
        a, b = pair["ticker_a"], pair["ticker_b"]
        spread = np.log(trading[a]) - pair["intercept"] - pair["hedge_ratio"] * np.log(trading[b])
        z = (spread - pair["spread_mean"]) / pair["spread_std"]

        ax.plot(z.index, z, color=TEXT_2, linewidth=1.2, label="z-score of the spread")
        for level in (2, -2):
            ax.axhline(level, color=YELLOW, linewidth=1.2, linestyle="--")
        ax.axhline(0, color=AXIS, linewidth=1)

        # Mark the SIGNAL days (the trade itself happens at the next day's close)
        signal = executed.shift(-1).fillna(0)
        change = signal.diff().fillna(signal)
        entries = change.index[(change != 0) & (signal != 0)]
        exits = change.index[(change != 0) & (signal == 0)]
        ax.scatter(entries, z[entries], marker="^", s=60, color=BLUE, zorder=3,
                   edgecolor=SURFACE, label="Signal to enter")
        ax.scatter(exits, z[exits], marker="v", s=60, color=ORANGE, zorder=3,
                   edgecolor=SURFACE, label="Signal to exit")
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b"))

        ax.set_title(f"{label}: {a}/{b} ({pair['sector']}), return {ret:+.1%}", fontsize=11)
        ax.text(0.01, 0.03, "Dashed: entry bands at ±2. Exit at 0, or at the window's end.",
                transform=ax.transAxes, fontsize=8, color=TEXT_2,
                bbox={"boxstyle": "square,pad=0.2", "fc": SURFACE, "ec": "none"})
    axes[0].set_ylabel("z-score (formation mean and std)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle(f"Example trades: best and worst of the 5 pairs traded "
                 f"{t_start:%b}–{t_end:%b %Y}",
                 x=0.01, y=0.985, ha="left", fontsize=12, fontweight="bold")
    fig.legend(handles, labels, loc="upper left", ncol=3, bbox_to_anchor=(0.005, 0.93))
    fig.tight_layout(rect=(0, 0, 1, 0.89))
    finish(fig, "example_trades")


if __name__ == "__main__":
    os.makedirs(FIGURES, exist_ok=True)
    equity()
    windows()
    sectors()
    example_trades()
    print(f"Saved 4 figures to {FIGURES}/")