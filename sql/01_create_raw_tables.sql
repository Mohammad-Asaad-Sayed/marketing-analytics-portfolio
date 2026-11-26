-- ============================================================================
-- Episode 2 - Source layer (SQL Server / T-SQL)
-- Creates the five raw tables that the cleaning queries in 02_source_cleaning.sql
-- operate on. The same schema is loaded into SQLite by python/build_database.py
-- from the CSV extracts in data/raw/.
-- ============================================================================

IF OBJECT_ID('dbo.geography', 'U') IS NOT NULL DROP TABLE dbo.geography;
IF OBJECT_ID('dbo.customers', 'U') IS NOT NULL DROP TABLE dbo.customers;
IF OBJECT_ID('dbo.products', 'U') IS NOT NULL DROP TABLE dbo.products;
IF OBJECT_ID('dbo.customer_journey', 'U') IS NOT NULL DROP TABLE dbo.customer_journey;
IF OBJECT_ID('dbo.customer_reviews', 'U') IS NOT NULL DROP TABLE dbo.customer_reviews;
IF OBJECT_ID('dbo.engagement_data', 'U') IS NOT NULL DROP TABLE dbo.engagement_data;
GO

CREATE TABLE dbo.geography (
    GeographyID INT PRIMARY KEY,
    Country     VARCHAR(100),
    City        VARCHAR(100)
);
GO

CREATE TABLE dbo.customers (
    CustomerID   INT PRIMARY KEY,
    CustomerName VARCHAR(200),
    Email        VARCHAR(200),
    Gender       VARCHAR(20),
    Age          INT,
    GeographyID  INT REFERENCES dbo.geography(GeographyID)
);
GO

CREATE TABLE dbo.products (
    ProductID   INT PRIMARY KEY,
    ProductName VARCHAR(200),
    Price       DECIMAL(10, 2),
    Category    VARCHAR(100)
);
GO

CREATE TABLE dbo.customer_journey (
    JourneyID  INT PRIMARY KEY,
    CustomerID INT,
    ProductID  INT,
    VisitDate  DATE,
    Stage      VARCHAR(50),
    Action     VARCHAR(50),
    Duration   DECIMAL(10, 2) NULL
);
GO

CREATE TABLE dbo.customer_reviews (
    ReviewID   INT PRIMARY KEY,
    CustomerID INT,
    ProductID  INT,
    ReviewDate DATE,
    Rating     INT,
    ReviewText NVARCHAR(MAX)
);
GO

CREATE TABLE dbo.engagement_data (
    EngagementID        INT PRIMARY KEY,
    ContentID           INT,
    CampaignID          INT,
    ProductID           INT,
    ContentType         VARCHAR(50),
    ViewsClicksCombined VARCHAR(50),
    Likes               INT,
    EngagementDate      DATE
);
GO
