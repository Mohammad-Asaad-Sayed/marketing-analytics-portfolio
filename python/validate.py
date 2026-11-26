"""Consistency checks for the rebuilt pipeline.

Usage:
    python python/validate.py
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import DB_PATH, MODEL_TABLES, PROCESSED_DIR, REFERENCE_REVIEWS

EXPECTED_MIN_ROWS = {
    "dim_customers": 100,
    "dim_products": 20,
    "fact_customer_journey": 4000,
    "fact_customer_reviews": 1300,
    "fact_engagement": 3500,
    "fact_customer_reviews_with_sentiment": 1300,
    "Calendar": 1000,
}


def main() -> None:
    checks: list[str] = []
    with sqlite3.connect(DB_PATH) as conn:
        present = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')")}
        for table, minimum in EXPECTED_MIN_ROWS.items():
            assert table in present, f"missing table/view: {table}"
            count = conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            assert count >= minimum, f"{table}: only {count} rows (expected >= {minimum})"
            checks.append(f"{table:40} {count:>5} rows")

        newsletters = conn.execute(
            "SELECT COUNT(*) FROM fact_engagement WHERE UPPER(ContentType) = 'NEWSLETTER'"
        ).fetchone()[0]
        assert newsletters == 0, "newsletter rows were not filtered"
        checks.append("no newsletter rows in fact_engagement")

        categories = {r[0] for r in conn.execute("SELECT DISTINCT PriceCategory FROM dim_products")}
        assert categories == {"Low", "Medium", "High"}, categories
        checks.append("price categories are Low/Medium/High")

        stages = {r[0] for r in conn.execute("SELECT DISTINCT Stage FROM fact_customer_journey")}
        assert stages == stages and all(s == s.upper() for s in stages), stages
        checks.append("journey stages are upper-cased")

    enriched = pd.read_csv(PROCESSED_DIR / "fact_customer_reviews_with_sentiment.csv")
    if REFERENCE_REVIEWS.exists():
        original = pd.read_csv(REFERENCE_REVIEWS)
        assert enriched["SentimentScore"].astype(float).round(4).equals(
            original["SentimentScore"].astype(float).round(4)
        ), "sentiment scores differ from the original portfolio output"
        assert enriched["SentimentCategory"].equals(original["SentimentCategory"])
        checks.append("enriched reviews match the original reference CSV exactly")

    for table in MODEL_TABLES:
        path = PROCESSED_DIR / "powerbi" / f"{table}.csv"
        assert path.exists(), f"missing Power BI export: {path}"

    print("Validation OK")
    for line in checks:
        print("  - " + line)


if __name__ == "__main__":
    main()
