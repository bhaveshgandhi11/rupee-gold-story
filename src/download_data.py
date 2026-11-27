"""
Step 1 - Download all raw data (run this on your own computer).

    python src/download_data.py

Sources (all free, no API key):
  * Yahoo Finance via yfinance : gold, USD/INR, Nifty 50, S&P 500, Dollar Index,
                                 Gold BeES ETF (Indian domestic gold proxy), Bitcoin
  * FRED (St. Louis Fed)       : US 10-year real yield (TIPS), series DFII10

Every series is saved as data/raw/<name>.csv with columns: date, close
"""
from __future__ import annotations

import sys
import time
from io import StringIO
from pathlib import Path
from urllib.request import urlopen

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
START = "2005-01-01"

YAHOO_SERIES = {
    "gold_usd": "GC=F",          # COMEX gold futures, USD per troy ounce (close proxy for XAUUSD spot)
    "usdinr": "INR=X",           # rupees per US dollar
    "nifty": "^NSEI",            # Nifty 50 index
    "sp500": "^GSPC",            # S&P 500 index
    "dxy": "DX-Y.NYB",           # US Dollar Index
    "goldbees": "GOLDBEES.NS",   # Nippon India Gold BeES ETF - tracks the Indian domestic gold price
    "bitcoin": "BTC-USD",        # Bitcoin in USD
}
FRED_SERIES = {
    "real_yield_10y": "DFII10",  # 10-year TIPS yield, percent
}


def fetch_yahoo(ticker: str) -> pd.DataFrame:
    import yfinance as yf

    for attempt in range(3):
        try:
            hist = yf.Ticker(ticker).history(start=START, auto_adjust=False)
            if not hist.empty:
                out = hist[["Close"]].rename(columns={"Close": "close"})
                out.index = pd.to_datetime(out.index).tz_localize(None).normalize()
                out.index.name = "date"
                return out.reset_index()
        except Exception as exc:  # network hiccups are common - retry
            print(f"    attempt {attempt + 1} failed: {exc}")
        time.sleep(2)
    raise RuntimeError(f"Could not download {ticker} from Yahoo Finance")


def fetch_fred(series_id: str) -> pd.DataFrame:
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    text = urlopen(url, timeout=60).read().decode("utf-8")
    df = pd.read_csv(StringIO(text))
    date_col = "observation_date" if "observation_date" in df.columns else df.columns[0]
    df = df.rename(columns={date_col: "date", series_id: "close"})
    df["close"] = pd.to_numeric(df["close"], errors="coerce")  # FRED uses "." for missing
    df["date"] = pd.to_datetime(df["date"])
    return df[df["date"] >= START].dropna()


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    failures = []
    for name, ticker in YAHOO_SERIES.items():
        print(f"Downloading {name:<15} ({ticker}) from Yahoo Finance ...")
        try:
            df = fetch_yahoo(ticker)
            df.to_csv(RAW / f"{name}.csv", index=False)
            print(f"    {len(df):>6} rows  {df['date'].min():%Y-%m-%d} -> {df['date'].max():%Y-%m-%d}")
        except Exception as exc:
            failures.append(name)
            print(f"    FAILED: {exc}")
    for name, sid in FRED_SERIES.items():
        print(f"Downloading {name:<15} ({sid}) from FRED ...")
        try:
            df = fetch_fred(sid)
            df.to_csv(RAW / f"{name}.csv", index=False)
            print(f"    {len(df):>6} rows  {df['date'].min():%Y-%m-%d} -> {df['date'].max():%Y-%m-%d}")
        except Exception as exc:
            failures.append(name)
            print(f"    FAILED: {exc}")

    manual = ROOT / "data" / "manual" / "india_gold_price.csv"
    if manual.exists():
        print(f"\nFound manual Indian gold price file: {manual.name} (will be used instead of the ETF proxy)")
    else:
        print("\nNo manual IBJA/MCX file found - the Gold BeES ETF will be used as the Indian price proxy.")
        print("See data/manual/README.md if you want to add official IBJA rates.")

    if failures:
        print(f"\nSome downloads failed: {failures}. Re-run the script; Yahoo is sometimes flaky.")
        return 1
    print("\nAll data downloaded. Next:  python src/run_all.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
