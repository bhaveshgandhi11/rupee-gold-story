"""Shared paths, data loading, chart style and the findings store."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANUAL = ROOT / "data" / "manual"
CONFIG = ROOT / "config"
DB_PATH = ROOT / "data" / "gold.db"
CHARTS = ROOT / "outputs" / "charts"
TABLES = ROOT / "outputs" / "tables"
POWERBI = ROOT / "outputs" / "powerbi"
FINDINGS = ROOT / "outputs" / "findings.json"

TROY_OUNCE_G = 31.1034768

# ---------------------------------------------------------------- colours
# Validated categorical order (blue, orange, aqua) + neutral inks.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
RED, GREEN = "#ec4647", "#008a17"
INK, INK_2, GRID, MUTED = "#191919", "#666666", "#e6e6e6", "#b3b3b3"


def set_style() -> None:
    plt.rcParams.update({
        "figure.figsize": (10, 5.2),
        "figure.dpi": 110,
        "savefig.dpi": 160,
        "savefig.bbox": "tight",
        "font.size": 11,
        "font.family": "DejaVu Sans",
        "axes.titlesize": 15,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlepad": 26,
        "axes.labelcolor": INK_2,
        "axes.edgecolor": GRID,
        "axes.linewidth": 0.8,
        "axes.grid": True,
        "axes.axisbelow": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "grid.color": GRID,
        "grid.linewidth": 0.7,
        "xtick.color": INK_2,
        "ytick.color": INK_2,
        "text.color": INK,
        "legend.frameon": False,
        "lines.linewidth": 2,
    })


def subtitle(ax, text: str) -> None:
    """Grey one-line subtitle under the bold left-aligned title."""
    ax.annotate(text, (0, 1), xycoords="axes fraction", xytext=(0, 7), textcoords="offset points",
                color=INK_2, fontsize=10.5, va="bottom", ha="left")


def source_note(fig, text: str = "Source: Yahoo Finance, FRED, World Gold Council duty history. "
                                  "Analysis: The Rupee Gold Story") -> None:
    """Source line placed just below everything already drawn (tick labels, x-axis titles)."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    bottom = min(ax.get_tightbbox(renderer).y0 for ax in fig.axes) / fig.bbox.height
    fig.text(0.01, bottom - 0.015, text, color=INK_2, fontsize=8.5, ha="left", va="top")


def save(fig, name: str) -> Path:
    CHARTS.mkdir(parents=True, exist_ok=True)
    path = CHARTS / f"{name}.png"
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return path


# ---------------------------------------------------------------- data
def connect() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError("data/gold.db not found - run  python src/build_database.py  first")
    return sqlite3.connect(DB_PATH)


def load_daily(ffill_limit: int = 5) -> pd.DataFrame:
    """Wide daily table from the SQL view, aligned across Indian/US holidays."""
    with connect() as con:
        df = pd.read_sql("SELECT * FROM v_daily_wide ORDER BY date", con, parse_dates=["date"])
    df = df.set_index("date")
    price_cols = ["gold_usd", "usdinr", "nifty", "sp500", "dxy", "goldbees", "bitcoin",
                  "real_yield_10y", "india_gold_10g"]
    df[price_cols] = df[price_cols].ffill(limit=ffill_limit)
    df["duty_pct"] = df["duty_pct"].ffill()
    df["gold_inr_10g_no_duty"] = df["gold_usd"] * df["usdinr"] / TROY_OUNCE_G * 10
    df["gold_inr_10g_landed"] = df["gold_inr_10g_no_duty"] * (1 + df["duty_pct"] / 100)
    # keep weekdays only (Bitcoin trades at weekends; others do not)
    df = df[df.index.dayofweek < 5]
    return df


def load_config(name: str, date_cols: list[str]) -> pd.DataFrame:
    return pd.read_csv(CONFIG / name, parse_dates=date_cols)


# ---------------------------------------------------------------- findings
def save_findings(section: str, values: dict) -> None:
    data = json.loads(FINDINGS.read_text()) if FINDINGS.exists() else {}
    data[section] = values
    FINDINGS.parent.mkdir(parents=True, exist_ok=True)
    FINDINGS.write_text(json.dumps(data, indent=2, default=_json_default))


def load_findings() -> dict:
    return json.loads(FINDINGS.read_text()) if FINDINGS.exists() else {}


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else round(float(o), 4)
    if isinstance(o, (pd.Timestamp,)):
        return o.strftime("%Y-%m-%d")
    raise TypeError(type(o))


def cagr(start_value: float, end_value: float, years: float) -> float:
    return (end_value / start_value) ** (1 / years) - 1


def max_drawdown(series: pd.Series) -> float:
    return float((series / series.cummax() - 1).min())
