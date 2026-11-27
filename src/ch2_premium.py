"""
Chapter 2 - The Indian premium (or discount).

Fair "landed" price of gold in India (Rs per 10 g, before GST):
    landed = XAUUSD x USDINR / 31.1034768 x 10 x (1 + import duty)
Premium = actual Indian price / landed price - 1

Indian price source:
  * data/manual/india_gold_price.csv (IBJA / MCX) if you provide it, otherwise
  * the Gold BeES ETF, calibrated to grams of gold per unit. The calibration fits a slow
    linear drift (the ETF's expense ratio eats a little gold every year) and treats what is
    left over as the premium/discount.

Questions answered:
  1. How fully do duty changes pass through to Indian prices?
  2. Is there a premium during festival buying windows (Dhanteras, Akshaya Tritiya)?
  3. Which months are typically expensive or cheap relative to the landed price?
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
from scipy import stats

from common import (BLUE, CONFIG, INK, INK_2, ORANGE, TABLES, load_daily, save, save_findings,
                    set_style, source_note, subtitle)


# ------------------------------------------------------------------ domestic price
def domestic_price(df: pd.DataFrame) -> tuple[pd.Series, str]:
    if df["india_gold_10g"].notna().sum() > 250:
        return df["india_gold_10g"].dropna(), "IBJA/MCX official rates (manual file)"

    landed_per_g = df["gold_inr_10g_landed"] / 10
    lr = np.log(df["goldbees"] / landed_per_g).dropna()

    # unit splits / data glitches: a one-day jump of more than 3x is not a market move
    jumps = lr.diff()
    for d, j in jumps[jumps.abs() > np.log(3)].items():
        lr.loc[lr.index < d] += j

    # robust linear drift fit (expense ratio), iteratively ignoring outliers
    t = (lr.index - lr.index[0]).days.values / 365.25
    mask = np.ones(len(lr), dtype=bool)
    for _ in range(4):
        b, a = np.polyfit(t[mask], lr.values[mask], 1)
        resid = lr.values - (a + b * t)
        mask = np.abs(resid) < 2.5 * resid[mask].std()
    premium_log = pd.Series(resid, index=lr.index)
    domestic = df.loc[lr.index, "gold_inr_10g_landed"] * np.exp(premium_log)
    domestic.attrs["annual_drift_pct"] = b * 100
    return domestic, "Gold BeES ETF (NSE) calibrated to grams per unit"


# ------------------------------------------------------------------ analyses
def duty_passthrough(df: pd.DataFrame, dom: pd.Series) -> pd.DataFrame:
    duty = pd.read_csv(CONFIG / "duty_history.csv", parse_dates=["effective_date"])
    rows = []
    idx = dom.index
    for i in range(1, len(duty)):
        d, new, old = duty.effective_date[i], duty.total_import_duty_pct[i], duty.total_import_duty_pct[i - 1]
        pos = idx.searchsorted(d)
        if pos < 25 or pos + 60 >= len(idx):
            continue
        before, after = idx[pos - 2], idx[pos + 5]
        nd = df["gold_inr_10g_no_duty"]
        actual = np.log(dom[after] / dom[before]) - np.log(nd[after] / nd[before])
        expected = np.log((1 + new / 100) / (1 + old / 100))
        prem = dom / df.loc[idx, "gold_inr_10g_landed"] - 1
        rows.append({
            "effective_date": d.strftime("%Y-%m-%d"),
            "label": f"{d:%b %Y}: {old:g}% to {new:g}%",
            "old_duty_pct": old, "new_duty_pct": new,
            "expected_price_change_pct": (np.exp(expected) - 1) * 100,
            "actual_price_change_pct": (np.exp(actual) - 1) * 100,
            "pass_through_pct": actual / expected * 100,
            "premium_20d_before_pct": prem.iloc[pos - 21:pos - 1].mean() * 100,
            "premium_60d_after_pct": prem.iloc[pos + 1:pos + 61].mean() * 100,
        })
    return pd.DataFrame(rows).round(2)


def festival_effect(prem: pd.Series) -> pd.DataFrame:
    """Premium inside each festival window minus the premium 20-60 days earlier (same year).
    Comparing each festival with its own recent baseline avoids confusing festival demand
    with long-lasting duty regimes."""
    fest = pd.read_csv(CONFIG / "festivals.csv", parse_dates=["dhanteras", "akshaya_tritiya"])
    rows = []
    for _, r in fest.iterrows():
        for name, day, width in (("Dhanteras", r.dhanteras, 10), ("Akshaya Tritiya", r.akshaya_tritiya, 7)):
            win = prem[(prem.index >= day - pd.Timedelta(days=width)) & (prem.index <= day)]
            base = prem[(prem.index >= day - pd.Timedelta(days=60)) & (prem.index < day - pd.Timedelta(days=20))]
            if len(win) >= 3 and len(base) >= 10:
                rows.append({"festival": name, "year": r.year,
                             "premium_window_pct": win.mean() * 100,
                             "premium_baseline_pct": base.mean() * 100,
                             "uplift_pp": (win.mean() - base.mean()) * 100})
    return pd.DataFrame(rows).round(3)


def month_profile(prem: pd.Series) -> pd.Series:
    m = prem.resample("ME").mean().to_frame("p")
    m["year"], m["month"] = m.index.year, m.index.month
    m["demeaned"] = m["p"] - m.groupby("year")["p"].transform("mean")
    return m.groupby("month")["demeaned"].mean() * 100


# ------------------------------------------------------------------ charts
def chart_premium_vs_duty(df: pd.DataFrame, prem: pd.Series) -> None:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 6.6), sharex=True,
                                   gridspec_kw={"height_ratios": [1, 2.2], "hspace": 0.12})
    duty = df.loc[prem.index, "duty_pct"]
    ax1.step(duty.index, duty, where="post", color=BLUE)
    ax1.set_ylabel("Import duty")
    ax1.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax1.set_title("Every duty change rewrites the Indian gold price")
    subtitle(ax1, "Top: India's import duty on gold. Bottom: Indian price vs the fair landed price (20-day average)")
    p = prem.rolling(20, min_periods=5).mean() * 100
    ax2.plot(p.index, p, color=ORANGE, lw=1.6)
    ax2.fill_between(p.index, p, 0, where=p < 0, color=ORANGE, alpha=0.12, lw=0)
    ax2.axhline(0, color=INK_2, lw=0.8)
    ax2.set_ylabel("Premium (+) / discount (-)")
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=1))
    lo = p.idxmin()
    ax2.annotate(f"Deepest discount {p.min():.1f}%\n({lo:%b %Y})", (lo, p.min()), xytext=(-150, -6),
                 textcoords="offset points", fontsize=9.5, color=INK,
                 arrowprops={"arrowstyle": "-", "color": INK_2, "lw": 0.8})
    source_note(fig)
    save(fig, "ch2_premium_vs_duty")


def chart_passthrough(pt: pd.DataFrame) -> None:
    pt = pt.iloc[::-1]
    y = np.arange(len(pt))
    h = 0.38
    fig, ax = plt.subplots(figsize=(10, 0.55 * len(pt) + 2.2))
    ax.barh(y + h / 2, pt.expected_price_change_pct, h, color=BLUE, label="Expected from the duty change")
    ax.barh(y - h / 2, pt.actual_price_change_pct, h, color=ORANGE, label="Actual Indian price move")
    for yi, v in zip(y, pt.actual_price_change_pct):
        ax.text(v + (0.15 if v >= 0 else -0.15), yi - h / 2, f"{v:+.1f}%", va="center",
                ha="left" if v >= 0 else "right", fontsize=9, color=INK)
    ax.set_yticks(y, pt.label)
    ax.axvline(0, color=INK_2, lw=0.8)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax.set_title("How much of each duty change reached Indian buyers")
    subtitle(ax, "Indian gold price vs international price in rupees, 2 days before to 5 days after")
    ax.legend(loc="upper left")
    source_note(fig)
    save(fig, "ch2_duty_passthrough")


def chart_month_profile(mp: pd.Series) -> None:
    fig, ax = plt.subplots(figsize=(10, 4.8))
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    ax.bar(range(12), mp.reindex(range(1, 13)).values, 0.7, color=BLUE)
    ax.axhline(0, color=INK_2, lw=0.8)
    ax.set_xticks(range(12), months)
    ax.grid(axis="x", visible=False)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=2))
    top = mp.idxmax()
    ax.annotate("Most expensive month", (top - 1, mp.max()), xytext=(0, 8), textcoords="offset points",
                ha="center", fontsize=9.5, color=INK)
    ax.set_title("When is gold dearest in India?")
    subtitle(ax, "Average premium by calendar month, relative to that year's average (percentage points)")
    source_note(fig)
    save(fig, "ch2_premium_by_month")


# ------------------------------------------------------------------ run
def run() -> dict:
    set_style()
    df = load_daily()
    dom, source = domestic_price(df)
    prem = (dom / df.loc[dom.index, "gold_inr_10g_landed"] - 1).rolling(5, center=True, min_periods=1).median()

    out = pd.DataFrame({"domestic_price_10g": dom, "landed_price_10g": df.loc[dom.index, "gold_inr_10g_landed"],
                        "premium_pct": prem * 100, "duty_pct": df.loc[dom.index, "duty_pct"]})
    out.round(3).to_csv(TABLES / "ch2_premium_daily.csv")
    monthly = out.resample("ME").mean()
    monthly.round(3).to_csv(TABLES / "ch2_premium_monthly.csv")

    pt = duty_passthrough(df, dom)
    pt.to_csv(TABLES / "ch2_duty_passthrough.csv", index=False)
    fe = festival_effect(prem)
    fe.to_csv(TABLES / "ch2_festival_effect.csv", index=False)
    mp = month_profile(prem)

    chart_premium_vs_duty(df, prem)
    if len(pt):
        chart_passthrough(pt)
    chart_month_profile(mp)

    fest_summary = {}
    for name, g in fe.groupby("festival"):
        t, p = stats.ttest_1samp(g.uplift_pp, 0) if len(g) > 2 else (np.nan, np.nan)
        fest_summary[name] = {"years": len(g), "avg_uplift_pp": g.uplift_pp.mean(),
                              "years_with_uplift_pct": (g.uplift_pp > 0).mean() * 100,
                              "t_stat": t, "p_value": p}
    latest = out.dropna().iloc[-1]
    f = {
        "price_source": source,
        "etf_annual_drift_pct": dom.attrs.get("annual_drift_pct"),
        "latest_date": out.dropna().index[-1],
        "latest_premium_pct": latest.premium_pct,
        "latest_landed_price_10g": latest.landed_price_10g,
        "deepest_discount_pct": out.premium_pct.min(), "deepest_discount_date": out.premium_pct.idxmin(),
        "highest_premium_pct": out.premium_pct.max(), "highest_premium_date": out.premium_pct.idxmax(),
        "avg_pass_through_pct": pt.pass_through_pct.mean() if len(pt) else None,
        "passthrough_events": pt.to_dict("records"),
        "festival": fest_summary,
        "most_expensive_month": int(mp.idxmax()), "cheapest_month": int(mp.idxmin()),
        "month_profile_pp": {int(k): v for k, v in mp.items()},
    }
    save_findings("ch2", f)
    print(f"Ch2: source={source}; latest premium {latest.premium_pct:.2f}%; "
          f"avg pass-through {f['avg_pass_through_pct'] or 0:.0f}%")
    return f


if __name__ == "__main__":
    run()
