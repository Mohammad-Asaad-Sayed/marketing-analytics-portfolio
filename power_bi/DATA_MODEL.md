# Power BI data model

The original report is `Episode 4 - Dashboard.pbix`. It uses a star schema with
six tables (including a calculated Calendar). Relationships and measures below
were extracted from the file and are reproduced for a clean rebuild.

## Tables and columns

| Table | Columns |
|---|---|
| `Calendar` | Date, DateAsInteger, Year, Monthnumber, YearMonthnumber, YearMonthShort, MonthNameShort, MonthNameLong, DayOfWeekNumber, DayOfWeek, DayOfWeekShort, Quarter, YearQuarter |
| `dim_customers` | CustomerID, CustomerName, Email, Gender, Age, Country, City |
| `dim_products` | ProductID, ProductName, Price, PriceCategory |
| `fact_customer_journey` | JourneyID, CustomerID, ProductID, VisitDate, Stage, Action, Duration, row_num |
| `fact_customer_reviews_with_sentiment` | ReviewID, CustomerID, ProductID, ReviewDate, Rating, ReviewText, SentimentScore, SentimentCategory, SentimentBucket |
| `fact_engagement` | EngagementID, ContentID, ContentType, Views, Clicks, Likes, EngagementDate, CampaignID, ProductID |

## Relationships (all M:1, single cross-filter, active)

| From | Column | To | Column |
|---|---|---|---|
| fact_customer_journey | CustomerID | dim_customers | CustomerID |
| fact_customer_journey | ProductID | dim_products | ProductID |
| fact_engagement | ProductID | dim_products | ProductID |
| fact_customer_reviews_with_sentiment | CustomerID | dim_customers | CustomerID |
| fact_customer_reviews_with_sentiment | ProductID | dim_products | ProductID |

`Calendar` is not related to any fact in the original file; date filtering is
done directly on the fact date columns.

## DAX

- `Calendar DAX Script.txt` — the calculated table definition (2023-01-01 to
  2025-12-31 with year, month, quarter and weekday columns).
- `measures.dax` — the nine measures from the hidden `_Calculations` table.

## Refreshing from the rebuilt pipeline

1. Run `make all` (or `python python/export_powerbi.py` after the database and
   enrichment steps).
2. In Power BI Desktop, point the source queries to the CSV files in
   `data/processed/powerbi/` (or connect to `data/processed/marketing_analytics.sqlite`).
3. Replace the Calendar calculated table with the `Calendar.csv` export if you
   want the Python-generated version, then refresh.

The report pages are **Overview**, **Conversion Details**, **Social Media
Details** and **Customer Review Details**; the HTML dashboard mirrors them.
