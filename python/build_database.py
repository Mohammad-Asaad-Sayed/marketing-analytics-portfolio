"""Build the local star-schema database from the raw CSV extracts.

Usage:
    python python/build_database.py

The script loads data/raw/*.csv into SQLite, applies the cleaning logic in
sql/sqlite/transformations.sql, generates the Calendar table from the same
DAX-equivalent rules used in the Power BI model, and exports every table to
data/processed/ as CSV.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import (CALENDAR_END, CALENDAR_START, DB_PATH, PROCESSED_DIR,
                    RAW_DIR, SQL_DIR)

RAW_TABLES = [
    "geography",
    "customers",
    "products",
    "customer_journey",
    "customer_reviews",
    "engagement_data",
]
PROCESSED_TABLES = [
    "dim_customers",
    "dim_products",
    "fact_customer_journey",
    "fact_customer_reviews",
    "fact_engagement",
]


def build_calendar() -> pd.DataFrame:
    """Equivalent of the Calendar DAX expression in power_bi/."""
    dates = pd.date_range(CALENDAR_START, CALENDAR_END, freq="D")
    cal = pd.DataFrame({"Date": dates})
    cal["DateAsInteger"] = cal["Date"].dt.strftime("%Y%m%d")
    cal["Year"] = cal["Date"].dt.year
    cal["Monthnumber"] = cal["Date"].dt.strftime("%m")
    cal["YearMonthnumber"] = cal["Date"].dt.strftime("%Y/%m")
    cal["YearMonthShort"] = cal["Date"].dt.strftime("%Y/%b")
    cal["MonthNameShort"] = cal["Date"].dt.strftime("%b")
    cal["MonthNameLong"] = cal["Date"].dt.strftime("%B")
    # DAX WEEKDAY() defaults to return_type 1: Sunday = 1, Monday = 2, ...
    cal["DayOfWeekNumber"] = (cal["Date"].dt.day_of_week + 1) % 7 + 1
    cal["DayOfWeek"] = cal["Date"].dt.strftime("%A")
    cal["DayOfWeekShort"] = cal["Date"].dt.strftime("%a")
    cal["Quarter"] = "Q" + cal["Date"].dt.quarter.astype(str)
    cal["YearQuarter"] = cal["Date"].dt.strftime("%Y") + "/Q" + cal["Date"].dt.quarter.astype(str)
    cal["Date"] = cal["Date"].dt.strftime("%Y-%m-%d")
    return cal


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    (PROCESSED_DIR / "powerbi").mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        for table in RAW_TABLES:
            df = pd.read_csv(RAW_DIR / f"{table}.csv")
            df.to_sql(table, conn, if_exists="replace", index=False)
            print(f"loaded  {table:20} {len(df):>5} rows")

        sql = (SQL_DIR / "sqlite" / "transformations.sql").read_text(encoding="utf-8")
        conn.executescript(sql)

        build_calendar().to_sql("Calendar", conn, if_exists="replace", index=False)

        for table in PROCESSED_TABLES + ["Calendar"]:
            df = pd.read_sql_query(f'SELECT * FROM "{table}"', conn)
            df.to_csv(PROCESSED_DIR / f"{table}.csv", index=False)
            print(f"created {table:20} {len(df):>5} rows")

        print(f"\nDatabase ready: {DB_PATH}")


if __name__ == "__main__":
    main()
