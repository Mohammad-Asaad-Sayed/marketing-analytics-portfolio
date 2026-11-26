"""Shared paths and constants for the Marketing Analytics pipeline."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
POWERBI_DIR = PROCESSED_DIR / "powerbi"
DB_PATH = PROCESSED_DIR / "marketing_analytics.sqlite"
SQL_DIR = ROOT / "sql"

REFERENCE_REVIEWS = ROOT / "reference" / "Episode 3 - fact_customer_reviews_enrich.csv"
REFERENCE_DECK = ROOT / "reference" / "Episode 5 - Presentation Example.pptx"
VADER_LEXICON = Path(__file__).resolve().parent / "vendor" / "vader_lexicon.txt"

DASHBOARD_DIR = ROOT / "dashboard"
DASHBOARD_DATA = DASHBOARD_DIR / "data.js"
PRESENTATION_DIR = ROOT / "presentation"

CALENDAR_START = "2023-01-01"
CALENDAR_END = "2025-12-31"

MODEL_TABLES = [
    "Calendar",
    "dim_customers",
    "dim_products",
    "fact_customer_journey",
    "fact_customer_reviews_with_sentiment",
    "fact_engagement",
]
