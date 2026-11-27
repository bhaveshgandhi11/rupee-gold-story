Gold rose 760% in US dollars since 2005.
For an Indian buyer it rose 1740%.

Where did the difference come from? I spent the last few weeks finding out. 🧵

I built "The Rupee Gold Story" - a data analysis project on 22 years of daily XAUUSD, USD/INR, Nifty, import-duty and US interest-rate data.

5 things I found:

1️⃣ 26% of an Indian's gold return came from the rupee weakening, not from gold itself.

2️⃣ When India changes import duty, only about 101% of the change shows up in Indian prices within a week. After the May 2026 hike to 15%, the fair price should have jumped 8.5%; the Indian price moved +7.8%.

3️⃣ The "Dhanteras premium": +1.09 percentage points vs the weeks before - statistically significant.

4️⃣ In Nifty's worst 10% of months, gold in rupees averaged +2.3% and was positive 65% of the time.

5️⃣ The old rule "high real interest rates = falling gold" broke after 2021. Gold is now +541% away from what that rule predicts.

Bonus: I trained ML models to predict next month's Indian premium. Result: Nothing clearly beat the naive "same as this month" guess - an honest, useful result.

🛠 Tools: SQL (SQLite, window functions) | Python (pandas, SciPy, scikit-learn) | Excel | Power BI | Statistics | Data storytelling

📂 Full code, charts and an Excel fair-price calculator on GitHub: https://github.com/bhaveshgandhi11/rupee-gold-story

What surprised you most? 👇

(Analysis only - not investment advice.)

#DataAnalytics #DataAnalysis #Python #SQL #PowerBI #Excel #Gold #XAUUSD #IndianEconomy #PortfolioProject #OpenToWork

---

## Carousel (PDF slides for LinkedIn - export from Canva / PowerPoint)

1. **Cover** - "Gold rose 760% in dollars. In rupees: 1740%." + your name
2. **Chart**: `ch1_gold_usd_vs_inr_index.png` - "Same metal, two returns"
3. **Chart**: `ch1_annual_return_split.png` - "26% came from the rupee"
4. **Chart**: `ch2_premium_vs_duty.png` - "Every duty change rewrites the price"
5. **Chart**: `ch2_duty_passthrough.png` - "Only ~101% passes through in a week"
6. **Chart**: `ch3_worst_nifty_months.png` - "When markets fell hardest"
7. **Chart**: `ch4_real_yield_model.png` - "Gold's broken rule"
8. **Tools slide** - SQL, Python, Excel, Power BI, ML logos/text + "Link in comments"
