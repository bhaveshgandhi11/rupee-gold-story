"""
Generate SYNTHETIC sample data so the whole pipeline can be tested offline.

    python tests/make_sample_data.py      # writes fake CSVs into data/raw/
    python src/run_all.py --skip-download

The numbers are random and NOT real market data - never publish results from them.
Delete data/raw/*.csv and run src/download_data.py before doing the real analysis.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
rng = np.random.default_rng(42)

dates = pd.bdate_range("2005-01-03", "2026-11-26")
n = len(dates)
t = np.arange(n) / 252


def walk(start, drift, vol, shocks=None):
    r = rng.normal(drift / 252, vol / np.sqrt(252), n)
    if shocks is not None:
        r = r + shocks
    return start * np.exp(np.cumsum(r))


# real yield: smooth path with a 2022 jump
ry = np.interp(t, [0, 3, 7, 9, 15, 16.5, 17.5, 22], [1.8, 2.3, -0.7, 0.6, -1.0, 1.5, 2.2, 1.8])
ry = ry + np.cumsum(rng.normal(0, 0.02, n)) * 0.3
d_ry = np.diff(ry, prepend=ry[0])
gold_shock = -0.10 * d_ry * (t < 17) + np.where(t > 17, 0.0004, 0)
gold = walk(430, 0.07, 0.16, gold_shock)
usdinr = walk(44, 0.032, 0.06)
nifty = walk(4500, 0.11, 0.20)
sp = walk(1200, 0.09, 0.18)
dxy = walk(85, 0.005, 0.07)
btc = walk(0.1, 0.9, 0.8)

duty = pd.read_csv(ROOT / "config" / "duty_history.csv", parse_dates=["effective_date"])
duty_pct = np.array([duty.loc[duty.effective_date <= d, "total_import_duty_pct"].iloc[-1]
                     if (duty.effective_date <= d).any() else 1.0 for d in dates])
landed_g = gold * usdinr / 31.1034768 * (1 + duty_pct / 100)
premium = np.zeros(n)
change_idx = [dates.searchsorted(d) for d in duty.effective_date[1:]]
for i, ci in enumerate(change_idx):
    step = duty.total_import_duty_pct.iloc[i + 1] - duty.total_import_duty_pct.iloc[i]
    if 0 < ci < n:
        premium[ci:] += -0.6 * step / 100 * np.exp(-(np.arange(n - ci)) / 60)  # discount after hikes, fades
months = dates.month
premium += np.where(np.isin(months, [10, 11]), 0.004, 0) + rng.normal(0, 0.004, n)
grams_per_unit = 0.01 * np.exp(-0.008 * t)
goldbees = landed_g * grams_per_unit * (1 + premium) * 100 / 100

series = {
    "gold_usd": (dates, gold), "usdinr": (dates, usdinr), "sp500": (dates, sp), "dxy": (dates, dxy),
    "nifty": (dates[dates >= "2007-09-17"], nifty[dates >= "2007-09-17"]),
    "goldbees": (dates[dates >= "2007-03-19"], goldbees[dates >= "2007-03-19"]),
    "bitcoin": (dates[dates >= "2014-09-17"], btc[dates >= "2014-09-17"] * 4000),
    "real_yield_10y": (dates, ry),
}
RAW.mkdir(parents=True, exist_ok=True)
for name, (d, v) in series.items():
    pd.DataFrame({"date": d.strftime("%Y-%m-%d"), "close": np.round(v, 4)}).to_csv(RAW / f"{name}.csv", index=False)
print(f"Synthetic sample data written to {RAW} ({n} business days). NOT REAL DATA.")
