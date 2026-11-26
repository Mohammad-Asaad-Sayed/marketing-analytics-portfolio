"""Prepare the interactive dashboard data bundle from the processed database.

Usage:
    python python/generate_dashboard_data.py

Writes dashboard/data.js (self-contained, works from file://) and
dashboard/data.json (for other consumers).
"""
from __future__ import annotations

import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import DASHBOARD_DATA, DB_PATH, MODEL_TABLES


def values(df: pd.DataFrame) -> list:
    """Convert a DataFrame to JSON-safe row arrays (NaN -> null)."""
    return json.loads(df.to_json(orient="values", date_format="iso"))


def main() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        tables = {
            name: pd.read_sql_query(f'SELECT * FROM "{name}"', conn)
            for name in MODEL_TABLES
            if name in {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        }

    reviews = tables["fact_customer_reviews_with_sentiment"]
    reviews["ReviewDate"] = pd.to_datetime(reviews["ReviewDate"])
    journeys = tables["fact_customer_journey"]
    journeys["VisitDate"] = pd.to_datetime(journeys["VisitDate"])
    eng = tables["fact_engagement"]
    eng["EngagementDate"] = pd.to_datetime(eng["EngagementDate"])
    products = tables["dim_products"].set_index("ProductID")["ProductName"].to_dict()

    views = int((journeys["Action"] == "View").sum())
    purchases = int((journeys["Action"] == "Purchase").sum())
    total_views = int(eng["Views"].sum())
    total_clicks = int(eng["Clicks"].sum())

    data = {
        "meta": {
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "row_counts": {name: len(df) for name, df in tables.items()},
        },
        "kpis": {
            "journeys": len(journeys),
            "reviews": len(reviews),
            "campaigns": int(eng["CampaignID"].nunique()),
            "engagements": len(eng),
            "views": total_views,
            "clicks": total_clicks,
            "likes": int(eng["Likes"].sum()),
            "ctr": round(total_clicks / total_views, 4) if total_views else 0,
            "avg_rating": round(float(reviews["Rating"].mean()), 2),
            "conversion_rate": round(purchases / views, 4) if views else 0,
        },
        "products": {str(k): v for k, v in products.items()},
        "years": sorted(set(journeys["VisitDate"].dt.year) | set(eng["EngagementDate"].dt.year)),
        "rows": {
            "journeys": values(journeys[["VisitDate", "ProductID", "Stage", "Action"]]),
            "engagement": values(eng[["EngagementDate", "ContentType", "Views", "Clicks", "Likes", "ProductID"]]),
            "reviews": values(reviews[["ReviewDate", "ProductID", "Rating", "SentimentScore", "SentimentCategory", "ReviewText"]]),
        },
    }

    DASHBOARD_DATA.parent.mkdir(parents=True, exist_ok=True)
    DASHBOARD_DATA.write_text(
        "window.DASHBOARD_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )
    json_path = DASHBOARD_DATA.with_suffix(".json")
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {DASHBOARD_DATA} ({DASHBOARD_DATA.stat().st_size / 1024:.0f} KB)")
    print(f"Wrote {json_path}")


if __name__ == "__main__":
    main()
