"""Run every query in sql/analysis_queries.sql and save each result to outputs/tables/sql_<name>.csv"""
from __future__ import annotations

import re

import pandas as pd

from common import ROOT, TABLES, connect


def parse_queries(text: str) -> dict[str, str]:
    blocks = re.split(r"^-- name:\s*", text, flags=re.M)[1:]
    out = {}
    for block in blocks:
        name, _, body = block.partition("\n")
        out[name.strip()] = body.strip().rstrip(";")
    return out


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    queries = parse_queries((ROOT / "sql" / "analysis_queries.sql").read_text())
    with connect() as con:
        for name, sql in queries.items():
            df = pd.read_sql(sql, con)
            df.to_csv(TABLES / f"sql_{name}.csv", index=False)
            print(f"  sql_{name}.csv  ({len(df)} rows)")


if __name__ == "__main__":
    main()
