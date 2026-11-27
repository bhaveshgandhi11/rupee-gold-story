"""
Run the whole project end to end.

    python src/run_all.py                  # download fresh data, then everything
    python src/run_all.py --skip-download  # reuse data/raw/*.csv
"""
from __future__ import annotations

import argparse
import sys
import time

import build_database
import build_excel
import ch1_decomposition
import ch2_premium
import ch3_safe_haven
import ch4_real_yields
import ch5_model
import download_data
import export_powerbi
import run_sql
import write_report
from common import FINDINGS


def step(name, fn):
    t = time.time()
    print(f"\n=== {name} ===")
    result = fn()
    print(f"    done in {time.time() - t:.1f}s")
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-download", action="store_true")
    args = ap.parse_args()
    if not args.skip_download and step("1. Download data", download_data.main) != 0:
        return 1
    if step("2. Build SQLite database", build_database.main) != 0:
        return 1
    FINDINGS.unlink(missing_ok=True)
    step("3. SQL analysis queries", run_sql.main)
    step("4. Chapter 1 - dollar vs rupee gold", ch1_decomposition.run)
    step("5. Chapter 2 - the Indian premium", ch2_premium.run)
    step("6. Chapter 3 - safe haven test", ch3_safe_haven.run)
    step("7. Chapter 4 - real yields", ch4_real_yields.run)
    step("8. Chapter 5 - machine learning", ch5_model.run)
    step("9. Power BI exports", export_powerbi.main)
    step("10. Excel calculator", build_excel.main)
    step("11. README + LinkedIn post", write_report.main)
    print("\nAll done. Open README.md to read the story; charts are in outputs/charts/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
