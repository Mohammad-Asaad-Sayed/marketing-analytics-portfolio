-- ============================================================================
-- Episode 2 - Materialise the star schema that the Power BI model consumes.
-- Run after the cleaning queries have been reviewed.
-- Grain:
--   dim_customers          1 row / customer
--   dim_products           1 row / product
--   fact_customer_journey  1 row / journey event (row_num marks duplicates)
--   fact_customer_reviews  1 row / review
--   fact_engagement        1 row / engagement event (Newsletter excluded)
-- ============================================================================

IF OBJECT_ID('dbo.dim_customers', 'U') IS NOT NULL DROP TABLE dbo.dim_customers;
IF OBJECT_ID('dbo.dim_products', 'U') IS NOT NULL DROP TABLE dbo.dim_products;
IF OBJECT_ID('dbo.fact_customer_journey', 'U') IS NOT NULL DROP TABLE dbo.fact_customer_journey;
IF OBJECT_ID('dbo.fact_customer_reviews', 'U') IS NOT NULL DROP TABLE dbo.fact_customer_reviews;
IF OBJECT_ID('dbo.fact_engagement', 'U') IS NOT NULL DROP TABLE dbo.fact_engagement;
GO

SELECT c.CustomerID, c.CustomerName, c.Email, c.Gender, c.Age, g.Country, g.City
INTO dbo.dim_customers
FROM dbo.customers c
LEFT JOIN dbo.geography g ON c.GeographyID = g.GeographyID;
GO

SELECT
    ProductID, ProductName, Price,
    CASE WHEN Price < 50 THEN 'Low'
         WHEN Price BETWEEN 50 AND 200 THEN 'Medium'
         ELSE 'High' END AS PriceCategory
INTO dbo.dim_products
FROM dbo.products;
GO

SELECT
    JourneyID, CustomerID, ProductID, CAST(VisitDate AS DATE) AS VisitDate,
    UPPER(Stage) AS Stage, Action,
    COALESCE(Duration, AVG(Duration) OVER (PARTITION BY VisitDate)) AS Duration,
    ROW_NUMBER() OVER (
        PARTITION BY CustomerID, ProductID, VisitDate, UPPER(Stage), Action
        ORDER BY JourneyID
    ) AS row_num
INTO dbo.fact_customer_journey
FROM dbo.customer_journey;
GO

-- ReviewText keeps the source spacing so that Episode 3 sentiment scores match
-- the original portfolio output exactly. The cleaned variant is exposed as a view.
SELECT ReviewID, CustomerID, ProductID, CAST(ReviewDate AS DATE) AS ReviewDate, Rating, ReviewText
INTO dbo.fact_customer_reviews
FROM dbo.customer_reviews;
GO

SELECT
    EngagementID, ContentID,
    UPPER(REPLACE(ContentType, 'Socialmedia', 'Social Media')) AS ContentType,
    CAST(LEFT(ViewsClicksCombined, CHARINDEX('-', ViewsClicksCombined) - 1) AS INT) AS Views,
    CAST(RIGHT(ViewsClicksCombined, LEN(ViewsClicksCombined) - CHARINDEX('-', ViewsClicksCombined)) AS INT) AS Clicks,
    Likes,
    CAST(EngagementDate AS DATE) AS EngagementDate,
    CampaignID, ProductID
INTO dbo.fact_engagement
FROM dbo.engagement_data
WHERE ContentType <> 'Newsletter';
GO

CREATE VIEW dbo.v_customer_reviews_clean AS
SELECT ReviewID, CustomerID, ProductID, ReviewDate, Rating,
       REPLACE(ReviewText, '  ', ' ') AS ReviewText
FROM dbo.fact_customer_reviews;
GO

CREATE VIEW dbo.v_customer_journey_deduped AS
SELECT JourneyID, CustomerID, ProductID, VisitDate, Stage, Action, Duration
FROM dbo.fact_customer_journey
WHERE row_num = 1;
GO
