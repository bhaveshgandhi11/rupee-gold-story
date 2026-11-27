"""
Builds excel/Gold_Fair_Price_Calculator.xlsx - a live Excel model (all formulas, no pasted results):
  * Calculator     - what should 10 g / a jewellery piece cost today? (edit the yellow cells)
  * Annual Returns - year-end gold & USD/INR with formula-driven return split
  * Duty History   - India's import duty on gold since 2005
  * Notes          - sources and assumptions
"""
from __future__ import annotations

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

from common import CONFIG, ROOT, TABLES, load_daily

ARIAL = "Arial"
F_TITLE = Font(name=ARIAL, size=16, bold=True)
F_SUB = Font(name=ARIAL, size=10, italic=True, color="666666")
F_HEAD = Font(name=ARIAL, size=10, bold=True, color="FFFFFF")
F_INPUT = Font(name=ARIAL, size=10, color="0000FF")
F_CALC = Font(name=ARIAL, size=10, color="000000")
F_BOLD = Font(name=ARIAL, size=10, bold=True)
F_NORMAL = Font(name=ARIAL, size=10)
FILL_HEAD = PatternFill("solid", fgColor="1F3A5F")
FILL_INPUT = PatternFill("solid", fgColor="FFFF00")
FILL_TOTAL = PatternFill("solid", fgColor="FFF2CC")
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(top=THIN, bottom=THIN, left=THIN, right=THIN)
INR = '"₹"#,##0;("₹"#,##0);-'
INR2 = '"₹"#,##0.00;("₹"#,##0.00);-'
PCT = '0.0%;(0.0%);-'


def header(ws, row, labels, col=1):
    for i, text in enumerate(labels):
        c = ws.cell(row=row, column=col + i, value=text)
        c.font, c.fill, c.alignment, c.border = F_HEAD, FILL_HEAD, Alignment(horizontal="center", wrap_text=True), BOX


