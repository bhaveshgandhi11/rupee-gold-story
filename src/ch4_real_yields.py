"""
Chapter 4 - Gold's broken rule.

For years the textbook rule was: when US real interest rates (10-year TIPS yield) rise,
gold falls, because gold pays no interest. We test whether that rule still holds:
  * fit  ln(gold) = a + b x real_yield  on weekly data up to the end of 2021
  * project the model forward and compare it with the actual gold price
  * track the rolling 2-year correlation between weekly gold returns and real-yield changes
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

from common import (BLUE, INK, INK_2, MUTED, ORANGE, TABLES, load_daily, save, save_findings, set_style,
                    source_note, subtitle)

TRAIN_END = "2021-12-31"


def run() -> dict:
    set_style()
    df = load_daily()
    w = df[["gold_usd", "real_yield_10y"]].dropna().resample("W-FRI").last().dropna()
    w["ln_gold"] = np.log(w.gold_usd)
    train = w[w.index <= TRAIN_END]
    b, a = np.polyfit(train.real_yield_10y, train.ln_gold, 1)
    resid = train.ln_gold - (a + b * train.real_yield_10y)
    r2 = 1 - resid.var() / train.ln_gold.var()
    w["model_gold_usd"] = np.exp(a + b * w.real_yield_10y)
    w["gap_pct"] = (w.gold_usd / w.model_gold_usd - 1) * 100

    chg = pd.DataFrame({"gold_ret": w.ln_gold.diff(), "ry_chg": w.real_yield_10y.diff()}).dropna()
    w["rolling_corr_2y"] = chg.gold_ret.rolling(104).corr(chg.ry_chg)
    w.round(4).to_csv(TABLES / "ch4_real_yield_model_weekly.csv")

    pre = chg[chg.index <= TRAIN_END]
    post = chg[chg.index > TRAIN_END]
    f = {
        "train_period": f"{train.index[0]:%Y}-{train.index[-1]:%Y}",
        "gold_change_per_1pp_real_yield_pct": (np.exp(b) - 1) * 100,
        "r_squared_train": r2,
        "corr_weekly_pre_2022": pre.gold_ret.corr(pre.ry_chg),
        "corr_weekly_post_2021": post.gold_ret.corr(post.ry_chg) if len(post) > 20 else None,
        "latest_date": w.index[-1],
        "latest_gold_usd": w.gold_usd.iloc[-1],
        "latest_model_gold_usd": w.model_gold_usd.iloc[-1],
        "latest_gap_pct": w.gap_pct.iloc[-1],
        "latest_real_yield": w.real_yield_10y.iloc[-1],
    }

    # chart 1: actual vs model (one axis, same unit)
    fig, ax = plt.subplots()
    ax.plot(w.index, w.model_gold_usd, color=BLUE, lw=1.6, label="What the real-yield rule predicts")
    ax.plot(w.index, w.gold_usd, color=ORANGE, lw=1.8, label="Actual gold price")
    ax.axvspan(pd.Timestamp(TRAIN_END), w.index[-1], color=MUTED, alpha=0.15, lw=0)
    ax.text(pd.Timestamp(TRAIN_END), ax.get_ylim()[1], "  model not fitted on this period",
            color=INK_2, fontsize=9, va="top")
    ax.annotate(f"{f['latest_gap_pct']:+.0f}% vs model", (w.index[-1], w.gold_usd.iloc[-1]),
                xytext=(-10, 10), textcoords="offset points", ha="right", fontsize=10, fontweight="bold",
                color=INK)
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    broke = abs(f["latest_gap_pct"]) > 25
    ax.set_title("Gold stopped following the interest-rate rule" if broke
                 else "Gold still roughly follows the interest-rate rule")
    subtitle(ax, f"Gold (USD/oz, weekly) vs a model of US 10-year real yields fitted on {f['train_period']}")
    ax.legend(loc="upper left")
    source_note(fig)
    save(fig, "ch4_real_yield_model")

    # chart 2: rolling correlation
    fig, ax = plt.subplots(figsize=(10, 4.6))
    rc = w.rolling_corr_2y.dropna()
    ax.plot(rc.index, rc, color=BLUE, lw=1.8)
    ax.axhline(0, color=INK_2, lw=0.8)
    ax.set_ylim(-1, 1)
    ax.set_ylabel("Correlation")
    ax.set_title("The link between gold and real rates, over time")
    subtitle(ax, "Rolling 2-year correlation: weekly gold return vs weekly change in US real yield (-1 = strong opposite moves)")
    ax.annotate(f"{rc.iloc[-1]:+.2f}", (rc.index[-1], rc.iloc[-1]), xytext=(6, 0), textcoords="offset points",
                va="center", fontsize=10, fontweight="bold", color=INK)
    source_note(fig)
    save(fig, "ch4_rolling_correlation")

    save_findings("ch4", f)
    print(f"Ch4: gold {f['latest_gap_pct']:+.0f}% vs real-yield model; corr pre {f['corr_weekly_pre_2022']:.2f}")
    return f


if __name__ == "__main__":
    run()
