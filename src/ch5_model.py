"""
Chapter 5 - Can we predict next month's Indian gold premium?

Predicting the gold *price* is a well-known dead end. The premium/discount is a better
question: it is driven by things we can observe (duty changes, the rupee, festivals).

Target  : next month's average premium (%) from Chapter 2
Features: this month's premium and the one before, duty rate, duty change in the last
          3 months, 1-month moves in USD/INR and dollar gold, gold volatility,
          festival month and wedding-season flags
Models  : naive "same as this month" baseline, Ridge regression, Gradient Boosting
Testing : walk-forward (TimeSeriesSplit) - the model only ever sees the past
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from common import (BLUE, CONFIG, INK, INK_2, MUTED, ORANGE, TABLES, load_daily, save, save_findings,
                    set_style, source_note, subtitle)

FEATURES = ["premium_now", "premium_prev", "duty_pct", "duty_change_3m", "usdinr_ret_1m",
            "gold_usd_ret_1m", "gold_vol_1m", "festival_month", "wedding_season"]
LABELS = {"premium_now": "Premium this month", "premium_prev": "Premium last month",
          "duty_pct": "Import duty level", "duty_change_3m": "Duty change (3 months)",
          "usdinr_ret_1m": "Rupee move (1 month)", "gold_usd_ret_1m": "Dollar gold move (1 month)",
          "gold_vol_1m": "Gold volatility", "festival_month": "Festival month",
          "wedding_season": "Wedding season"}


def build_dataset() -> pd.DataFrame:
    prem = pd.read_csv(TABLES / "ch2_premium_monthly.csv", index_col=0, parse_dates=True)
    df = load_daily()
    m = pd.DataFrame(index=prem.index)
    m["premium_now"] = prem.premium_pct
    m["premium_prev"] = prem.premium_pct.shift(1)
    m["duty_pct"] = prem.duty_pct
    m["duty_change_3m"] = prem.duty_pct.diff(3)
    mm = df[["usdinr", "gold_usd"]].resample("ME").last()
    m["usdinr_ret_1m"] = mm.usdinr.pct_change().reindex(m.index) * 100
    m["gold_usd_ret_1m"] = mm.gold_usd.pct_change().reindex(m.index) * 100
    m["gold_vol_1m"] = (np.log(df.gold_usd).diff().resample("ME").std() * np.sqrt(252) * 100).reindex(m.index)
    fest = pd.read_csv(CONFIG / "festivals.csv", parse_dates=["dhanteras", "akshaya_tritiya"])
    fest_months = set(fest.dhanteras.dt.to_period("M")) | set(fest.akshaya_tritiya.dt.to_period("M"))
    m["festival_month"] = [int(p in fest_months) for p in m.index.to_period("M")]
    m["wedding_season"] = m.index.month.isin([11, 12, 1, 2]).astype(int)
    m["target_next_premium"] = m.premium_now.shift(-1)
    return m.dropna()


def run() -> dict:
    set_style()
    data = build_dataset()
    X, y = data[FEATURES], data["target_next_premium"]
    models = {
        "Ridge regression": make_pipeline(StandardScaler(), Ridge(alpha=1.0)),
        "Gradient boosting": GradientBoostingRegressor(n_estimators=300, max_depth=2, learning_rate=0.03,
                                                       subsample=0.8, random_state=7),
    }
    tscv = TimeSeriesSplit(n_splits=5)
    scores = {"Naive (same as this month)": [], **{k: [] for k in models}}
    preds = pd.DataFrame(index=data.index, columns=list(scores), dtype=float)
    for tr, te in tscv.split(X):
        naive = X.iloc[te]["premium_now"]
        scores["Naive (same as this month)"].append(mean_absolute_error(y.iloc[te], naive))
        preds.iloc[te, 0] = naive.values
        for j, (name, mdl) in enumerate(models.items(), start=1):
            mdl.fit(X.iloc[tr], y.iloc[tr])
            p = mdl.predict(X.iloc[te])
            scores[name].append(mean_absolute_error(y.iloc[te], p))
            preds.iloc[te, j] = p
    mae = {k: float(np.mean(v)) for k, v in scores.items()}
    preds["actual"] = y
    preds.dropna().round(3).to_csv(TABLES / "ch5_walk_forward_predictions.csv")

    # importance from the best non-naive model, fitted on the first 80% and scored on the last 20%
    best_name = min(models, key=lambda k: mae[k])
    cut = int(len(X) * 0.8)
    best = models[best_name].fit(X.iloc[:cut], y.iloc[:cut])
    imp = permutation_importance(best, X.iloc[cut:], y.iloc[cut:], n_repeats=30, random_state=7,
                                 scoring="neg_mean_absolute_error")
    importance = pd.Series(imp.importances_mean, index=FEATURES).sort_values()
    importance.rename(index=LABELS).round(4).to_csv(TABLES / "ch5_feature_importance.csv", header=["importance"])

    # chart 1: MAE by model
    fig, ax = plt.subplots(figsize=(9, 3.8))
    names = list(mae)
    vals = [mae[n] for n in names]
    colors = [MUTED, BLUE, BLUE]
    ax.barh(range(len(names)), vals, 0.55, color=colors)
    for i, v in enumerate(vals):
        ax.text(v, i, f"  {v:.2f} pp", va="center", fontsize=10, color=INK)
    ax.set_yticks(range(len(names)), names)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Average error predicting next month's premium (percentage points, lower is better)")
    best_model = min(mae, key=mae.get)
    gain = 1 - mae[best_model] / mae[names[0]]
    ax.set_title(f"Machine learning beat the naive guess by {gain:.0%}" if gain >= 0.05
                 else "The naive guess was hard to beat")
    subtitle(ax, "Walk-forward test, 5 folds: each model is only trained on months before the ones it predicts")
    source_note(fig)
    save(fig, "ch5_model_error")

    # chart 2: feature importance
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.barh([LABELS[i] for i in importance.index], importance.values, 0.6, color=BLUE)
    ax.axvline(0, color=INK_2, lw=0.8)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Increase in error when this feature is shuffled (pp)")
    ax.set_title("What drives next month's premium")
    subtitle(ax, f"Permutation importance, {best_name.lower()}, tested on the most recent 20% of months")
    source_note(fig)
    save(fig, "ch5_feature_importance")

    f = {"months": len(data), "mae_pp": mae, "best_model": best_model,
         "improvement_vs_naive_pct": (1 - mae[best_model] / mae[names[0]]) * 100,
         "top_features": [LABELS[i] for i in importance.sort_values(ascending=False).index[:3]]}
    save_findings("ch5", f)
    print(f"Ch5: MAE {', '.join(f'{k}={v:.3f}' for k, v in mae.items())}")
    return f


if __name__ == "__main__":
    run()