def calculator(wb, latest):
    ws = wb.active
    ws.title = "Calculator"
    ws["A1"], ws["A1"].font = "Gold Fair Price Calculator (India)", F_TITLE
    ws["A2"], ws["A2"].font = ("Edit the YELLOW cells (blue text). Everything else is a formula. "
                               "Example values are the latest in the project data."), F_SUB

    header(ws, 4, ["Input", "Value", "Unit / note"])
    inputs = [
        ("International gold price (XAUUSD)", round(latest["gold_usd"], 2), "USD per troy ounce", '#,##0.00'),
        ("Exchange rate (USD/INR)", round(latest["usdinr"], 4), "rupees per US dollar", '0.0000'),
        ("Import duty (customs + AIDC)", latest["duty"] / 100, "see Duty History sheet", PCT),
        ("GST on gold & jewellery", 0.03, "3% since July 2017", PCT),
        ("Purity", "22K", "pick 24K, 22K or 18K", "@"),
        ("Weight bought", 10, "grams", '#,##0.00'),
        ("Making charges", 0.10, "% of metal value - ask your jeweller", PCT),
    ]
    for i, (label, val, note, fmt) in enumerate(inputs):
        r = 5 + i
        ws.cell(r, 1, label).font = F_NORMAL
        c = ws.cell(r, 2, val)
        c.font, c.fill, c.number_format, c.border = F_INPUT, FILL_INPUT, fmt, BOX
        ws.cell(r, 3, note).font = F_SUB
    ws["B5"].comment = Comment("Source: Yahoo Finance GC=F close on the latest project date. Overwrite with today's price.", "Rupee Gold Story")
    ws["B6"].comment = Comment("Source: Yahoo Finance INR=X on the latest project date.", "Rupee Gold Story")
    ws["B7"].comment = Comment("Total effective import duty in force on the latest project date (config/duty_history.csv).", "Rupee Gold Story")
    dv = DataValidation(type="list", formula1='"24K,22K,18K"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add("B9")

    ws["E4"], ws["F4"] = "Purity", "Gold content"
    header(ws, 4, ["Purity", "Gold content"], col=5)
    for i, (k, v) in enumerate((("24K", 0.999), ("22K", 0.916), ("18K", 0.75))):
        ws.cell(5 + i, 5, k).font = F_NORMAL
        c = ws.cell(5 + i, 6, v)
        c.font, c.number_format = F_INPUT, "0.000"

    header(ws, 13, ["Calculation", "Value", "How it is calculated"])
    TROY = 31.1034768
    calc = [
        ("Troy ounce in grams", TROY, "constant", '0.0000000', F_INPUT),
        ("Gold price per gram (no duty)", "=B5*B6/B14", "XAUUSD x USDINR / 31.1035", INR2, F_CALC),
        ("Fair landed price, 24K per 10 g", "=B15*10*(1+B7)", "per gram x 10 x (1 + duty)", INR, F_CALC),
        ("Duty included in that 10 g price", "=B15*10*B7", "the government's share", INR, F_CALC),
        ("Gold content of chosen purity", "=INDEX($F$5:$F$7,MATCH(B9,$E$5:$E$7,0))", "lookup from purity table", "0.000", F_CALC),
        ("Metal value of your purchase", "=B16/10*B10*B18", "landed per g x grams x purity", INR, F_CALC),
        ("Making charges", "=B19*B11", "metal value x making %", INR, F_CALC),
        ("GST", "=(B19+B20)*B8", "(metal + making) x GST", INR, F_CALC),
        ("TOTAL YOU SHOULD PAY", "=B19+B20+B21", "metal + making + GST", INR, F_BOLD),
        ("Of which taxes (duty + GST)", "=B16/10*B10*B18*B7/(1+B7)+B21", "duty inside metal value + GST", INR, F_CALC),
        ("Taxes as % of total bill", "=IF(B22=0,0,B23/B22)", "", PCT, F_CALC),
    ]
    for i, (label, formula, note, fmt, font) in enumerate(calc):
        r = 14 + i
        ws.cell(r, 1, label).font = F_BOLD if font is F_BOLD else F_NORMAL
        c = ws.cell(r, 2, formula)
        c.font, c.number_format, c.border = font, fmt, BOX
        ws.cell(r, 3, note).font = F_SUB
    for col in "ABC":
        ws[f"{col}22"].fill = FILL_TOTAL
    ws["A26"], ws["A26"].font = ("Colour code: blue text on yellow = input you can change; black = formula. "
                                 "Analysis only, not investment advice."), F_SUB
    for col, w in (("A", 36), ("B", 18), ("C", 40), ("D", 3), ("E", 10), ("F", 13)):
        ws.column_dimensions[col].width = w


def annual_returns(wb):
    ws = wb.create_sheet("Annual Returns")
    ws["A1"], ws["A1"].font = "Gold in dollars vs rupees, year by year", F_TITLE
    ws["A2"], ws["A2"].font = "Year-end prices (blue) come from the project data; every return is an Excel formula.", F_SUB
    tbl = pd.read_csv(TABLES / "ch1_annual_decomposition.csv")
    df = load_daily()
    first = df[["gold_usd", "usdinr"]].dropna()
    first = first[first.index.year == tbl.year.min() - 1].iloc[-1]
    rows = [(int(tbl.year.min() - 1), first.gold_usd, first.usdinr)] + \
           list(zip(tbl.year.astype(int), tbl.gold_usd_year_end, tbl.usdinr_year_end))
    header(ws, 4, ["Year", "Gold (USD/oz)", "USD/INR", "Gold (₹ per 10 g, no duty)", "Return in USD",
                   "Rupee move vs USD", "Return in ₹", "Extra return from rupee (pp)"])
    for i, (yr, g, fx) in enumerate(rows):
        r = 5 + i
        ws.cell(r, 1, str(yr)).font = F_NORMAL
        for col, v, fmt in ((2, round(g, 2), '#,##0.00'), (3, round(fx, 4), '0.00')):
            c = ws.cell(r, col, v)
            c.font, c.number_format = F_INPUT, fmt
        ws.cell(r, 4, f"=B{r}*C{r}/31.1034768*10").number_format = INR
        if i > 0:
            ws.cell(r, 5, f"=B{r}/B{r-1}-1").number_format = PCT
            ws.cell(r, 6, f"=C{r}/C{r-1}-1").number_format = PCT
            ws.cell(r, 7, f"=D{r}/D{r-1}-1").number_format = PCT
            ws.cell(r, 8, f"=G{r}-E{r}").number_format = PCT
        for col in range(4, 9):
            ws.cell(r, col).font = F_CALC
    last = 4 + len(rows)
    s = last + 2
    ws.cell(s, 1, "Summary").font = F_BOLD
    summary = [
        ("Years covered", f"=COUNT(E6:E{last})", "0"),
        ("Compound annual return in USD", f"=(B{last}/B5)^(1/B{s+1})-1", PCT),
        ("Compound annual return in ₹", f"=(D{last}/D5)^(1/B{s+1})-1", PCT),
        ("Years gold rose in USD", f'=COUNTIF(E6:E{last},">0")', "0"),
        ("Years gold rose in ₹", f'=COUNTIF(G6:G{last},">0")', "0"),
        ("Average extra return from rupee (pp)", f"=AVERAGE(H6:H{last})", PCT),
    ]
    for i, (label, f, fmt) in enumerate(summary):
        ws.cell(s + 1 + i, 1, label).font = F_NORMAL
        c = ws.cell(s + 1 + i, 2, f)
        c.font, c.number_format = F_BOLD, fmt

    chart = BarChart()
    chart.type = "col"
    chart.title = "Annual gold return: USD vs ₹"
    chart.y_axis.title = "Return"
    chart.y_axis.number_format = "0%"
    chart.add_data(Reference(ws, min_col=5, min_row=4, max_row=last), titles_from_data=True)
    chart.add_data(Reference(ws, min_col=7, min_row=4, max_row=last), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=6, max_row=last))
    chart.series[0].graphicalProperties.solidFill = "257DE0"
    chart.series[1].graphicalProperties.solidFill = "F47230"
    chart.height, chart.width = 9, 22
    chart.roundedCorners = False
    chart.legend.overlay = False
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    ws.add_chart(chart, "J4")
    for col, w in zip("ABCDEFGH", (8, 14, 10, 22, 14, 16, 12, 22)):
        ws.column_dimensions[col].width = w


