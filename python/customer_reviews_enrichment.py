"""Episode 3 - enrich customer reviews with VADER sentiment scores.

The script can read reviews from the local SQLite database (default), a CSV
extract, or a live SQL Server database. The bundled VADER lexicon makes the
default path fully offline and reproducible; it reproduces the original
portfolio CSV exactly.

Usage:
    python python/customer_reviews_enrichment.py
    python python/customer_reviews_enrichment.py --source csv --validate
    python python/customer_reviews_enrichment.py --source sqlserver
"""
from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import DB_PATH, PROCESSED_DIR, RAW_DIR, REFERENCE_REVIEWS, VADER_LEXICON

REVIEW_COLUMNS = ["ReviewID", "CustomerID", "ProductID", "ReviewDate", "Rating", "ReviewText"]
OUTPUT_COLUMNS = REVIEW_COLUMNS + ["SentimentScore", "SentimentCategory", "SentimentBucket"]


def _make_analyzer():
    """Prefer the bundled lexicon; fall back to NLTK's downloaded lexicon."""
    try:
        from nltk.sentiment.vader import SentimentIntensityAnalyzer, VaderConstants

        class BundledVader(SentimentIntensityAnalyzer):
            def __init__(self, path: Path):
                self.lexicon_file = path.read_text(encoding="utf-8")
                self.lexicon = self.make_lex_dict()
                self.constants = VaderConstants()

        if VADER_LEXICON.exists():
            return BundledVader(VADER_LEXICON)
        return SentimentIntensityAnalyzer()
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise RuntimeError("nltk is required: pip install -r requirements.txt") from exc


def fetch_from_sqlite(db_path: Path = DB_PATH) -> pd.DataFrame:
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql_query(
            "SELECT ReviewID, CustomerID, ProductID, ReviewDate, Rating, ReviewText "
            "FROM fact_customer_reviews ORDER BY ReviewID",
            conn,
        )


def fetch_from_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, usecols=lambda c: c in REVIEW_COLUMNS)


def fetch_from_sqlserver() -> pd.DataFrame:
    """Read the original source table using pyodbc (optional dependency)."""
    try:
        import pyodbc
    except ImportError as exc:
        raise RuntimeError(
            "pyodbc is required for --source sqlserver "
            "(on Linux also install unixODBC: libodbc.so.2)"
        ) from exc

    driver = os.getenv("SQLSERVER_DRIVER", "ODBC Driver 17 for SQL Server")
    server = os.getenv("SQLSERVER_HOST", "localhost\\SQLEXPRESS")
    database = os.getenv("SQLSERVER_DATABASE", "PortfolioProject_MarketingAnalytics")
    user = os.getenv("SQLSERVER_USER")
    password = os.getenv("SQLSERVER_PASSWORD")
    auth = (
        f"UID={user};PWD={password};" if user and password else "Trusted_Connection=yes;"
    )
    conn_str = f"Driver={{{driver}}};Server={server};Database={database};{auth}"
    query = (
        "SELECT ReviewID, CustomerID, ProductID, ReviewDate, Rating, ReviewText "
        "FROM fact_customer_reviews"
    )
    with pyodbc.connect(conn_str) as conn:
        return pd.read_sql(query, conn)


def calculate_sentiment(review: object, analyzer=None) -> float:
    """VADER compound score in [-1, 1]."""
    analyzer = analyzer or _make_analyzer()
    text = "" if pd.isna(review) else str(review)
    return round(analyzer.polarity_scores(text)["compound"], 4)


def categorize_sentiment(score: float, rating: int) -> str:
    """Combine text sentiment with the star rating into five categories."""
    if score > 0.05:
        if rating >= 4:
            return "Positive"
        if rating == 3:
            return "Mixed Positive"
        return "Mixed Negative"
    if score < -0.05:
        if rating <= 2:
            return "Negative"
        if rating == 3:
            return "Mixed Negative"
        return "Mixed Positive"
    if rating >= 4:
        return "Positive"
    if rating <= 2:
        return "Negative"
    return "Neutral"


def sentiment_bucket(score: float) -> str:
    if score >= 0.5:
        return "0.5 to 1.0"
    if score >= 0.0:
        return "0.0 to 0.49"
    if score >= -0.5:
        return "-0.49 to 0.0"
    return "-1.0 to -0.5"


def enrich(df: pd.DataFrame) -> pd.DataFrame:
    analyzer = _make_analyzer()
    result = df[REVIEW_COLUMNS].copy()
    result["SentimentScore"] = result["ReviewText"].apply(
        lambda text: calculate_sentiment(text, analyzer)
    )
    result["SentimentCategory"] = result.apply(
        lambda row: categorize_sentiment(row["SentimentScore"], int(row["Rating"])), axis=1
    )
    result["SentimentBucket"] = result["SentimentScore"].apply(sentiment_bucket)
    return result[OUTPUT_COLUMNS]


def validate(result: pd.DataFrame) -> None:
    if not REFERENCE_REVIEWS.exists():
        print("Validation skipped: original reference CSV not found")
        return
    expected = pd.read_csv(REFERENCE_REVIEWS)
    expected = expected[OUTPUT_COLUMNS]
    actual = result[OUTPUT_COLUMNS]
    if len(actual) != len(expected):
        raise AssertionError(f"row count mismatch: {len(actual)} vs {len(expected)}")
    max_diff = (actual["SentimentScore"].astype(float) - expected["SentimentScore"].astype(float)).abs().max()
    for col in ["ReviewID", "Rating", "SentimentCategory", "SentimentBucket"]:
        if not actual[col].astype(str).equals(expected[col].astype(str)):
            raise AssertionError(f"mismatch in {col}")
    if max_diff > 1e-9:
        raise AssertionError(f"sentiment score mismatch: max diff {max_diff}")
    print(f"Validation passed: {len(actual)} rows match the original portfolio output exactly")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=["sqlite", "csv", "sqlserver"], default="sqlite")
    parser.add_argument("--input", type=Path, default=RAW_DIR / "customer_reviews.csv")
    parser.add_argument("--db", type=Path, default=DB_PATH)
    parser.add_argument("--output", type=Path, default=PROCESSED_DIR / "fact_customer_reviews_with_sentiment.csv")
    parser.add_argument("--validate", action="store_true", help="compare with the original reference output")
    args = parser.parse_args(argv)

    if args.source == "sqlite":
        reviews = fetch_from_sqlite(args.db)
    elif args.source == "csv":
        reviews = fetch_from_csv(args.input)
    else:
        reviews = fetch_from_sqlserver()

    result = enrich(reviews)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output, index=False)
    print(f"Enriched {len(result)} reviews -> {args.output}")
    print(result["SentimentCategory"].value_counts().to_string())

    with sqlite3.connect(args.db) as conn:
        result.to_sql("fact_customer_reviews_with_sentiment", conn, if_exists="replace", index=False)

    if args.validate:
        validate(result)


if __name__ == "__main__":
    main()
