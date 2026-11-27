"""Export tidy, Power BI-ready CSVs to outputs/powerbi/ (see dashboard/powerbi_guide.md)."""
from __future__ import annotations

import pandas as pd

from common import CONFIG, POWERBI, TABLES, load_daily


def main() -> None:
    POWERBI.mkdir(parents=True, exist_ok=True)
    df = load_daily()
    prem = pd.read_csv(TABLES / "ch2_premium_daily.csv", index_col=0, parse_dates=True)
    daily = pd.DataFrame({
        "Date": df.index,
        "Gold USD per oz": df.gold_usd.values,
        "USD INR": df.usdinr.values,
        "Gold INR per 10g (no duty)": df.gold_inr_10g_no_duty.values,
        "Fair landed price INR per 10g": df.gold_inr_10g_landed.values,
        "Import duty %": df.duty_pct.values,
        "Nifty 50": df.nifty.values,
        "S&P 500": df.sp500.values,
        "US real yield %": df.real_yield_10y.values,
        "Festival": df.festival.fillna("None").values,
        "Wedding season": df.is_wedding_season.fillna(0).astype(int).values,
        "Indian FY": df.indian_fy.values,
    }).set_index("Date")
    daily = daily.join(prem[["domestic_price_10g", "premium_pct"]].rename(
        columns={"domestic_price_10g": "Indian price INR per 10g", "premium_pct": "Premium %"}))
    daily.round(4).to_csv(POWERBI / "fact_daily.csv")

    pd.read_csv(TABLES / "ch1_annual_decomposition.csv").to_csv(POWERBI / "annual_decomposition.csv", index=False)
    pd.read_csv(TABLES / "ch2_duty_passthrough.csv").to_csv(POWERBI / "duty_passthrough.csv", index=False)
    pd.read_csv(TABLES / "ch3_crisis_events.csv").to_csv(POWERBI / "crisis_events.csv", index=False)
    pd.read_csv(TABLES / "ch3_monthly_returns.csv").to_csv(POWERBI / "monthly_returns.csv", index=False)
    pd.read_csv(TABLES / "ch3_portfolio_growth.csv").to_csv(POWERBI / "portfolio_growth.csv", index=False)
    pd.read_csv(CONFIG / "duty_history.csv").to_csv(POWERBI / "dim_duty.csv", index=False)
    print(f"Power BI files written to {POWERBI}")


if __name__ == "__main__":
    main()
