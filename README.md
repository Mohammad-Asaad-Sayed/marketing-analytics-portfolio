# Marketing Analytics Portfolio Project — End-to-End Rebuild

A complete, runnable implementation of the PBI + SQL + Python marketing analytics
portfolio project. It takes raw source extracts, builds a star schema, enriches
customer reviews with VADER sentiment, exports a Power BI data model, and serves
an interactive **Streamlit** frontend (plus a static HTML alternative and an
executive presentation).

**Business case (ShopEasy):** an online retailer is spending more on marketing
while customer engagement and conversion decline. The analysis answers three
questions — where the conversion funnel leaks, which content drives engagement,
and what customers say in their reviews.

## Project structure

```
.
├── data/
│   ├── raw/                  # source-system CSV extracts (reconstructed)
│   └── processed/            # generated: SQLite DB, clean tables, Power BI CSVs
├── sql/
│   ├── 01_create_raw_tables.sql
│   ├── 02_source_cleaning.sql       # the original Episode-2 cleaning queries
│   ├── 03_build_star_schema.sql
│   ├── 04_analysis_queries.sql      # KPI queries
│   └── sqlite/transformations.sql   # SQLite port executed by build_database.py
├── python/                   # the pipeline (see below)
├── power_bi/                 # original .pbix, DAX calendar, extracted measures, model docs
├── app.py                    # Streamlit frontend (primary UI)
├── dashboard/                # static HTML dashboard + offline Plotly (fallback)
├── presentation/             # generated executive deck + written summary
├── reference/                # all 13 original repository files, unchanged
├── tests/                    # pytest suite
├── requirements.txt          # full local dependencies
├── requirements_app.txt      # minimal dependencies for Streamlit Cloud
└── Makefile
```

