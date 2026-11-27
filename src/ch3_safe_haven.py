"""
Chapter 3 - Is gold really a safe haven for an Indian investor?

Three tests:
  1. Bad-month test  - in Nifty's worst 10% of months, what did gold (in rupees) do?
  2. Crisis event study - average path of gold and Nifty from 5 days before to 60 days after
     each crisis in config/crisis_events.csv
  3. Portfolio test  - 100% Nifty vs 85% Nifty + 15% gold, rebalanced monthly:
     return, volatility and worst drawdown
(Analysis only - not investment advice.)
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

from common import (AQUA, BLUE, CONFIG, INK, INK_2, ORANGE, TABLES, load_daily, max_drawdown, save,
                    save_findings, set_style, source_note, subtitle)

GOLD_WEIGHT = 0.15


def monthly_returns(df: pd.DataFrame) -> pd.DataFrame:
    cols = {"gold_inr_10g_no_duty": "gold_inr", "gold_usd": "gold_usd", "nifty": "nifty",
            "sp500": "sp500", "bitcoin": "bitcoin"}
    m = df[list(cols)].rename(columns=cols).resample("ME").last()
    return m.pct_change().dropna(subset=["gold_inr", "nifty"])


def bad_month_test(mr: pd.DataFrame, asset: str, hedge: str, q: float = 0.10) -> dict:
    d = mr[[asset, hedge]].dropna()
    cut = d[asset].quantile(q)
    bad = d[d[asset] <= cut]
    return {"months": len(bad), "avg_asset_return_pct": bad[asset].mean() * 100,
            "avg_hedge_return_pct": bad[hedge].mean() * 100,
            "hedge_positive_pct": (bad[hedge] > 0).mean() * 100,
            "hedge_avg_all_months_pct": d[hedge].mean() * 100,
            "table": bad.sort_values(asset).mul(100).round(2)}


def event_study(df: pd.DataFrame, pre: int = 5, post: int = 60) -> tuple[pd.DataFrame, pd.DataFrame]:
    ev = pd.read_csv(CONFIG / "crisis_events.csv", parse_dates=["event_date"])
    px = df[["gold_inr_10g_no_duty", "gold_usd", "nifty"]].dropna()
    paths, rows = [], []
    for _, e in ev.iterrows():
        pos = px.index.searchsorted(e.event_date)
        if pos - pre - 1 < 0 or pos + post >= len(px):
            continue
        base = px.iloc[pos - 1]
        win = px.iloc[pos - pre: pos + post + 1] / base * 100 - 100
        win.index = range(-pre, post + 1)
        paths.append(win.assign(event=e.event))
        r20 = px.iloc[pos + 19] / base * 100 - 100
        r60 = px.iloc[pos + post] / base * 100 - 100
        rows.append({"event": e.event, "date": e.event_date.strftime("%Y-%m-%d"), "scope": e.scope,
                     "gold_inr_20d_pct": r20.gold_inr_10g_no_duty, "nifty_20d_pct": r20.nifty,
                     "gold_inr_60d_pct": r60.gold_inr_10g_no_duty, "nifty_60d_pct": r60.nifty,
                     "gold_usd_20d_pct": r20.gold_usd})
    avg = pd.concat(paths).groupby(level=0)[["gold_inr_10g_no_duty", "gold_usd", "nifty"]].mean()
    return pd.DataFrame(rows).round(2), avg


def portfolio_test(mr: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    d = mr[["nifty", "gold_inr"]].dropna()
    port = pd.DataFrame(index=d.index)
    port["nifty_only"] = (1 + d.nifty).cumprod() * 100000
    port["nifty_plus_gold"] = (1 + (1 - GOLD_WEIGHT) * d.nifty + GOLD_WEIGHT * d.gold_inr).cumprod() * 100000
    yrs = len(d) / 12
    stats = {}
    for c in port:
        r = port[c].pct_change().fillna(port[c].iloc[0] / 100000 - 1)
        stats[c] = {"final_value": port[c].iloc[-1],
                    "cagr_pct": ((port[c].iloc[-1] / 100000) ** (1 / yrs) - 1) * 100,
                    "volatility_pct": r.std() * np.sqrt(12) * 100,
                    "max_drawdown_pct": max_drawdown(pd.concat([pd.Series([100000.0]), port[c]])) * 100}
    stats["years"] = yrs
    stats["start"] = d.index[0]
    return port, stats


# ------------------------------------------------------------------ charts
def chart_bad_months(bm: dict) -> None:
    t = bm["table"].head(12)
    x = np.arange(len(t))
    w = 0.38
    fig, ax = plt.subplots(figsize=(11, 5.2))
    ax.bar(x - w / 2, t.nifty, w, color=BLUE, label="Nifty 50")
    ax.bar(x + w / 2, t.gold_inr, w, color=ORANGE, label="Gold in rupees")
    ax.axhline(0, color=INK_2, lw=0.8)
    ax.set_xticks(x, [d.strftime("%b\n%Y") for d in t.index], fontsize=9.5)
    ax.grid(axis="x", visible=False)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax.set_title("When the stock market fell hardest, what did gold do?")
    subtitle(ax, "Monthly return in Nifty's 12 worst months, worst first")
    ax.legend(loc="lower right")
    source_note(fig)
    save(fig, "ch3_worst_nifty_months")


def chart_event_path(avg: pd.DataFrame, n_events: int) -> None:
    fig, ax = plt.subplots()
    ax.plot(avg.index, avg.nifty, color=BLUE, label="Nifty 50")
    ax.plot(avg.index, avg.gold_inr_10g_no_duty, color=ORANGE, label="Gold in rupees")
    ax.plot(avg.index, avg.gold_usd, color=AQUA, label="Gold in US dollars")
    ax.axvline(0, color=INK_2, lw=0.8)
    ax.axhline(0, color=INK_2, lw=0.8)
    ax.text(0.5, ax.get_ylim()[0], " crisis day", color=INK_2, fontsize=9, va="bottom")
    for col, color in (("nifty", BLUE), ("gold_inr_10g_no_duty", ORANGE), ("gold_usd", AQUA)):
        ax.annotate(f"{avg[col].iloc[-1]:+.1f}%", (avg.index[-1], avg[col].iloc[-1]), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=10, fontweight="bold", color=INK)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax.set_xlabel("Trading days from the crisis")
    ax.set_title("The average crisis, seen from India")
    subtitle(ax, f"Average cumulative move across {n_events} market crises, from the day before each one")
    ax.legend(loc="upper left")
    source_note(fig)
    save(fig, "ch3_crisis_event_study")


def chart_drawdowns(port: pd.DataFrame) -> None:
    dd = port / port.cummax() * 100 - 100
    fig, ax = plt.subplots()
    ax.plot(dd.index, dd.nifty_only, color=BLUE, lw=1.6, label="100% Nifty 50")
    ax.plot(dd.index, dd.nifty_plus_gold, color=ORANGE, lw=1.6,
            label=f"{100 - GOLD_WEIGHT * 100:.0f}% Nifty + {GOLD_WEIGHT * 100:.0f}% gold")
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    worst_n, worst_g = dd.nifty_only.min(), dd.nifty_plus_gold.min()
    ax.set_title(f"Adding gold cut the worst fall from {worst_n:.0f}% to {worst_g:.0f}%" if worst_g > worst_n
                 else "Adding gold did not soften the worst fall")
    subtitle(ax, "Fall from previous peak, monthly, rebalanced every month (before costs and taxes)")
    ax.legend(loc="lower right")
    source_note(fig)
    save(fig, "ch3_portfolio_drawdowns")


def run() -> dict:
    set_style()
    df = load_daily()
    mr = monthly_returns(df)
    mr.mul(100).round(3).to_csv(TABLES / "ch3_monthly_returns.csv")

    bm_in = bad_month_test(mr, "nifty", "gold_inr")
    bm_us = bad_month_test(mr, "sp500", "gold_usd")
    bm_in["table"].to_csv(TABLES / "ch3_worst_nifty_months.csv")
    ev_tbl, avg = event_study(df)
    ev_tbl.to_csv(TABLES / "ch3_crisis_events.csv", index=False)
    port, pstats = portfolio_test(mr)
    port.round(0).to_csv(TABLES / "ch3_portfolio_growth.csv")

    chart_bad_months(bm_in)
    chart_event_path(avg, len(ev_tbl))
    chart_drawdowns(port)

    corr = mr[["gold_inr", "nifty"]].dropna()
    f = {
        "nifty_bad_months": {k: v for k, v in bm_in.items() if k != "table"},
        "sp500_bad_months": {k: v for k, v in bm_us.items() if k != "table"},
        "events": ev_tbl.to_dict("records"),
        "events_gold_beat_nifty_20d": int((ev_tbl.gold_inr_20d_pct > ev_tbl.nifty_20d_pct).sum()),
        "events_count": len(ev_tbl),
        "avg_event_path_day20": avg.loc[20].to_dict(),
        "avg_event_path_day60": avg.iloc[-1].to_dict(),
        "portfolio": pstats,
        "monthly_corr_gold_inr_nifty": corr.gold_inr.corr(corr.nifty),
    }
    save_findings("ch3", f)
    print(f"Ch3: in Nifty's worst months gold INR avg {bm_in['avg_hedge_return_pct']:.2f}% "
          f"(positive {bm_in['hedge_positive_pct']:.0f}% of the time)")
    return f


if __name__ == "__main__":
    run()
