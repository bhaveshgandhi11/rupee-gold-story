"""
Chapter 1 - Dollar gold vs rupee gold.

An Indian investor's gold return has two parts:
    rupee gold return  =  gold price in USD  x  USD/INR exchange rate
In log terms the split is exactly additive:
    ln(INR gold) = ln(XAUUSD) + ln(USDINR)
so we can say precisely how much of the return came from gold itself
and how much came from the rupee weakening.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from common import (AQUA, BLUE, INK, INK_2, ORANGE, TABLES, load_daily, save, save_findings,
                    set_style, source_note, subtitle, cagr)
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick


def annual_table(df: pd.DataFrame) -> pd.DataFrame:
    ye = df[["gold_usd", "usdinr", "gold_inr_10g_no_duty"]].dropna().resample("YE").last()
    out = pd.DataFrame(index=ye.index.year)
    out["gold_usd_year_end"] = ye["gold_usd"].values
    out["usdinr_year_end"] = ye["usdinr"].values
    out["gold_inr_10g_year_end"] = ye["gold_inr_10g_no_duty"].values
    lr_gold = np.log(ye["gold_usd"]).diff().values
    lr_fx = np.log(ye["usdinr"]).diff().values
    out["gold_usd_return_pct"] = (np.exp(lr_gold) - 1) * 100
    out["usdinr_change_pct"] = (np.exp(lr_fx) - 1) * 100
    out["gold_inr_return_pct"] = (np.exp(lr_gold + lr_fx) - 1) * 100
    # split the INR return between the two drivers in proportion to their log contribution
    total = lr_gold + lr_fx
    with np.errstate(divide="ignore", invalid="ignore"):
        share = np.where(np.abs(total) > 1e-9, lr_gold / total, np.nan)
    out["contrib_gold_price_pct"] = out["gold_inr_return_pct"] * share
    out["contrib_rupee_pct"] = out["gold_inr_return_pct"] - out["contrib_gold_price_pct"]
    out.index.name = "year"
    return out.iloc[1:].round(2)


def window_stats(df: pd.DataFrame, years: int | None) -> dict:
    d = df[["gold_usd", "usdinr", "gold_inr_10g_no_duty"]].dropna()
    if years:
        d = d[d.index >= d.index[-1] - pd.DateOffset(years=years)]
    a, b = d.iloc[0], d.iloc[-1]
    span = (d.index[-1] - d.index[0]).days / 365.25
    lr_gold = np.log(b.gold_usd / a.gold_usd)
    lr_fx = np.log(b.usdinr / a.usdinr)
    return {
        "start": d.index[0], "end": d.index[-1], "years": round(span, 1),
        "gold_usd_start": a.gold_usd, "gold_usd_end": b.gold_usd,
        "usdinr_start": a.usdinr, "usdinr_end": b.usdinr,
        "gold_inr_10g_start": a.gold_inr_10g_no_duty, "gold_inr_10g_end": b.gold_inr_10g_no_duty,
        "total_return_usd_pct": (b.gold_usd / a.gold_usd - 1) * 100,
        "total_return_inr_pct": (b.gold_inr_10g_no_duty / a.gold_inr_10g_no_duty - 1) * 100,
        "cagr_usd_pct": cagr(a.gold_usd, b.gold_usd, span) * 100,
        "cagr_inr_pct": cagr(a.gold_inr_10g_no_duty, b.gold_inr_10g_no_duty, span) * 100,
        "rupee_share_of_return_pct": lr_fx / (lr_gold + lr_fx) * 100,
    }


def chart_index(df: pd.DataFrame) -> None:
    d = df[["gold_usd", "gold_inr_10g_no_duty"]].dropna().resample("W").last()
    idx = d / d.iloc[0] * 100
    fig, ax = plt.subplots()
    ax.plot(idx.index, idx["gold_usd"], color=BLUE, label="Gold in US dollars")
    ax.plot(idx.index, idx["gold_inr_10g_no_duty"], color=ORANGE, label="Gold in Indian rupees")
    for col, color in (("gold_usd", BLUE), ("gold_inr_10g_no_duty", ORANGE)):
        ax.annotate(f"{idx[col].iloc[-1]:,.0f}", (idx.index[-1], idx[col].iloc[-1]),
                    xytext=(6, 0), textcoords="offset points", va="center", color=INK, fontsize=10,
                    fontweight="bold")
    ax.axhline(100, color=INK_2, lw=0.8)
    ax.set_title("Same metal, two very different returns")
    subtitle(ax, f"Gold price indexed to 100 in {idx.index[0].year}, in dollars vs rupees (weekly)")
    ax.set_ylabel("Index (start = 100)")
    ax.legend(loc="upper left")
    source_note(fig)
    save(fig, "ch1_gold_usd_vs_inr_index")


def chart_annual(tbl: pd.DataFrame) -> None:
    t = tbl.dropna(subset=["contrib_gold_price_pct"])
    x = np.arange(len(t))
    g, r = t["contrib_gold_price_pct"].values, t["contrib_rupee_pct"].values
    fig, ax = plt.subplots(figsize=(11, 5.4))
    # stack positives upward and negatives downward so the two parts never overlap
    g_pos, g_neg = np.clip(g, 0, None), np.clip(g, None, 0)
    r_pos, r_neg = np.clip(r, 0, None), np.clip(r, None, 0)
    w = 0.72
    ax.bar(x, g_pos, w, color=BLUE, label="From the gold price (USD)", edgecolor="white", linewidth=1.5)
    ax.bar(x, r_pos, w, bottom=g_pos, color=ORANGE, label="From the rupee's move vs USD",
           edgecolor="white", linewidth=1.5)
    ax.bar(x, g_neg, w, color=BLUE, edgecolor="white", linewidth=1.5)
    ax.bar(x, r_neg, w, bottom=g_neg, color=ORANGE, edgecolor="white", linewidth=1.5)
    ax.scatter(x, t["gold_inr_return_pct"], color=INK, s=22, zorder=3, label="Total return in rupees")
    ax.axhline(0, color=INK_2, lw=0.8)
    ax.set_xticks(x, [f"'{str(y)[-2:]}" for y in t.index])
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax.set_title("Where an Indian's gold return comes from, year by year")
    subtitle(ax, "Annual gold return in rupees, split into the dollar gold price and the rupee's move")
    lo, hi = ax.get_ylim()
    ax.set_ylim(lo, hi + (hi - lo) * 0.18)   # headroom so the legend never covers a bar
    ax.legend(loc="upper left", ncols=3)
    source_note(fig)
    save(fig, "ch1_annual_return_split")


def run() -> dict:
    set_style()
    df = load_daily()
    tbl = annual_table(df)
    tbl.to_csv(TABLES / "ch1_annual_decomposition.csv")
    chart_index(df)
    chart_annual(tbl)

    full = window_stats(df, None)
    ten = window_stats(df, 10)
    rescue = tbl[(tbl.gold_usd_return_pct < 0) & (tbl.gold_inr_return_pct > tbl.gold_usd_return_pct)]
    f = {
        "full_period": full,
        "last_10_years": ten,
        "best_year_inr": {"year": int(tbl.gold_inr_return_pct.idxmax()),
                          "return_pct": tbl.gold_inr_return_pct.max()},
        "worst_year_inr": {"year": int(tbl.gold_inr_return_pct.idxmin()),
                           "return_pct": tbl.gold_inr_return_pct.min()},
        "years_rupee_cushioned_losses": [int(y) for y in rescue.index],
        "years_gold_up_in_inr_pct": float((tbl.gold_inr_return_pct > 0).mean() * 100),
        "years_gold_up_in_usd_pct": float((tbl.gold_usd_return_pct > 0).mean() * 100),
    }
    save_findings("ch1", f)
    print(f"Ch1: {full['years']} yrs - USD CAGR {full['cagr_usd_pct']:.1f}%, INR CAGR {full['cagr_inr_pct']:.1f}%,"
          f" rupee share {full['rupee_share_of_return_pct']:.0f}%")
    return f


if __name__ == "__main__":
    run()
