-- SQLite port of sql/03_build_star_schema.sql, executed by python/build_database.py.
-- Window functions require SQLite >= 3.25.

DROP VIEW  IF EXISTS v_customer_reviews_clean;
DROP VIEW  IF EXISTS v_customer_journey_deduped;
DROP TABLE IF EXISTS dim_customers;
DROP TABLE IF EXISTS dim_products;
DROP TABLE IF EXISTS fact_customer_journey;
DROP TABLE IF EXISTS fact_customer_reviews;
DROP TABLE IF EXISTS fact_engagement;

-- 1. Customer dimension enriched with geography.
CREATE TABLE dim_customers AS
SELECT
    c.CustomerID,
    c.CustomerName,
    c.Email,
    c.Gender,
    c.Age,
    g.Country,
    g.City
FROM customers AS c
LEFT JOIN geography AS g ON c.GeographyID = g.GeographyID;

-- 2. Product dimension with a derived price category.
CREATE TABLE dim_products AS
SELECT
    ProductID,
    ProductName,
    Price,
    CASE
        WHEN Price < 50 THEN 'Low'
        WHEN Price BETWEEN 50 AND 200 THEN 'Medium'
        ELSE 'High'
    END AS PriceCategory
FROM products;

-- 3. Journey fact: standardised stage, imputed duration, duplicate flag.
CREATE TABLE fact_customer_journey AS
SELECT
    JourneyID,
    CustomerID,
    ProductID,
    date(VisitDate) AS VisitDate,
    UPPER(Stage) AS Stage,
    Action,
    COALESCE(Duration, AVG(Duration) OVER (PARTITION BY date(VisitDate))) AS Duration,
    ROW_NUMBER() OVER (
        PARTITION BY CustomerID, ProductID, date(VisitDate), UPPER(Stage), Action
        ORDER BY JourneyID
    ) AS row_num
FROM customer_journey;

CREATE VIEW v_customer_journey_deduped AS
SELECT JourneyID, CustomerID, ProductID, VisitDate, Stage, Action, Duration
FROM fact_customer_journey
WHERE row_num = 1;

-- 4. Review fact. Source spacing is preserved so Episode 3 reproduces the
--    original VADER scores; the tidied text is available through the view.
CREATE TABLE fact_customer_reviews AS
SELECT
    ReviewID,
    CustomerID,
    ProductID,
    date(ReviewDate) AS ReviewDate,
    Rating,
    ReviewText
FROM customer_reviews;

CREATE VIEW v_customer_reviews_clean AS
SELECT ReviewID, CustomerID, ProductID, ReviewDate, Rating,
       REPLACE(ReviewText, '  ', ' ') AS ReviewText
FROM fact_customer_reviews;

-- 5. Engagement fact: split the combined column, normalise content type,
--    exclude newsletters.
CREATE TABLE fact_engagement AS
SELECT
    EngagementID,
    ContentID,
    UPPER(REPLACE(ContentType, 'Socialmedia', 'Social Media')) AS ContentType,
    CAST(SUBSTR(ViewsClicksCombined, 1, INSTR(ViewsClicksCombined, '-') - 1) AS INTEGER) AS Views,
    CAST(SUBSTR(ViewsClicksCombined, INSTR(ViewsClicksCombined, '-') + 1) AS INTEGER) AS Clicks,
    Likes,
    date(EngagementDate) AS EngagementDate,
    CampaignID,
    ProductID
FROM engagement_data
WHERE ContentType <> 'Newsletter';

CREATE INDEX idx_journey_date ON fact_customer_journey(VisitDate);
CREATE INDEX idx_engagement_date ON fact_engagement(EngagementDate);
CREATE INDEX idx_reviews_date ON fact_customer_reviews(ReviewDate);
