"""
Writes README.md and linkedin/post.md from outputs/findings.json, so every number in the
write-up matches the latest run. Re-run after refreshing the data.
"""
from __future__ import annotations

import calendar
from datetime import date

from common import ROOT, load_findings

GITHUB_URL = "https://github.com/bhaveshgandhi11/rupee-gold-story"


def pct(x, d=1, sign=False):
    return "n/a" if x is None else (f"{x:+.{d}f}%" if sign else f"{x:.{d}f}%")


def inr(x):
    return "n/a" if x is None else f"₹{x:,.0f}"


def build(f: dict) -> tuple[str, str]:
    c1, c2, c3, c4, c5 = (f[k] for k in ("ch1", "ch2", "ch3", "ch4", "ch5"))
    full, ten = c1["full_period"], c1["last_10_years"]
    start_y, end_d = full["start"][:4], full["end"]
    ev26 = next((e for e in c2["passthrough_events"] if e["effective_date"].startswith("2026")), None)
    ev24 = next((e for e in c2["passthrough_events"] if e["effective_date"].startswith("2024")), None)
    dh = c2["festival"].get("Dhanteras", {})
    at = c2["festival"].get("Akshaya Tritiya", {})

    def sig(d):
        p = d.get("p_value")
        if p is None:
            return "not enough years to test"
        return "statistically significant (p = %.3f)" % p if p < 0.05 else "not statistically significant (p = %.2f)" % p

    bm = c3["nifty_bad_months"]
    pn, pg = c3["portfolio"]["nifty_only"], c3["portfolio"]["nifty_plus_gold"]
    mae = c5["mae_pp"]
    naive_name = next(iter(mae))
    month_hi = calendar.month_name[c2["most_expensive_month"]]
    month_lo = calendar.month_name[c2["cheapest_month"]]
    ml_line = (f"**{c5['best_model']}** cut the error by {c5['improvement_vs_naive_pct']:.0f}% vs the naive guess"
               if c5["best_model"] != naive_name and c5["improvement_vs_naive_pct"] >= 5
               else "Nothing clearly beat the naive \"same as this month\" guess - an honest, useful result")

    readme = f"""# The Rupee Gold Story
### What XAUUSD doesn't tell Indian investors

![Gold in USD vs INR](outputs/charts/ch1_gold_usd_vs_inr_index.png)

Most gold analysis looks at **XAUUSD**, the price of gold in US dollars. But an Indian buyer pays in
rupees, pays import duty, and buys at a local price that can sit above or below the "fair" price.
This project measures each of those layers using {full['years']:.0f} years of daily data
({start_y} to {end_d}).

> Data analysis project: **SQL, Python (pandas, NumPy, SciPy, scikit-learn), statistics,
> machine learning, Excel modelling and Power BI**. Analysis only - not investment advice.

---

## Key findings

| # | Question | Answer |
|---|---|---|
| 1 | How much did gold return in dollars vs rupees since {start_y}? | **{pct(full['cagr_usd_pct'])} a year in USD vs {pct(full['cagr_inr_pct'])} a year in rupees** |
| 2 | How much of an Indian's gold return came from the rupee weakening? | **{pct(full['rupee_share_of_return_pct'], 0)}** of it |
| 3 | When India changes import duty, how much reaches buyers within a week? | On average **{pct(c2['avg_pass_through_pct'], 0)}** of the change |
| 4 | Is gold dearer around Dhanteras than in the weeks before? | Average uplift {dh.get('avg_uplift_pp', 0):+.2f} pp, {sig(dh)} |
| 5 | In Nifty's worst 10% of months, what did gold do? | Nifty averaged {pct(bm['avg_asset_return_pct'], 1, True)}, gold in rupees {pct(bm['avg_hedge_return_pct'], 1, True)} (positive in {pct(bm['hedge_positive_pct'], 0)} of those months) |
| 6 | Does gold still follow US real interest rates? | Gold is **{pct(c4['latest_gap_pct'], 0, True)}** away from what the pre-2022 rule predicts |
| 7 | Can ML predict next month's Indian premium? | {ml_line} |

---

## Chapter 1 - Dollar gold vs rupee gold
Rupee gold = dollar gold x USD/INR. Taking logs makes the split exact, so each year's return can be divided
between **the gold price** and **the rupee's move**.

- {start_y} to {end_d}: gold rose **{pct(full['total_return_usd_pct'], 0)}** in dollars but **{pct(full['total_return_inr_pct'], 0)}** in rupees.
- Last 10 years: **{pct(ten['total_return_usd_pct'], 0)}** in dollars vs **{pct(ten['total_return_inr_pct'], 0)}** in rupees.
- Gold rose in rupees in {pct(c1['years_gold_up_in_inr_pct'], 0)} of calendar years, vs {pct(c1['years_gold_up_in_usd_pct'], 0)} in dollars.
- Years when a weaker rupee softened a dollar loss: {', '.join(map(str, c1['years_rupee_cushioned_losses'])) or 'none'}.

![Annual split](outputs/charts/ch1_annual_return_split.png)

## Chapter 2 - The Indian premium
Fair landed price (₹ per 10 g, before GST) = XAUUSD x USDINR / 31.1035 x 10 x (1 + import duty).
Indian price source: *{c2['price_source']}*.

- Latest fair landed price: **{inr(c2['latest_landed_price_10g'])} per 10 g**; latest premium {pct(c2['latest_premium_pct'], 2, True)}.
- Deepest discount: **{pct(c2['deepest_discount_pct'], 1, True)}** ({c2['deepest_discount_date']}). Highest premium: {pct(c2['highest_premium_pct'], 1, True)} ({c2['highest_premium_date']}).
{f"- **July 2024 duty cut (15% to 6%)**: the fair price should have fallen {pct(abs(ev24['expected_price_change_pct']))}; the Indian price moved {pct(ev24['actual_price_change_pct'], 1, True)} within a week (relative to the international price)." if ev24 else ""}
{f"- **May 2026 duty hike (6% to 15%)**: the fair price should have risen {pct(ev26['expected_price_change_pct'])}; the Indian price moved {pct(ev26['actual_price_change_pct'], 1, True)} within a week, and sat {pct(ev26['premium_60d_after_pct'], 1, True)} vs the fair price on average over the next 60 trading days." if ev26 else ""}
- Dhanteras window vs the weeks before: {dh.get('avg_uplift_pp', 0):+.2f} pp on average, higher in {pct(dh.get('years_with_uplift_pct'), 0)} of years - {sig(dh)}.
- Akshaya Tritiya: {at.get('avg_uplift_pp', 0):+.2f} pp - {sig(at)}.
- Relative to each year's average, **{month_hi}** is typically the most expensive month and **{month_lo}** the cheapest.

![Premium vs duty](outputs/charts/ch2_premium_vs_duty.png)
![Duty pass-through](outputs/charts/ch2_duty_passthrough.png)
![Premium by month](outputs/charts/ch2_premium_by_month.png)

## Chapter 3 - Is gold a safe haven for Indians?
- Correlation of monthly gold (₹) and Nifty returns: **{c3['monthly_corr_gold_inr_nifty']:.2f}**.
- In {c3['events_count']} market crises, gold in rupees beat Nifty over the next 20 trading days **{c3['events_gold_beat_nifty_20d']} times**.
- A portfolio of 85% Nifty + 15% gold (rebalanced monthly) vs 100% Nifty since {str(c3['portfolio']['start'])[:4]}:
  return {pct(pg['cagr_pct'])} vs {pct(pn['cagr_pct'])} a year, volatility {pct(pg['volatility_pct'])} vs {pct(pn['volatility_pct'])},
  worst fall {pct(pg['max_drawdown_pct'], 0)} vs {pct(pn['max_drawdown_pct'], 0)}.

![Worst Nifty months](outputs/charts/ch3_worst_nifty_months.png)
![Crisis event study](outputs/charts/ch3_crisis_event_study.png)
![Drawdowns](outputs/charts/ch3_portfolio_drawdowns.png)

## Chapter 4 - Gold's broken rule
Fitted on {c4['train_period']}, the model says each +1 pp in the US 10-year real yield moves gold by
**{pct(c4['gold_change_per_1pp_real_yield_pct'], 0, True)}** (R² = {c4['r_squared_train']:.2f}).
Weekly correlation before 2022: {c4['corr_weekly_pre_2022']:.2f}; after 2021: {c4['corr_weekly_post_2021'] if c4['corr_weekly_post_2021'] is None else round(c4['corr_weekly_post_2021'], 2)}.
Latest: gold ${c4['latest_gold_usd']:,.0f} vs model ${c4['latest_model_gold_usd']:,.0f}.

![Real yield model](outputs/charts/ch4_real_yield_model.png)
![Rolling correlation](outputs/charts/ch4_rolling_correlation.png)

## Chapter 5 - Predicting next month's premium (machine learning)
Walk-forward test over {c5['months']} months (models only see the past). Mean absolute error:
{chr(10).join(f"- {k}: **{v:.3f} pp**" for k, v in mae.items())}

Result: {ml_line}. Most useful features: {', '.join(c5['top_features'])}.

![Model error](outputs/charts/ch5_model_error.png)
![Feature importance](outputs/charts/ch5_feature_importance.png)

---

## Tools and skills shown

| Skill | Where |
|---|---|
| Data collection (APIs) | `src/download_data.py` - Yahoo Finance, FRED |
| Data cleaning and quality checks | `src/build_database.py` -> `outputs/tables/data_quality_report.csv` |
| SQL (star schema, CTEs, window functions, views) | `sql/schema.sql`, `sql/analysis_queries.sql` |
| Python analysis (pandas, NumPy) | `src/ch1` to `src/ch4` |
| Statistics (log decomposition, t-tests, event study, regression) | `src/ch2`, `src/ch3`, `src/ch4` |
| Machine learning (walk-forward CV, permutation importance) | `src/ch5_model.py` |
| Excel modelling (formulas, data validation, charts) | `excel/Gold_Fair_Price_Calculator.xlsx` |
| Dashboarding (Power BI, DAX) | `dashboard/powerbi_guide.md`, `outputs/powerbi/` |
| Data storytelling | this README, `notebooks/gold_story.ipynb` |

## Project structure
```
rupee-gold-story/
├── config/            duty history, festival dates, crisis events (editable CSVs)
├── data/raw/          downloaded prices          data/manual/  optional IBJA/MCX file
├── sql/               schema + analysis queries
├── src/               pipeline: download -> database -> SQL -> 5 chapters -> exports
├── notebooks/         gold_story.ipynb - the full walkthrough
├── outputs/           charts/, tables/, powerbi/, findings.json
├── excel/             Gold_Fair_Price_Calculator.xlsx
└── dashboard/         Power BI guide (+ your .pbix and screenshots)
```

## How to run
```bash
pip install -r requirements.txt
python src/run_all.py          # downloads data, builds everything, rewrites this README
```

## Data sources and limitations
- **Gold**: COMEX gold futures (GC=F), a close proxy for spot XAUUSD. **USD/INR**: Yahoo Finance INR=X.
- **Indian price**: {c2['price_source']}. The ETF proxy carries its own small premium/discount to NAV; official IBJA rates are better (see `data/manual/README.md`).
- **Import duty history**: World Gold Council and Ministry of Finance notifications (`config/duty_history.csv`). Pre-2012 flat duty is approximated as 1%.
- **Real yields**: FRED series DFII10. Festival dates: `config/festivals.csv`.
- Returns ignore GST, making charges, storage and taxes on gains. This is analysis, not investment advice.

*Last updated: {date.today():%d %B %Y}*
"""

    post = f"""Gold rose {pct(full['total_return_usd_pct'], 0)} in US dollars since {start_y}.
For an Indian buyer it rose {pct(full['total_return_inr_pct'], 0)}.

Where did the difference come from? I spent the last few weeks finding out. 🧵

I built "The Rupee Gold Story" - a data analysis project on {full['years']:.0f} years of daily XAUUSD, USD/INR, Nifty, import-duty and US interest-rate data.

5 things I found:

1️⃣ {pct(full['rupee_share_of_return_pct'], 0)} of an Indian's gold return came from the rupee weakening, not from gold itself.

2️⃣ When India changes import duty, only about {pct(c2['avg_pass_through_pct'], 0)} of the change shows up in Indian prices within a week.{f" After the May 2026 hike to 15%, the fair price should have jumped {pct(ev26['expected_price_change_pct'])}; the Indian price moved {pct(ev26['actual_price_change_pct'], 1, True)}." if ev26 else ""}

3️⃣ The "Dhanteras premium": {dh.get('avg_uplift_pp', 0):+.2f} percentage points vs the weeks before - {sig(dh).split(' (')[0]}.

4️⃣ In Nifty's worst 10% of months, gold in rupees averaged {pct(bm['avg_hedge_return_pct'], 1, True)} and was positive {pct(bm['hedge_positive_pct'], 0)} of the time.

5️⃣ The old rule "high real interest rates = falling gold" broke after 2021. Gold is now {pct(c4['latest_gap_pct'], 0, True)} away from what that rule predicts.

Bonus: I trained ML models to predict next month's Indian premium. Result: {ml_line}.

🛠 Tools: SQL (SQLite, window functions) | Python (pandas, SciPy, scikit-learn) | Excel | Power BI | Statistics | Data storytelling

📂 Full code, charts and an Excel fair-price calculator on GitHub: {GITHUB_URL}

What surprised you most? 👇

(Analysis only - not investment advice.)

#DataAnalytics #DataAnalysis #Python #SQL #PowerBI #Excel #Gold #XAUUSD #IndianEconomy #PortfolioProject #OpenToWork
"""

    carousel = f"""
---

## Carousel (PDF slides for LinkedIn - export from Canva / PowerPoint)

1. **Cover** - "Gold rose {pct(full['total_return_usd_pct'], 0)} in dollars. In rupees: {pct(full['total_return_inr_pct'], 0)}." + your name
2. **Chart**: `ch1_gold_usd_vs_inr_index.png` - "Same metal, two returns"
3. **Chart**: `ch1_annual_return_split.png` - "{pct(full['rupee_share_of_return_pct'], 0)} came from the rupee"
4. **Chart**: `ch2_premium_vs_duty.png` - "Every duty change rewrites the price"
5. **Chart**: `ch2_duty_passthrough.png` - "Only ~{pct(c2['avg_pass_through_pct'], 0)} passes through in a week"
6. **Chart**: `ch3_worst_nifty_months.png` - "When markets fell hardest"
7. **Chart**: `ch4_real_yield_model.png` - "Gold's broken rule"
8. **Tools slide** - SQL, Python, Excel, Power BI, ML logos/text + "Link in comments"
"""
    return readme, post + carousel


def main() -> None:
    readme, post = build(load_findings())
    (ROOT / "README.md").write_text(readme, encoding="utf-8")
    (ROOT / "linkedin").mkdir(exist_ok=True)
    (ROOT / "linkedin" / "post.md").write_text(post, encoding="utf-8")
    print("README.md and linkedin/post.md written")


if __name__ == "__main__":
    main()