## Quick start

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
make all            # database -> enrich -> export -> dashboard -> presentation -> validate
make test
make app            # starts Streamlit at http://localhost:8501
```

If you prefer to run steps individually:

```bash
python python/build_database.py
python python/customer_reviews_enrichment.py --validate
python python/export_powerbi.py
python python/generate_dashboard_data.py
python python/generate_presentation.py
python python/validate.py
```

Or run selected stages only: `python python/run_pipeline.py --only database enrich`.

## The five episodes

| Episode | Original artifact | Rebuilt here |
|---|---|---|
| 1 — Business case | `reference/Episode 1 - ...pptx` | Business context in this README and `presentation/executive_summary.md` |
| 2 — SQL cleaning | 5 T-SQL scripts + `.bak` database | `sql/*.sql` for SQL Server, `sql/sqlite/transformations.sql` for the local SQLite build |
| 3 — Python enrichment | `customer_reviews_enrichment.py` + enriched CSV | `python/customer_reviews_enrichment.py` with offline VADER, CSV/SQLite/SQL Server sources and validation |
| 4 — Power BI | `Dashboard.pbix` + Calendar DAX | `power_bi/` (original report, DAX measures, model docs) + `python/export_powerbi.py` for refresh |
| 5 — Presentation | `Presentation Example.pptx` | `python/generate_presentation.py` regenerates the narrative from current data |

### Detailed flow

1. **`build_database.py`** loads `data/raw/*.csv` into SQLite, applies
   `sql/sqlite/transformations.sql` (joins, `CASE`, `UPPER`, `REPLACE`,
   `ROW_NUMBER`, `AVG() OVER`, string splitting, Newsletter filter), builds the
   Calendar table with the same rules as the DAX script, and exports the clean
   tables to `data/processed/`.
2. **`customer_reviews_enrichment.py`** computes VADER compound scores, combines
   them with star ratings into five sentiment categories, and buckets the scores.
   The bundled lexicon (`python/vendor/vader_lexicon.txt`) makes this offline and
   reproduces the original 1,363-row CSV **exactly** (`--validate`).
3. **`export_powerbi.py`** writes the six model tables as CSV for a Power BI refresh.
4. **`app.py`** is the Streamlit frontend: sidebar filters (year, product,
   content type) drive four report pages of Plotly charts and KPI cards. It
   reads the processed SQLite tables and builds them from `data/raw/` on first
   run, so it works without a pre-existing pipeline output.
5. **`generate_dashboard_data.py`** writes `dashboard/data.js`, a self-contained
   bundle for the static HTML alternative (no server needed; Plotly is vendored).
6. **`generate_presentation.py`** creates the executive deck from live aggregates.
7. **`validate.py`** checks row counts, keys, cleaning rules and equality with the
   original reference output.

## Data model

Five source tables → two dimensions and three facts, joined on `CustomerID` and
`ProductID`, plus a Calendar table. See `power_bi/DATA_MODEL.md` for the full
schema, relationships and DAX measures.

| Table | Grain | Rows |
|---|---|---:|
| `dim_customers` | customer | 100 |
| `dim_products` | product | 20 |
| `fact_customer_journey` | journey event (`row_num` flags duplicates) | 4,011 |
| `fact_customer_reviews_with_sentiment` | review | 1,363 |
| `fact_engagement` | campaign engagement (Newsletter excluded) | 3,519 |
| `Calendar` | day, 2023-01-01 → 2025-12-31 | 1,096 |

## KPI definitions

- **Conversion rate** = journeys with `Action = 'Purchase'` ÷ journeys with
  `Action = 'View'` (matches the original DAX measure).
- **Click-through rate** = total clicks ÷ total views in `fact_engagement`.
- **Average rating** = mean star rating across all reviews (target: 4.0).
- **Sentiment category** = VADER compound score combined with the star rating:
  `Positive`, `Mixed Positive`, `Neutral`, `Mixed Negative`, `Negative`.
- **Sentiment bucket** = `0.5..1.0`, `0.0..0.49`, `-0.49..0.0`, `-1.0..-0.5`.

## Frontend

### Streamlit (primary)

```bash
make app      # or: python -m streamlit run app.py
```

The sidebar filters (year, product, content type) apply across four pages that
mirror the Power BI report: **Overview**, **Conversion Details**, **Social Media
Details** and **Customer Review Details**. KPI cards use `st.metric`; charts use
Plotly; tables are expandable via `st.expander`.

To deploy on **Streamlit Cloud**: push this folder to GitHub, then create a new
app at <https://share.streamlit.io> with main file `app.py` and requirements file
`requirements_app.txt`. The app rebuilds its SQLite database from the committed
`data/raw/` CSVs on first run, so generated files do not need to be committed.
Secrets are not required (the SQL Server source is optional).

### Static HTML (alternative)

Open `dashboard/index.html` directly in a browser. It uses the same four report
pages and filters, with all data and the Plotly library bundled locally, so it
works offline and can be hosted on GitHub Pages/Netlify. If you deploy it,
commit `dashboard/data.js` (it is gitignored locally because the pipeline
regenerates it).

## SQL Server / live source (optional)

The original pipeline read from a SQL Server database restored from
`reference/Episode 2 - PortfolioProject_MarketingAnalytics.bak`. To use that path:

1. Restore the `.bak` into SQL Server (database name
   `PortfolioProject_MarketingAnalytics`).
2. Run `sql/01_create_raw_tables.sql` and `sql/02_source_cleaning.sql` to review
   the cleaning steps, then `sql/03_build_star_schema.sql` to materialise the star
   schema and `sql/04_analysis_queries.sql` for KPI checks.
3. Configure `SQLSERVER_HOST`, `SQLSERVER_DATABASE`, `SQLSERVER_DRIVER`,
   `SQLSERVER_USER` and `SQLSERVER_PASSWORD` (omit user/password for Windows
   authentication) and run:
   `python python/customer_reviews_enrichment.py --source sqlserver`.
   On Linux this also requires unixODBC (`libodbc.so.2`).

The default SQLite path needs none of this.

## Tests

```bash
make test
```

Tests cover the sentiment rules, exact reproduction of the original scores, and
the database build/cleaning outputs.

## Provenance

`reference/` contains all 13 files from the original GitHub repository, byte for
byte, including the source `.bak`, the Power BI `.pbix`, the VADER-enriched CSV
and both presentations. The raw CSVs in `data/raw/` were reconstructed from the
original Power BI data model so that the pipeline can run without SQL Server;
the transformations reintroduce the data-quality issues the SQL episode was
written to fix (duplicate journeys, mixed-case stages, combined view/click
strings, newsletter rows, and geography split from customers).
