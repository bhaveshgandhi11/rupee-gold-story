# Optional: official Indian gold prices

By default the project uses the **Nippon India Gold BeES ETF** (NSE: GOLDBEES) as a proxy for the
Indian domestic gold price, because it downloads automatically. The ETF's NAV is based on the
domestic price of gold *including* import duty, so it captures the Indian premium/discount, but it
also carries the ETF's own small premium/discount to NAV and its expense ratio.

For a cleaner Chapter 2, put official daily rates in this folder as **`india_gold_price.csv`**:

| column | meaning |
|---|---|
| `date` | YYYY-MM-DD |
| `price_per_10g` | 24K (999) gold, rupees per 10 grams, **excluding GST** |

Where to get it:
- **IBJA** (India Bullion and Jewellers Association) - https://ibjarates.com - daily AM/PM rates
- **MCX** - historical spot/futures data from https://www.mcxindia.com (Market Data -> Historical Data)

If this file exists, `run_all.py` uses it automatically and skips the ETF calibration step.
