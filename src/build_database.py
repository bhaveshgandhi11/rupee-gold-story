"""
Step 2 - Load raw CSVs into a SQLite database (data/gold.db).

    python src/build_database.py

Cleans each series (drops non-positive values and obvious bad ticks),
builds the calendar dimension with Indian festival windows, and loads
duty history and crisis events.
"""
from __future__ import annotations

import sqlite3
import sys

import numpy as np
import pandas as pd

from common import CONFIG, DB_PATH, MANUAL, RAW, ROOT

SERIES_META = {
    "gold_usd": ("Gold (COMEX futures, XAUUSD proxy)", "USD per troy ounce", "Yahoo Finance GC=F"),
    "usdinr": ("US dollar to Indian rupee", "INR per USD", "Yahoo Finance INR=X"),
    "nifty": ("Nifty 50 index", "index points", "Yahoo Finance ^NSEI"),
    "sp500": ("S&P 500 index", "index points", "Yahoo Finance ^GSPC"),
    "dxy": ("US Dollar Index", "index points", "Yahoo Finance DX-Y.NYB"),
    "goldbees": ("Nippon India Gold BeES ETF", "INR per unit", "Yahoo Finance GOLDBEES.NS"),
    "bitcoin": ("Bitcoin", "USD", "Yahoo Finance BTC-USD"),
    "real_yield_10y": ("US 10-year real yield (TIPS)", "percent", "FRED DFII10"),
    "india_gold_10g": ("Indian gold price, 24K ex-GST", "INR per 10 g", "Manual IBJA/MCX file"),
}


def clean_series(df: pd.DataFrame, name: str) -> tuple[pd.DataFrame, dict]:
    report = {"series": name, "raw_rows": len(df)}
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"]).dt.normalize()
    df["close"] = pd.to_numeric(df["close"], errors="coerce")
    df = df.dropna().drop_duplicates("date", keep="last").sort_values("date")
    if name != "real_yield_10y":                      # real yields can be negative
        df = df[df["close"] > 0]
    # bad-tick filter: a one-day jump of >25% that fully reverses next day
    # (skipped for Bitcoin, which genuinely moves that much, and real yields, which are not prices)
    if name in ("bitcoin", "real_yield_10y"):
        spike = pd.Series(False, index=df.index)
    else:
        r = np.log(df["close"]).diff()
        spike = ((r.abs() > 0.25) & (r.shift(-1).abs() > 0.25)
                 & (np.sign(r) != np.sign(r.shift(-1)))).fillna(False)
    df = df[~spike]
    report["bad_ticks_removed"] = int(spike.sum())
    report["clean_rows"] = len(df)
    report["first_date"] = df["date"].min().strftime("%Y-%m-%d")
    report["last_date"] = df["date"].max().strftime("%Y-%m-%d")
    return df, report


def build_dim_date(start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    dates = pd.date_range(start, end, freq="D")
    d = pd.DataFrame({"date": dates})
    d["year"] = d.date.dt.year
    d["month"] = d.date.dt.month
    d["quarter"] = d.date.dt.quarter
    fy_start = np.where(d.month >= 4, d.year, d.year - 1)
    d["indian_fy"] = [f"FY{y}-{str(y + 1)[-2:]}" for y in fy_start]
    d["day_of_week"] = d.date.dt.dayofweek
    d["festival"] = None
    fest = pd.read_csv(CONFIG / "festivals.csv", parse_dates=["dhanteras", "akshaya_tritiya"])
    for _, row in fest.iterrows():
        d.loc[d.date.between(row.dhanteras - pd.Timedelta(days=10), row.dhanteras), "festival"] = "Dhanteras"
        d.loc[d.date.between(row.akshaya_tritiya - pd.Timedelta(days=7), row.akshaya_tritiya),
              "festival"] = "Akshaya Tritiya"
    d["is_festival_window"] = d["festival"].notna().astype(int)
    d["is_wedding_season"] = d.month.isin([11, 12, 1, 2]).astype(int)
    d["date"] = d.date.dt.strftime("%Y-%m-%d")
    return d


def main() -> int:
    frames, reports = [], []
    for name in SERIES_META:
        if name == "india_gold_10g":
            path = MANUAL / "india_gold_price.csv"
            if not path.exists():
                continue
            raw = pd.read_csv(path).rename(columns={"price_per_10g": "close"})
        else:
            path = RAW / f"{name}.csv"
            if not path.exists():
                print(f"  missing {path.relative_to(ROOT)} - run src/download_data.py first")
                return 1
            raw = pd.read_csv(path)
        clean, rep = clean_series(raw, name)
        clean["series"] = name
        frames.append(clean)
        reports.append(rep)

    prices = pd.concat(frames)
    prices["date"] = prices["date"].dt.strftime("%Y-%m-%d")

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        con.executescript((ROOT / "sql" / "schema.sql").read_text())
        meta = pd.DataFrame([(k, *v) for k, v in SERIES_META.items()],
                            columns=["series", "description", "unit", "source"])
        meta.to_sql("dim_series", con, if_exists="append", index=False)
        prices[["date", "series", "close"]].to_sql("fact_prices", con, if_exists="append", index=False)
        dmin, dmax = pd.to_datetime(prices.date.min()), pd.to_datetime(prices.date.max())
        build_dim_date(dmin, dmax).to_sql("dim_date", con, if_exists="append", index=False)
        duty = pd.read_csv(CONFIG / "duty_history.csv")
        duty.to_sql("dim_duty", con, if_exists="append", index=False)
        pd.read_csv(CONFIG / "crisis_events.csv").to_sql("dim_events", con, if_exists="append", index=False)

    qa = pd.DataFrame(reports)
    qa.to_csv(ROOT / "outputs" / "tables" / "data_quality_report.csv", index=False)
    print(qa.to_string(index=False))
    print(f"\nDatabase written: {DB_PATH.relative_to(ROOT)}  ({len(prices):,} price rows)")
    return 0


if __name__ == "__main__":
    (ROOT / "outputs" / "tables").mkdir(parents=True, exist_ok=True)
    sys.exit(main())
