"""Smoke and unit tests for the rebuilt Marketing Analytics pipeline."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import build_database  # noqa: E402
import customer_reviews_enrichment as enrich_mod  # noqa: E402
from config import DB_PATH, PROCESSED_DIR, RAW_DIR, REFERENCE_REVIEWS  # noqa: E402


@pytest.mark.parametrize("score,rating,expected", [
    (0.4, 5, "Positive"),
    (0.4, 3, "Mixed Positive"),
    (0.4, 1, "Mixed Negative"),
    (-0.4, 2, "Negative"),
    (-0.4, 3, "Mixed Negative"),
    (-0.4, 5, "Mixed Positive"),
    (0.0, 4, "Positive"),
    (0.0, 2, "Negative"),
    (0.0, 3, "Neutral"),
])
def test_categorize_sentiment(score, rating, expected):
    assert enrich_mod.categorize_sentiment(score, rating) == expected


@pytest.mark.parametrize("score,expected", [
    (0.7, "0.5 to 1.0"), (0.5, "0.5 to 1.0"), (0.2, "0.0 to 0.49"),
    (0.0, "0.0 to 0.49"), (-0.2, "-0.49 to 0.0"), (-0.5, "-0.49 to 0.0"),
    (-0.5001, "-1.0 to -0.5"),
])
def test_sentiment_bucket(score, expected):
    assert enrich_mod.sentiment_bucket(score) == expected


def test_bundled_lexicon_reproduces_reference_scores():
    raw = pd.read_csv(RAW_DIR / "customer_reviews.csv")
    result = enrich_mod.enrich(raw)
    expected = pd.read_csv(REFERENCE_REVIEWS)
    assert len(result) == len(expected) == 1363
    assert result["SentimentScore"].astype(float).round(4).equals(
        expected["SentimentScore"].astype(float).round(4)
    )
    assert result["SentimentCategory"].equals(expected["SentimentCategory"])
    assert result["SentimentBucket"].equals(expected["SentimentBucket"])


def test_build_database_creates_star_schema():
    build_database.main()
    assert DB_PATH.exists()
    for name in ["dim_customers", "dim_products", "fact_customer_journey",
                 "fact_customer_reviews", "fact_engagement", "Calendar"]:
        assert (PROCESSED_DIR / f"{name}.csv").exists(), name
    eng = pd.read_csv(PROCESSED_DIR / "fact_engagement.csv")
    assert not (eng["ContentType"].str.upper() == "NEWSLETTER").any()
    customers = pd.read_csv(PROCESSED_DIR / "dim_customers.csv")
    assert {"Country", "City"}.issubset(customers.columns)
    products = pd.read_csv(PROCESSED_DIR / "dim_products.csv")
    assert set(products["PriceCategory"]) == {"Low", "Medium", "High"}
