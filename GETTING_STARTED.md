# Getting started: from zip to GitHub to LinkedIn

You can delete this file before publishing, or keep it as a "how to reproduce" guide.

## Step 1: Set up (about 10 minutes)
1. Install **Python 3.10+** from python.org (tick "Add Python to PATH").
2. Unzip this folder somewhere simple, e.g. `D:\Projects\rupee-gold-story`.
3. Open a terminal in that folder (in File Explorer, type `cmd` in the address bar) and run:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

## Step 2: Run the project (about 2 minutes)
```bash
python src/run_all.py
```
This will:
- download about 20 years of data (gold, USD/INR, Nifty, S&P 500, Gold BeES, Bitcoin, US real yields)
- build the SQLite database `data/gold.db` and run the SQL queries
- run all 5 chapters and save 12 charts to `outputs/charts/`
- build `excel/Gold_Fair_Price_Calculator.xlsx`
- export Power BI files to `outputs/powerbi/`
- **write `README.md` and `linkedin/post.md` using your real numbers**

If a download fails, run it again (Yahoo is sometimes flaky). To re-run without downloading:
`python src/run_all.py --skip-download`

**Optional, for better results:** add official IBJA gold rates (see `data/manual/README.md`).

## Step 3: Check the results before publishing
- Read `README.md` from top to bottom. Every number is filled in automatically; make sure each one makes sense to you, because interviewers will ask about it.
- Look at every chart in `outputs/charts/`.
- Open the Excel calculator, change the yellow cells and watch the totals update.
- Open `notebooks/gold_story.ipynb` in Jupyter (`jupyter notebook`) and click **Run All**. Then save it, so the charts show on GitHub.
- Check `config/festivals.csv` (Dhanteras and Akshaya Tritiya dates) against a panchang if you want to be thorough.

## Step 4: Build the Power BI dashboard (about 1 hour)
Follow `dashboard/powerbi_guide.md`. Save the file as `dashboard/Rupee_Gold_Story.pbix` and export page
screenshots to `dashboard/screenshots/`. Then add one screenshot to the README, under "Tools and skills shown":
```markdown
![Power BI dashboard](dashboard/screenshots/page1.png)
```

## Step 5: Publish on GitHub
1. Create a free account at github.com, then click **New repository**. Name it `rupee-gold-story`, make it **Public**, and leave "Add a README" **unticked**.
2. In your project folder:
   ```bash
   git init
   git add .
   git commit -m "The Rupee Gold Story - gold analysis for Indian investors"
   git branch -M main
   git remote add origin https://github.com/<your-username>/rupee-gold-story.git
   git push -u origin main
   ```
3. On the repo page, click the gear next to **About** and add a description and topics:
   `data-analysis, python, sql, power-bi, gold, xauusd, india`.
4. In `src/write_report.py`, replace `<your-username>` in `GITHUB_URL`, re-run
   `python src/write_report.py`, then commit and push again.

## Step 6: Post on LinkedIn
1. Use `linkedin/post.md`. The text is ready, but rewrite the first two lines in your own voice.
2. Make the carousel (outline at the bottom of `post.md`) in Canva or PowerPoint, export it as **PDF**, and upload it as a "document" post. Carousels get far more reach than plain links.
3. Put the GitHub link in the **first comment** as well as in the post.
4. Post on a Tuesday to Thursday morning (8 to 10 am IST) and reply to every comment in the first hour.
5. Pin the post to your profile's **Featured** section, and add the project under **Projects**.

## Interview prep: questions you should be able to answer
- Why does the rupee return differ from the dollar return, and why is the log split exact?
- What is the fair landed price formula, and what does it leave out?
- Why did you compare festival windows with the weeks just before, instead of with all other days?
- Why walk-forward validation instead of a random train/test split?
- What are the limitations of using an ETF as the Indian price?
