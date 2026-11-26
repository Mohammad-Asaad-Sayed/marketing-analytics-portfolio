"""Export the six model tables as CSV for refreshing the Power BI report.

Usage:
    python python/export_powerbi.py

Point the Power Query queries in power_bi/Episode 4 - Dashboard.pbix at these
files (or at the SQLite database) and refresh to rebuild the report from scratch.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import DB_PATH, MODEL_TABLES, POWERBI_DIR


def main() -> None:
    POWERBI_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        for table in MODEL_TABLES:
            df = pd.read_sql_query(f'SELECT * FROM "{table}"', conn)
            destination = POWERBI_DIR / f"{table}.csv"
            df.to_csv(destination, index=False)
            print(f"{table:40} {len(df):>5} rows -> {destination.name}")


if __name__ == "__main__":
    main()
