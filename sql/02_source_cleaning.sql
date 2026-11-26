-- ============================================================================
-- Episode 2 - Source cleaning queries (verbatim from the original project, with
-- the four teaching examples consolidated into a single runnable file).
-- Each query demonstrates one data-quality issue found in the raw source data:
--   1. dim_customers        - join a dimension to enrich it with geography
--   2. dim_products         - CASE expression to derive a price category
--   3. fact_customer_journey- CTE + ROW_NUMBER to detect duplicates and
--                              AVG() OVER() to fill missing durations
--   4. fact_customer_reviews- REPLACE() to normalise whitespace
--   5. fact_engagement_data - string splitting, UPPER/REPLACE, FORMAT and a filter
-- ============================================================================

-- 1. Enrich customers with geography -----------------------------------------
SELECT
    c.CustomerID,
    c.CustomerName,
    c.Email,
    c.Gender,
    c.Age,
    g.Country,
    g.City
FROM dbo.customers AS c
LEFT JOIN dbo.geography AS g
    ON c.GeographyID = g.GeographyID;

-- 2. Categorise products by price --------------------------------------------
SELECT
    ProductID,
    ProductName,
    Price,
    CASE
        WHEN Price < 50 THEN 'Low'
        WHEN Price BETWEEN 50 AND 200 THEN 'Medium'
        ELSE 'High'
    END AS PriceCategory
FROM dbo.products;

-- 3a. Find duplicate customer journeys ---------------------------------------
WITH DuplicateRecords AS (
    SELECT
        JourneyID, CustomerID, ProductID, VisitDate, Stage, Action, Duration,
        ROW_NUMBER() OVER (
            PARTITION BY CustomerID, ProductID, VisitDate, Stage, Action
            ORDER BY JourneyID
        ) AS row_num
    FROM dbo.customer_journey
)
SELECT *
FROM DuplicateRecords
WHERE row_num > 1
ORDER BY JourneyID;

-- 3b. Standardise stage, fill missing durations, drop duplicates -------------
SELECT
    JourneyID,
    CustomerID,
    ProductID,
    VisitDate,
    Stage,
    Action,
    COALESCE(Duration, avg_duration) AS Duration
FROM (
    SELECT
        JourneyID,
        CustomerID,
        ProductID,
        VisitDate,
        UPPER(Stage) AS Stage,
        Action,
        Duration,
        AVG(Duration) OVER (PARTITION BY VisitDate) AS avg_duration,
        ROW_NUMBER() OVER (
            PARTITION BY CustomerID, ProductID, VisitDate, UPPER(Stage), Action
            ORDER BY JourneyID
        ) AS row_num
    FROM dbo.customer_journey
) AS subquery
WHERE row_num = 1;

-- 4. Normalise whitespace in review text -------------------------------------
SELECT
    ReviewID,
    CustomerID,
    ProductID,
    ReviewDate,
    Rating,
    REPLACE(ReviewText, '  ', ' ') AS ReviewText
FROM dbo.customer_reviews;

-- 5. Clean and normalise engagement data -------------------------------------
SELECT
    EngagementID,
    ContentID,
    CampaignID,
    ProductID,
    UPPER(REPLACE(ContentType, 'Socialmedia', 'Social Media')) AS ContentType,
    LEFT(ViewsClicksCombined, CHARINDEX('-', ViewsClicksCombined) - 1) AS Views,
    RIGHT(ViewsClicksCombined, LEN(ViewsClicksCombined) - CHARINDEX('-', ViewsClicksCombined)) AS Clicks,
    Likes,
    FORMAT(CONVERT(DATE, EngagementDate), 'dd.MM.yyyy') AS EngagementDate
FROM dbo.engagement_data
WHERE ContentType <> 'Newsletter';
