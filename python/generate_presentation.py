"""Generate the executive presentation from the processed data.

Usage:
    python python/generate_presentation.py

The original portfolio deck is preserved unchanged in reference/; this script
recreates the same narrative with numbers regenerated from the current database.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches, Pt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import DB_PATH, PRESENTATION_DIR

ACCENT = RGBColor(0x1F, 0x4E, 0x79)


def add_title(slide, title: str, subtitle: str | None = None) -> None:
    box = slide.shapes.add_textbox(Inches(0.6), Inches(0.3), Inches(12), Inches(0.8))
    run = box.text_frame.paragraphs[0].add_run()
    run.text = title
    run.font.size = Pt(30)
    run.font.bold = True
    run.font.color.rgb = ACCENT
    if subtitle:
        p = box.text_frame.add_paragraph()
        r = p.add_run()
        r.text = subtitle
        r.font.size = Pt(14)


def add_bullets(slide, lines: list[str], left: float = 0.7, top: float = 1.4,
                width: float = 11.8, height: float = 5.5) -> None:
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    for i, line in enumerate(lines):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.text = line
        p.level = 0 if not line.startswith("  ") else 1
        p.font.size = Pt(16 if p.level == 0 else 13)
        p.space_after = Pt(10)


def add_chart(slide, chart_type, categories, series: dict[str, list], left, top, width, height):
    data = CategoryChartData()
    data.categories = categories
    for name, values in series.items():
        data.add_series(name, values)
    slide.shapes.add_chart(chart_type, Inches(left), Inches(top), Inches(width), Inches(height), data)


def main() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        journeys = pd.read_sql_query("SELECT * FROM fact_customer_journey", conn)
        eng = pd.read_sql_query("SELECT * FROM fact_engagement", conn)
        reviews = pd.read_sql_query("SELECT * FROM fact_customer_reviews_with_sentiment", conn)
        products = pd.read_sql_query("SELECT * FROM dim_products", conn)

    journeys["VisitDate"] = pd.to_datetime(journeys["VisitDate"])
    eng["EngagementDate"] = pd.to_datetime(eng["EngagementDate"])
    monthly = journeys.groupby(journeys["VisitDate"].dt.to_period("M")).agg(
        views=("Action", lambda s: (s == "View").sum()),
        purchases=("Action", lambda s: (s == "Purchase").sum()),
    )
    monthly["rate"] = monthly["purchases"] / monthly["views"].replace(0, pd.NA)
    best = monthly["rate"].idxmax()
    worst = monthly["rate"].idxmin()

    by_type = eng.groupby("ContentType")[["Views", "Clicks", "Likes"]].sum()
    rating_counts = reviews["Rating"].value_counts().sort_index()
    sentiment_counts = reviews["SentimentCategory"].value_counts()
    ctr = eng["Clicks"].sum() / eng["Views"].sum()

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # 1. Title
    s = prs.slides.add_slide(blank)
    box = s.shapes.add_textbox(Inches(1), Inches(2.4), Inches(11.3), Inches(2.5))
    p = box.text_frame.paragraphs[0]
    r = p.add_run(); r.text = "Marketing Analytics — Executive Summary"; r.font.size = Pt(38); r.font.bold = True; r.font.color.rgb = ACCENT
    p = box.text_frame.add_paragraph()
    r = p.add_run(); r.text = "ShopEasy | Conversion, engagement and customer feedback"; r.font.size = Pt(20)

    # 2. Overview
    s = prs.slides.add_slide(blank)
    add_title(s, "Overview")
    add_bullets(s, [
        f"Conversion rate: {monthly['purchases'].sum() / max(monthly['views'].sum(), 1):.1%} of journeys that started with a view ended in a purchase.",
        f"Customer engagement: {eng['Views'].sum():,} views, {eng['Clicks'].sum():,} clicks and {eng['Likes'].sum():,} likes across {eng['CampaignID'].nunique()} campaigns.",
        f"Click-through rate: {ctr:.2%} — engaged users are interacting effectively.",
        f"Customer feedback: average rating {reviews['Rating'].mean():.1f} from {len(reviews):,} reviews (target: 4.0).",
        "Marketing spend is rising while engagement and conversion had softened; the data points to specific, fixable drop-offs.",
    ])

    # 3. Conversion
    s = prs.slides.add_slide(blank)
    add_title(s, "Decreased Conversion Rates")
    add_chart(s, XL_CHART_TYPE.LINE, [str(m) for m in monthly.index],
              {"Conversion rate": [round(float(v), 4) for v in monthly["rate"]]}, 0.6, 1.3, 8.2, 5.4)
    add_bullets(s, [
        f"Highest month: {best} at {monthly.loc[best, 'rate']:.1%}.",
        f"Lowest month: {worst} at {monthly.loc[worst, 'rate']:.1%}.",
        "Focus interventions on the funnel stages where views fail to become purchases.",
    ], left=9.0, top=1.6, width=3.7)

    # 4. Engagement
    s = prs.slides.add_slide(blank)
    add_title(s, "Reduced Customer Engagement")
    add_chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, list(by_type.index),
              {"Views": by_type["Views"].tolist(), "Clicks": by_type["Clicks"].tolist()},
              0.6, 1.3, 8.0, 5.4)
    add_bullets(s, [
        f"{by_type['Views'].idxmax()} content drives the most views.",
        f"Clicks are {ctr:.2%} of views; likes are comparatively low.",
        "Experiment with interactive formats and stronger calls to action.",
    ], left=8.9, top=1.6, width=3.8)

    # 5. Feedback
    s = prs.slides.add_slide(blank)
    add_title(s, "Customer Feedback Analysis")
    add_chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, [str(i) for i in rating_counts.index],
              {"Reviews": rating_counts.tolist()}, 0.6, 1.3, 6.0, 5.2)
    add_chart(s, XL_CHART_TYPE.BAR_CLUSTERED, list(sentiment_counts.index),
              {"Reviews": sentiment_counts.tolist()}, 6.8, 1.3, 6.0, 5.2)

    # 6. Actions
    s = prs.slides.add_slide(blank)
    add_title(s, "Goals & Recommended Actions")
    top_products = products.nlargest(3, "Price")["ProductName"].tolist()
    add_bullets(s, [
        "Increase conversion rates",
        f"  Concentrate spend on proven products and seasonal peaks; review the lowest-converting months and funnel stage.",
        "Enhance customer engagement",
        "  Test interactive video and user-generated content; optimise calls to action in historically weak months.",
        "Improve customer feedback scores",
        "  Close the loop on mixed and negative reviews; follow up with dissatisfied customers to lift the average toward 4.0.",
        "Next steps",
        f"  Re-run the pipeline monthly, refresh the Power BI model, and track the KPIs in the dashboard. Monitor high-value products such as {', '.join(top_products)}.",
    ])

    PRESENTATION_DIR.mkdir(parents=True, exist_ok=True)
    out = PRESENTATION_DIR / "Marketing Analytics - Executive Summary.pptx"
    prs.save(out)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
