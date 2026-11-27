# Power BI dashboard - build guide

`python src/run_all.py` writes ready-to-load CSVs to `outputs/powerbi/`. This guide turns them into a
3-page dashboard in about an hour. Save the finished file as `dashboard/Rupee_Gold_Story.pbix` and
put screenshots in `dashboard/screenshots/` so they show on GitHub.

## 1. Load the data
Home -> Get data -> Text/CSV, load every file in `outputs/powerbi/`:

| Table | Grain | Key column |
|---|---|---|
| `fact_daily` | one row per trading day | `Date` |
| `monthly_returns` | one row per month | `date` |
| `annual_decomposition` | one row per year | `year` |
| `duty_passthrough` | one row per duty change | `effective_date` |
| `crisis_events` | one row per crisis | `event` |
| `portfolio_growth` | one row per month | `date` |
| `dim_duty` | one row per duty regime | `effective_date` |

Create a calendar table (Modeling -> New table) and relate it to `fact_daily[Date]`:

```DAX
Calendar =
ADDCOLUMNS (
    CALENDAR ( MIN ( fact_daily[Date] ), MAX ( fact_daily[Date] ) ),
    "Year", YEAR ( [Date] ),
    "Month", FORMAT ( [Date], "MMM" ),
    "MonthNo", MONTH ( [Date] ),
    "Indian FY", IF ( MONTH ( [Date] ) >= 4,
                      "FY" & YEAR ( [Date] ) & "-" & RIGHT ( YEAR ( [Date] ) + 1, 2 ),
                      "FY" & YEAR ( [Date] ) - 1 & "-" & RIGHT ( YEAR ( [Date] ), 2 ) )
)
```

## 2. Measures

```DAX
Latest Date = MAX ( fact_daily[Date] )

Gold USD (latest) =
CALCULATE ( MAX ( fact_daily[Gold USD per oz] ), fact_daily[Date] = [Latest Date] )

Fair Price 10g (latest) =
CALCULATE ( MAX ( fact_daily[Fair landed price INR per 10g] ), fact_daily[Date] = [Latest Date] )

Premium % (avg) = AVERAGE ( fact_daily[Premium %] ) / 100

Duty Paid per 10g =
AVERAGEX ( fact_daily,
           fact_daily[Gold INR per 10g (no duty)] * fact_daily[Import duty %] / 100 )

Gold INR Return (period) =
VAR FirstDay = MIN ( fact_daily[Date] )
VAR LastDay  = MAX ( fact_daily[Date] )
RETURN
    DIVIDE (
        CALCULATE ( MAX ( fact_daily[Gold INR per 10g (no duty)] ), fact_daily[Date] = LastDay ),
        CALCULATE ( MAX ( fact_daily[Gold INR per 10g (no duty)] ), fact_daily[Date] = FirstDay )
    ) - 1

Gold USD Return (period) =
VAR FirstDay = MIN ( fact_daily[Date] )
VAR LastDay  = MAX ( fact_daily[Date] )
RETURN
    DIVIDE (
        CALCULATE ( MAX ( fact_daily[Gold USD per oz] ), fact_daily[Date] = LastDay ),
        CALCULATE ( MAX ( fact_daily[Gold USD per oz] ), fact_daily[Date] = FirstDay )
    ) - 1

Rupee Bonus (pp) = [Gold INR Return (period)] - [Gold USD Return (period)]
```

## 3. Pages

**Page 1 - "Dollar gold vs rupee gold"**
- KPI cards: Gold USD (latest), Fair Price 10g (latest), Gold INR Return (period), Rupee Bonus (pp)
- Line chart: `Gold USD per oz` and `Gold INR per 10g (no duty)`. Use **two separate visuals**, never a dual axis.
- Stacked column: `annual_decomposition[contrib_gold_price_pct]` and `[contrib_rupee_pct]` by `year`
- Slicer: Calendar[Year] (between)

**Page 2 - "The Indian premium"**
- Line chart: `Premium %` by Date, with a constant line at 0
- Step line (small visual above it): `Import duty %` by Date
- Clustered bar: `duty_passthrough` expected vs actual price change, by `label`
- Column chart: average `Premium %` by Calendar[Month] (sort by MonthNo)
- Slicer: Festival

**Page 3 - "Safe haven test"**
- Table: `crisis_events` with conditional formatting (red/green) on the % columns
- Line chart: `portfolio_growth` both portfolios
- Scatter: `monthly_returns[nifty]` (x) vs `monthly_returns[gold_inr]` (y)

## 4. Design tips
- Colours: blue `#257DE0` for USD/Nifty, orange `#F47230` for rupee gold, grey for everything else.
- One message per visual; put the message in the visual title ("Rupee weakness added X pp a year").
- Export each page as an image (File -> Export -> PDF/PNG) for the README and LinkedIn carousel.
