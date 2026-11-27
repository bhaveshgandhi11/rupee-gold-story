# The Rupee Gold Story
### What XAUUSD doesn't tell Indian investors

![Gold in USD vs INR](outputs/charts/ch1_gold_usd_vs_inr_index.png)

Most gold analysis looks at **XAUUSD**, the price of gold in US dollars. But an Indian buyer pays in
rupees, pays import duty, and buys at a local price that can sit above or below the "fair" price.
This project measures each of those layers using 22 years of daily data
(2005 to 2026-11-27).

> Data analysis project: **SQL, Python (pandas, NumPy, SciPy, scikit-learn), statistics,
> machine learning, Excel modelling and Power BI**. Analysis only - not investment advice.

---

## Key findings

| # | Question | Answer |
|---|---|---|
| 1 | How much did gold return in dollars vs rupees since 2005? | **10.3% a year in USD vs 14.2% a year in rupees** |
| 2 | How much of an Indian's gold return came from the rupee weakening? | **26%** of it |
| 3 | When India changes import duty, how much reaches buyers within a week? | On average **101%** of the change |
| 4 | Is gold dearer around Dhanteras than in the weeks before? | Average uplift +1.09 pp, statistically significant (p = 0.033) |
| 5 | In Nifty's worst 10% of months, what did gold do? | Nifty averaged -9.7%, gold in rupees +2.3% (positive in 65% of those months) |
| 6 | Does gold still follow US real interest rates? | Gold is **+541%** away from what the pre-2022 rule predicts |
| 7 | Can ML predict next month's Indian premium? | Nothing clearly beat the naive "same as this month" guess - an honest, useful result |

---

## Chapter 1 - Dollar gold vs rupee gold
Rupee gold = dollar gold x USD/INR. Taking logs makes the split exact, so each year's return can be divided
between **the gold price** and **the rupee's move**.

- 2005 to 2026-11-27: gold rose **760%** in dollars but **1740%** in rupees.
- Last 10 years: **210%** in dollars vs **320%** in rupees.
- Gold rose in rupees in 81% of calendar years, vs 67% in dollars.
- Years when a weaker rupee softened a dollar loss: 2013, 2014, 2015, 2018, 2021, 2022, 2026.

![Annual split](outputs/charts/ch1_annual_return_split.png)

## Chapter 2 - The Indian premium
Fair landed price (₹ per 10 g, before GST) = XAUUSD x USDINR / 31.1035 x 10 x (1 + import duty).
Indian price source: *Gold BeES ETF (NSE) calibrated to grams per unit*.

- Latest fair landed price: **₹126,625 per 10 g**; latest premium +1.50%.
- Deepest discount: **-7.7%** (2020-03-24). Highest premium: +12.2% (2013-12-04).
- **July 2024 duty cut (15% to 6%)**: the fair price should have fallen 7.8%; the Indian price moved -6.7% within a week (relative to the international price).
- **May 2026 duty hike (6% to 15%)**: the fair price should have risen 8.5%; the Indian price moved +7.8% within a week, and sat -0.6% vs the fair price on average over the next 60 trading days.
- Dhanteras window vs the weeks before: +1.09 pp on average, higher in 73% of years - statistically significant (p = 0.033).
- Akshaya Tritiya: +0.79 pp - not statistically significant (p = 0.05).
- Relative to each year's average, **November** is typically the most expensive month and **August** the cheapest.

![Premium vs duty](outputs/charts/ch2_premium_vs_duty.png)
![Duty pass-through](outputs/charts/ch2_duty_passthrough.png)
![Premium by month](outputs/charts/ch2_premium_by_month.png)

## Chapter 3 - Is gold a safe haven for Indians?
- Correlation of monthly gold (₹) and Nifty returns: **-0.09**.
- In 13 market crises, gold in rupees beat Nifty over the next 20 trading days **11 times**.
- A portfolio of 85% Nifty + 15% gold (rebalanced monthly) vs 100% Nifty since 2007:
  return 10.2% vs 8.9% a year, volatility 17.4% vs 20.5%,
  worst fall -47% vs -55%.

![Worst Nifty months](outputs/charts/ch3_worst_nifty_months.png)
![Crisis event study](outputs/charts/ch3_crisis_event_study.png)
![Drawdowns](outputs/charts/ch3_portfolio_drawdowns.png)

## Chapter 4 - Gold's broken rule
Fitted on 2005-2021, the model says each +1 pp in the US 10-year real yield moves gold by
**-28%** (R² = 0.75).
Weekly correlation before 2022: -0.29; after 2021: -0.22.
Latest: gold $3,688 vs model $575.

![Real yield model](outputs/charts/ch4_real_yield_model.png)
![Rolling correlation](outputs/charts/ch4_rolling_correlation.png)

## Chapter 5 - Predicting next month's premium (machine learning)
Walk-forward test over 211 months (models only see the past). Mean absolute error:
- Naive (same as this month): **0.778 pp**
- Ridge regression: **0.832 pp**
- Gradient boosting: **0.980 pp**

Result: Nothing clearly beat the naive "same as this month" guess - an honest, useful result. Most useful features: Premium this month, Rupee move (1 month), Wedding season.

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
- **Indian price**: Gold BeES ETF (NSE) calibrated to grams per unit. The ETF proxy carries its own small premium/discount to NAV; official IBJA rates are better (see `data/manual/README.md`).
- **Import duty history**: World Gold Council and Ministry of Finance notifications (`config/duty_history.csv`). Pre-2012 flat duty is approximated as 1%.
- **Real yields**: FRED series DFII10. Festival dates: `config/festivals.csv`.
- Returns ignore GST, making charges, storage and taxes on gains. This is analysis, not investment advice.

*Last updated: 27 November 2026*