def duty_sheet(wb):
    ws = wb.create_sheet("Duty History")
    ws["A1"], ws["A1"].font = "India's import duty on gold", F_TITLE
    ws["A2"], ws["A2"].font = "Total effective customs duty (BCD + cess). Source: World Gold Council, Ministry of Finance notifications, news reports.", F_SUB
    duty = pd.read_csv(CONFIG / "duty_history.csv")
    header(ws, 4, ["Effective date", "Total duty", "Change (pp)", "Note"])
    for i, row in enumerate(duty.itertuples()):
        r = 5 + i
        ws.cell(r, 1, row.effective_date).font = F_INPUT
        c = ws.cell(r, 2, row.total_import_duty_pct / 100)
        c.font, c.number_format = F_INPUT, PCT
        if i:
            ws.cell(r, 3, f"=(B{r}-B{r-1})*100").number_format = '+0.00;-0.00;0'
        ws.cell(r, 4, row.note).font = F_NORMAL
    for col, w in zip("ABCD", (14, 11, 12, 80)):
        ws.column_dimensions[col].width = w


def notes(wb):
    ws = wb.create_sheet("Notes")
    lines = [
        ("Sources", True),
        ("Gold price: COMEX gold futures (Yahoo Finance GC=F), a close proxy for spot XAUUSD.", False),
        ("Exchange rate: Yahoo Finance INR=X (rupees per US dollar).", False),
        ("Import duty: World Gold Council India market updates; Ministry of Finance customs notifications.", False),
        ("", False),
        ("Assumptions", True),
        ("Fair landed price ignores bank charges, logistics and dealer margins, so real quotes differ by a small premium or discount.", False),
        ("Pre-2012 duty was a flat rupee amount per 10 g; it is approximated as 1% of value.", False),
        ("Purity factors: 24K = 99.9%, 22K = 91.6%, 18K = 75%.", False),
        ("GST of 3% applies to both metal value and making charges (rates as of 2026).", False),
        ("This workbook is for analysis and learning only - it is not financial advice.", False),
    ]
    for i, (text, bold) in enumerate(lines):
        ws.cell(1 + i, 1, text).font = F_BOLD if bold else F_NORMAL
    ws.column_dimensions["A"].width = 120


def main():
    df = load_daily()
    last = df[["gold_usd", "usdinr", "duty_pct"]].dropna().iloc[-1]
    wb = Workbook()
    calculator(wb, {"gold_usd": last.gold_usd, "usdinr": last.usdinr, "duty": last.duty_pct})
    annual_returns(wb)
    duty_sheet(wb)
    notes(wb)
    out = ROOT / "excel" / "Gold_Fair_Price_Calculator.xlsx"
    out.parent.mkdir(exist_ok=True)
    wb.save(out)
    print(f"Excel workbook written: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
