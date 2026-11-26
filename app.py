"""Streamlit frontend for the Marketing Analytics portfolio project.

Run locally:
    streamlit run app.py

The app builds the SQLite database from data/raw/ on first run if needed, so it
also works on Streamlit Cloud where generated files are not committed.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "python"))

import build_database  # noqa: E402
import customer_reviews_enrichment  # noqa: E402
from config import DB_PATH, MODEL_TABLES, PROCESSED_DIR  # noqa: E402

st.set_page_config(page_title="Marketing Analytics", page_icon="📊", layout="wide")
st.title("Marketing Analytics | ShopEasy")
st.caption("Conversion, campaign engagement and customer feedback (2023–2025) — SQL → Python → Power BI → Streamlit")


@st.cache_resource(show_spinner="Preparing the local database…")
def ensure_database() -> str:
    """Build the warehouse/enrichment outputs when they are not present."""
    if not DB_PATH.exists() or not (PROCESSED_DIR / "fact_customer_reviews_with_sentiment.csv").exists():
        build_database.main()
        customer_reviews_enrichment.main()
    return str(DB_PATH)


@st.cache_data(show_spinner=False)
def load_tables(db: str) -> dict[str, pd.DataFrame]:
    with sqlite3.connect(db) as conn:
        return {
            name: pd.read_sql_query(f'SELECT * FROM "{name}"', conn)
            for name in MODEL_TABLES
        }


def apply_filters(tables: dict[str, pd.DataFrame], year: str, product: str, content_type: str):
    j = tables["fact_customer_journey"].copy()
    e = tables["fact_engagement"].copy()
    v = tables["fact_customer_reviews_with_sentiment"].copy()
    j["VisitDate"] = pd.to_datetime(j["VisitDate"])
    e["EngagementDate"] = pd.to_datetime(e["EngagementDate"])
    v["ReviewDate"] = pd.to_datetime(v["ReviewDate"])

    if year != "All":
        j = j[j["VisitDate"].dt.year == year]
        e = e[e["EngagementDate"].dt.year == year]
        v = v[v["ReviewDate"].dt.year == year]
    if product not in (None, "All"):
        product_id = int(product)
        j = j[j["ProductID"] == product_id]
        e = e[e["ProductID"] == product_id]
        v = v[v["ProductID"] == product_id]
    if content_type != "All":
        e = e[e["ContentType"] == content_type]
    return j, e, v


def summarize(j: pd.DataFrame, e: pd.DataFrame, v: pd.DataFrame) -> dict:
    views = int((j["Action"] == "View").sum())
    purchases = int((j["Action"] == "Purchase").sum())
    total_views = int(e["Views"].sum())
    total_clicks = int(e["Clicks"].sum())
    return {
        "views": views,
        "purchases": purchases,
        "journeys": len(j),
        "conversion": purchases / views if views else 0.0,
        "total_views": total_views,
        "total_clicks": total_clicks,
        "likes": int(e["Likes"].sum()),
        "ctr": total_clicks / total_views if total_views else 0.0,
        "engagements": len(e),
        "reviews": len(v),
        "rating": float(v["Rating"].mean()) if len(v) else 0.0,
        "positive": int((v["SentimentCategory"] == "Positive").sum()),
    }


def style(fig: go.Figure, height: int = 330, lines: bool = False) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(t=20, r=15, b=45, l=55),
        legend=dict(orientation="h", y=-0.16),
        hovermode="x unified" if lines else None,
    )
    return fig


def show(fig: go.Figure) -> None:
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def line_chart(x, series: dict[str, list], title: str, ytitle: str = "", pct_axis: bool = False) -> go.Figure:
    fig = go.Figure()
    for name, y in series.items():
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines+markers", name=name))
    fig.update_layout(title=title, yaxis_title=ytitle)
    if pct_axis:
        fig.update_yaxes(tickformat=".0%")
    return style(fig, lines=True)


def bar_chart(x, y, title: str, horizontal: bool = False, pct_axis: bool = False) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Bar(x=y if horizontal else x, y=x if horizontal else y,
                         orientation="h" if horizontal else "v",
                         text=y, textposition="outside", name="Events"))
    fig.update_layout(title=title)
    if pct_axis:
        fig.update_yaxes(tickformat=".0%")
    return style(fig)


def monthly_conversion(j: pd.DataFrame) -> tuple[list[str], list[float], pd.DataFrame]:
    grouped = j.groupby(j["VisitDate"].dt.to_period("M"))["Action"].agg(
        views=lambda s: int((s == "View").sum()),
        purchases=lambda s: int((s == "Purchase").sum()),
    ).reset_index()
    grouped["Month"] = grouped["VisitDate"].astype(str)
    grouped["rate"] = grouped["purchases"] / grouped["views"].replace(0, pd.NA)
    return grouped["Month"].tolist(), grouped["rate"].astype(float).fillna(0).tolist(), grouped


def monthly_engagement(e: pd.DataFrame) -> tuple[list[str], pd.DataFrame]:
    m = e.groupby(e["EngagementDate"].dt.to_period("M"))[["Views", "Clicks", "Likes"]].sum().reset_index()
    m["Month"] = m["EngagementDate"].astype(str)
    return m["Month"].tolist(), m


def monthly_rating(v: pd.DataFrame) -> tuple[list[str], list[float]]:
    m = v.groupby(v["ReviewDate"].dt.to_period("M"))["Rating"].agg(["mean", "count"]).reset_index()
    m["Month"] = m["ReviewDate"].astype(str)
    return m["Month"].tolist(), m["mean"].astype(float).tolist()


def overview(j, e, v, s) -> None:
    if j.empty or e.empty or v.empty:
        st.info("No data for the selected filters. Try 'All' for year or product.")
        return
    c1, c2 = st.columns([2, 1])
    with c1:
        months, rates, _ = monthly_conversion(j)
        show(line_chart(months, {"Conversion rate": rates}, "Monthly conversion rate", pct_axis=True))
    with c2:
        actions = j["Action"].value_counts()
        show(bar_chart(actions.index.tolist(), actions.values.tolist(), "Customer journey funnel", horizontal=True))
    c3, c4 = st.columns(2)
    with c3:
        months, m = monthly_engagement(e)
        show(line_chart(months, {"Views": m["Views"].tolist(), "Clicks": m["Clicks"].tolist()},
                        "Campaign views and clicks"))
    with c4:
        sent = v["SentimentCategory"].value_counts()
        show(bar_chart(sent.index.tolist(), sent.values.tolist(), "Sentiment distribution"))


def conversion(j, products, s) -> None:
    if j.empty:
        st.info("No journeys for the selected filters.")
        return
    months, rates, monthly = monthly_conversion(j)
    c1, c2 = st.columns([2, 1])
    with c1:
        show(line_chart(months, {"Conversion rate": rates}, "Monthly conversion rate", pct_axis=True))
    with c2:
        actions = j["Action"].value_counts()
        show(bar_chart(actions.index.tolist(), actions.values.tolist(), "Funnel by action", horizontal=True))

    by_product = j.groupby("ProductID")["Action"].agg(
        views=lambda s: int((s == "View").sum()),
        purchases=lambda s: int((s == "Purchase").sum()),
    ).reset_index()
    by_product = by_product[by_product["views"] >= 20].copy()
    by_product["rate"] = by_product["purchases"] / by_product["views"]
    by_product = by_product.sort_values("rate", ascending=False)
    names = products.set_index("ProductID")["ProductName"]
    labels = [names.get(pid, f"Product {pid}") for pid in by_product["ProductID"]]
    show(bar_chart(labels, by_product["rate"].round(4).tolist(),
                   "Conversion rate by product (≥ 20 view events)", pct_axis=True))

    with st.expander("Monthly conversion detail"):
        st.dataframe(monthly[["Month", "views", "purchases", "rate"]].rename(
            columns={"views": "Views", "purchases": "Purchases", "rate": "Conversion rate"}), hide_index=True)


def engagement(e, s) -> None:
    if e.empty:
        st.info("No engagements for the selected filters.")
        return
    months, m = monthly_engagement(e)
    show(line_chart(months, {"Views": m["Views"].tolist(), "Clicks": m["Clicks"].tolist(),
                             "Likes": m["Likes"].tolist()}, "Views, clicks and likes over time"))
    by_type = e.groupby("ContentType")[["Views", "Clicks", "Likes"]].sum().reset_index()
    by_type["CTR"] = by_type["Clicks"] / by_type["Views"]
    c1, c2 = st.columns(2)
    with c1:
        show(bar_chart(by_type["ContentType"].tolist(), by_type["Views"].tolist(), "Views by content type"))
    with c2:
        show(bar_chart(by_type["ContentType"].tolist(), by_type["CTR"].round(4).tolist(),
                       "Click-through rate by content type", pct_axis=True))
    with st.expander("Content type summary"):
        st.dataframe(by_type, hide_index=True)


def reviews(v, products, s) -> None:
    if v.empty:
        st.info("No reviews for the selected filters.")
        return
    months, ratings = monthly_rating(v)
    c1, c2 = st.columns([2, 1])
    with c1:
        fig = line_chart(months, {"Average rating": ratings}, "Average rating by month")
        fig.update_yaxes(range=[1, 5], dtick=1)
        show(fig)
    with c2:
        dist = v["Rating"].value_counts().sort_index()
        show(bar_chart([str(x) for x in dist.index], dist.values.tolist(), "Rating distribution"))

    c3, c4 = st.columns(2)
    with c3:
        sent = v["SentimentCategory"].value_counts()
        show(bar_chart(sent.index.tolist(), sent.values.tolist(), "Sentiment categories"))
    with c4:
        fig = go.Figure(go.Scatter(x=v["SentimentScore"], y=v["Rating"], mode="markers",
                                   marker=dict(size=5, opacity=0.45), name="Reviews"))
        fig.update_layout(title="Sentiment score vs rating", xaxis_title="VADER compound score",
                          yaxis_title="Rating", yaxis=dict(dtick=1))
        show(style(fig))

    names = products.set_index("ProductID")["ProductName"]
    table = v[["ReviewDate", "ProductID", "Rating", "SentimentCategory", "ReviewText"]].copy()
    table["ProductID"] = table["ProductID"].map(names).fillna(table["ProductID"])
    table["ReviewDate"] = table["ReviewDate"].dt.strftime("%Y-%m-%d")
    table = table.rename(columns={"ReviewDate": "Date", "ProductID": "Product",
                                  "SentimentCategory": "Sentiment", "ReviewText": "Review"})
    with st.expander(f"Review detail ({len(table)} rows)"):
        st.dataframe(table.head(300), hide_index=True, height=420)


def main() -> None:
    db = ensure_database()
    tables = load_tables(db)

    years = ["All"] + sorted({d.year for d in pd.to_datetime(tables["fact_customer_journey"]["VisitDate"])})
    product_names = tables["dim_products"].sort_values("ProductName")
    product_options = {"All": None}
    product_options.update({row["ProductName"]: str(row["ProductID"]) for _, row in product_names.iterrows()})
    content_types = ["All"] + sorted(tables["fact_engagement"]["ContentType"].unique().tolist())

    with st.sidebar:
        st.header("Filters")
        year = st.selectbox("Year", years)
        product_label = st.selectbox("Product", list(product_options))
        content_type = st.selectbox("Content type", content_types)
        st.divider()
        page = st.radio("Report page", ["Overview", "Conversion Details",
                                        "Social Media Details", "Customer Review Details"])
        st.caption("Data is rebuilt from data/raw/ on first run. "
                   "Use `make all` locally to regenerate everything.")

    product = product_options[product_label]
    j, e, v = apply_filters(tables, year, product, content_type)
    s = summarize(j, e, v)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Conversion rate", f"{s['conversion']:.2%}",
              help=f"{s['purchases']:,} purchases / {s['views']:,} views", border=True)
    c2.metric("Campaign views", f"{s['total_views']:,}",
              help=f"{s['total_clicks']:,} clicks", border=True)
    c3.metric("Click-through rate", f"{s['ctr']:.2%}", border=True)
    c4.metric("Average rating", f"{s['rating']:.2f}",
              help=f"{s['reviews']:,} reviews (target 4.0)", border=True)
    st.write("")

    if page == "Overview":
        overview(j, e, v, s)
    elif page == "Conversion Details":
        conversion(j, tables["dim_products"], s)
    elif page == "Social Media Details":
        engagement(e, s)
    else:
        reviews(v, tables["dim_products"], s)


if __name__ == "__main__":
    main()
