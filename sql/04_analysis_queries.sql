-- ============================================================================
-- KPI queries used by the dashboard and the executive presentation.
-- Conversion rate = journeys ending in Purchase / journeys starting with View.
-- ============================================================================

-- Overall KPIs ----------------------------------------------------------------
SELECT
    (SELECT COUNT(*) FROM fact_customer_journey) AS Journeys,
    (SELECT COUNT(*) FROM fact_customer_reviews) AS Reviews,
    (SELECT COUNT(DISTINCT CampaignID) FROM fact_engagement) AS Campaigns,
    (SELECT COUNT(*) FROM fact_engagement) AS Engagements,
    SUM(Views) AS Views,
    SUM(Clicks) AS Clicks,
    SUM(Likes) AS Likes,
    CAST(SUM(Clicks) AS FLOAT) / NULLIF(SUM(Views), 0) AS ClickThroughRate,
    (SELECT AVG(Rating * 1.0) FROM fact_customer_reviews) AS AverageRating
FROM fact_engagement;

-- Monthly conversion rate -----------------------------------------------------
SELECT
    FORMAT(VisitDate, 'yyyy-MM') AS Month,
    SUM(CASE WHEN Action = 'View' THEN 1 ELSE 0 END) AS Views,
    SUM(CASE WHEN Action = 'Purchase' THEN 1 ELSE 0 END) AS Purchases,
    CAST(SUM(CASE WHEN Action = 'Purchase' THEN 1 ELSE 0 END) AS FLOAT)
        / NULLIF(SUM(CASE WHEN Action = 'View' THEN 1 ELSE 0 END), 0) AS ConversionRate
FROM fact_customer_journey
GROUP BY FORMAT(VisitDate, 'yyyy-MM')
ORDER BY Month;

-- Conversion funnel -----------------------------------------------------------
SELECT Stage, Action, COUNT(*) AS Events
FROM fact_customer_journey
GROUP BY Stage, Action
ORDER BY Events DESC;

-- Engagement by content type --------------------------------------------------
SELECT ContentType, SUM(Views) AS Views, SUM(Clicks) AS Clicks, SUM(Likes) AS Likes
FROM fact_engagement
GROUP BY ContentType
ORDER BY Views DESC;

-- Customer feedback -----------------------------------------------------------
SELECT Rating, COUNT(*) AS Reviews
FROM fact_customer_reviews
GROUP BY Rating
ORDER BY Rating;

SELECT SentimentCategory, COUNT(*) AS Reviews, AVG(SentimentScore) AS AvgScore
FROM fact_customer_reviews_with_sentiment
GROUP BY SentimentCategory
ORDER BY Reviews DESC;

-- Weakest products (average rating) -------------------------------------------
SELECT p.ProductName, AVG(r.Rating * 1.0) AS AverageRating, COUNT(*) AS Reviews
FROM fact_customer_reviews r
JOIN dim_products p ON r.ProductID = p.ProductID
GROUP BY p.ProductName
HAVING COUNT(*) >= 10
ORDER BY AverageRating ASC;
