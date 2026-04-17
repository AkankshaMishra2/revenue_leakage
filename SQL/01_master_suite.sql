-- REVENUE LEAKAGE COMPREHENSIVE SQL QUERIES & DATA MARTS
-- STRUCTURED BY CATEGORY:
-- 1. SCHEMA SETUP & DATA MARTS
-- 2. DATA VALIDATION
-- 3. AGENT & ACCOUNT ANALYTICS
-- 4. PRODUCT & PRICING ANALYTICS
-- 5. PIPELINE VELOCITY ANALYTICS
-- 6. ADVANCED ANALYTICS (Ranking, Risk & Window Functions)

-- ==========================================
-- CATEGORY: SCHEMA SETUP & DATA MARTS (Queries 1-5)
-- ==========================================

-- Query 1: Create master_data_processed table structure
CREATE TABLE IF NOT EXISTS master_data_processed (
    opportunity_id VARCHAR(50) PRIMARY KEY,
    sales_agent VARCHAR(100),
    product VARCHAR(100),
    account VARCHAR(100),
    deal_stage VARCHAR(50),
    engage_date DATE,
    close_date DATE,
    close_value DECIMAL(15,2),
    sector VARCHAR(100),
    year_established INT,
    revenue INT,
    employees INT,
    office_location VARCHAR(100),
    subsidiary_of VARCHAR(100),
    series VARCHAR(50),
    sales_price DECIMAL(15,2),
    manager VARCHAR(100),
    regional_office VARCHAR(100),
    expected_revenue DECIMAL(15,2),
    revenue_leakage DECIMAL(15,2),
    discount_percentage DECIMAL(5,2),
    sales_cycle_duration INT,
    deal_delay DECIMAL(10,2)
);

-- Query 2: Create Monthly Leakage Data Mart View
CREATE OR REPLACE VIEW mart_monthly_leakage AS
SELECT 
    DATE_TRUNC('month', close_date) AS close_month,
    SUM(expected_revenue) AS total_expected_revenue,
    SUM(close_value) AS total_realized_revenue,
    SUM(revenue_leakage) AS total_leakage,
    AVG(discount_percentage) AS avg_discount_pct
FROM master_data_processed
WHERE deal_stage IN ('Won', 'Lost')
GROUP BY close_month;

-- Query 3: Create Delay Data Mart View
CREATE OR REPLACE VIEW mart_delay AS
SELECT 
    sales_agent,
    deal_stage,
    AVG(sales_cycle_duration) AS avg_cycle_duration,
    AVG(deal_delay) AS avg_deal_delay
FROM master_data_processed
WHERE sales_cycle_duration IS NOT NULL
GROUP BY sales_agent, deal_stage;

-- Query 4: Create Product Freight/Performance Mart View
CREATE OR REPLACE VIEW mart_product_performance AS
SELECT 
    product,
    series,
    COUNT(opportunity_id) AS total_deals,
    SUM(CASE WHEN deal_stage = 'Won' THEN 1 ELSE 0 END) AS won_deals,
    SUM(revenue_leakage) AS total_leakage,
    SUM(close_value) AS total_realized_revenue
FROM master_data_processed
GROUP BY product, series;

-- Query 5: Create Severity Classification View
CREATE OR REPLACE VIEW mart_deal_severity AS
SELECT 
    opportunity_id,
    sales_agent,
    product,
    revenue_leakage,
    deal_stage,
    CASE 
        WHEN revenue_leakage > 50000 THEN 'Critical'
        WHEN revenue_leakage > 10000 THEN 'High'
        WHEN revenue_leakage > 0 THEN 'Medium'
        ELSE 'Low'
    END AS severity_level
FROM master_data_processed
WHERE deal_stage IN ('Won', 'Lost') AND revenue_leakage > 0;

-- ==========================================
-- CATEGORY: DATA VALIDATION (Queries 6-10)
-- ==========================================

-- Query 6: Check for orphan records (missing core identifiers)
SELECT COUNT(*) AS missing_agent_or_product
FROM master_data_processed 
WHERE sales_agent IS NULL OR product IS NULL;

-- Query 7: Validate negative revenue leakage anomalies
SELECT opportunity_id, expected_revenue, close_value, revenue_leakage 
FROM master_data_processed 
WHERE revenue_leakage < 0;

-- Query 8: Check for impossible dates (close_date before engage_date)
SELECT opportunity_id, engage_date, close_date 
FROM master_data_processed 
WHERE close_date < engage_date;

-- Query 9: Ensure lost deals have 100% discount recorded / full leakage
SELECT opportunity_id, expected_revenue, close_value, revenue_leakage 
FROM master_data_processed 
WHERE deal_stage = 'Lost' AND revenue_leakage != expected_revenue;

-- Query 10: Count missing close dates for finalized deals
SELECT count(*) AS missing_close_dates
FROM master_data_processed
WHERE deal_stage IN ('Won', 'Lost') AND close_date IS NULL;

-- ==========================================
-- CATEGORY: AGENT & ACCOUNT ANALYTICS (Queries 11-15)
-- ==========================================

-- Query 11: Top 5 Agents by Revenue Leakage Amount
SELECT sales_agent, sum(revenue_leakage) as total_leakage
FROM master_data_processed
GROUP BY sales_agent
ORDER BY total_leakage DESC LIMIT 5;

-- Query 12: Win Rate Percentage by Sales Agent
SELECT 
    sales_agent, 
    COUNT(*) AS total_deals,
    SUM(CASE WHEN deal_stage = 'Won' THEN 1 ELSE 0 END) * 100.0 / COUNT(*) AS win_rate_pct
FROM master_data_processed
GROUP BY sales_agent
ORDER BY win_rate_pct DESC;

-- Query 13: Revenue Concentration Risk (percentage of total revenue by agent)
SELECT 
    sales_agent, 
    SUM(close_value) AS agent_revenue,
    (SUM(close_value) * 100.0 / (SELECT SUM(close_value) FROM master_data_processed WHERE deal_stage = 'Won')) AS concentration_pct
FROM master_data_processed
WHERE deal_stage = 'Won'
GROUP BY sales_agent
ORDER BY concentration_pct DESC;

-- Query 14: Leakage correlation by Sector/Industry
SELECT sector, SUM(revenue_leakage) as total_leakage, AVG(discount_percentage) as avg_discount
FROM master_data_processed
WHERE sector IS NOT NULL
GROUP BY sector
ORDER BY total_leakage DESC;

-- Query 15: Manager Performance Comparison
SELECT manager, SUM(close_value) as total_revenue, AVG(win_rate_pct) as avg_team_win_rate
FROM (
    SELECT manager, sales_agent, SUM(close_value) as close_value,
    SUM(CASE WHEN deal_stage='Won' THEN 1 ELSE 0 END)*100.0/COUNT(*) as win_rate_pct
    FROM master_data_processed
    GROUP BY manager, sales_agent
) t
GROUP BY manager;

-- ==========================================
-- CATEGORY: PRODUCT & PRICING ANALYTICS (Queries 16-20)
-- ==========================================

-- Query 16: Heaviest discounted products
SELECT product, AVG(discount_percentage) AS avg_discount
FROM master_data_processed
WHERE deal_stage = 'Won'
GROUP BY product
ORDER BY avg_discount DESC;

-- Query 17: Average deal value vs expected value by Product Series
SELECT series, AVG(expected_revenue) as avg_expected, AVG(close_value) as avg_realized
FROM master_data_processed
WHERE deal_stage = 'Won'
GROUP BY series;

-- Query 18: Are discounts increasing over time? (Quarterly comparison)
SELECT EXTRACT(YEAR FROM close_date) as yr, EXTRACT(QUARTER FROM close_date) as qtr, AVG(discount_percentage) as avg_discount
FROM master_data_processed
WHERE deal_stage = 'Won'
GROUP BY EXTRACT(YEAR FROM close_date), EXTRACT(QUARTER FROM close_date)
ORDER BY yr, qtr;

-- Query 19: Volume of lost deals by product
SELECT product, COUNT(*) as lost_deals
FROM master_data_processed
WHERE deal_stage = 'Lost'
GROUP BY product
ORDER BY lost_deals DESC;

-- Query 20: Highest Margin Products (lowest discount percentage on Won deals)
SELECT product, AVG(discount_percentage) as margin_erosion
FROM master_data_processed
WHERE deal_stage = 'Won'
GROUP BY product
ORDER BY margin_erosion ASC LIMIT 10;

-- ==========================================
-- CATEGORY: PIPELINE VELOCITY ANALYTICS (Queries 21-25)
-- ==========================================

-- Query 21: Average Sales Cycle Duration by Outcome
SELECT deal_stage, AVG(sales_cycle_duration) as avg_cycle_days
FROM master_data_processed
WHERE deal_stage IN ('Won', 'Lost')
GROUP BY deal_stage;

-- Query 22: Which agent has the longest deal delays?
SELECT sales_agent, AVG(deal_delay) as avg_delay_days
FROM master_data_processed
WHERE deal_delay IS NOT NULL
GROUP BY sales_agent
ORDER BY avg_delay_days DESC LIMIT 5;

-- Query 23: Impact of cycle duration on win logic (Does speed matter?)
SELECT 
    CASE WHEN sales_cycle_duration < 30 THEN 'Fast (<30 days)'
         WHEN sales_cycle_duration < 60 THEN 'Medium (30-60 days)'
         ELSE 'Slow (>60 days)' END AS speed_bucket,
    SUM(CASE WHEN deal_stage='Won' THEN 1 ELSE 0 END)*100.0/COUNT(*) as win_rate
FROM master_data_processed
GROUP BY CASE WHEN sales_cycle_duration < 30 THEN 'Fast (<30 days)'
         WHEN sales_cycle_duration < 60 THEN 'Medium (30-60 days)'
         ELSE 'Slow (>60 days)' END;

-- Query 24: Total Deal Flow (Count of engaging vs won vs lost)
SELECT deal_stage, count(*) as total_volume
FROM master_data_processed
GROUP BY deal_stage;

-- Query 25: Do higher value deals take longer to close?
SELECT 
    CASE WHEN expected_revenue < 1000 THEN 'Low Value'
         WHEN expected_revenue < 5000 THEN 'Medium Value'
         ELSE 'High Value' END as value_tier,
    AVG(sales_cycle_duration) AS avg_cycle
FROM master_data_processed
GROUP BY CASE WHEN expected_revenue < 1000 THEN 'Low Value'
         WHEN expected_revenue < 5000 THEN 'Medium Value'
         ELSE 'High Value' END;

-- ==========================================
-- CATEGORY: ADVANCED ANALYTICS (Ranking, Risk & Window Functions - Queries 26-28)
-- ==========================================

-- Query 26: Rank Sales Agents by Total Revenue Leakage using DENSE_RANK
SELECT 
    sales_agent, 
    SUM(revenue_leakage) AS total_leakage,
    DENSE_RANK() OVER (ORDER BY SUM(revenue_leakage) DESC) as leakage_rank
FROM master_data_processed
GROUP BY sales_agent;

-- Query 27: Top 10 Riskiest Deals based on Expected Revenue vs. Leakage Profile
SELECT 
    opportunity_id,
    sales_agent,
    account,
    expected_revenue,
    revenue_leakage,
    (revenue_leakage / NULLIF(expected_revenue, 0)) * 100 AS leakage_percentage,
    deal_stage
FROM master_data_processed
WHERE deal_stage IN ('Won', 'Lost')
  AND expected_revenue > 10000 
ORDER BY leakage_percentage DESC, revenue_leakage DESC
LIMIT 10;

-- Query 28: 3-Month Moving Average of Total Revenue Leakage by Month
WITH monthly_leakage AS (
    SELECT 
        DATE_TRUNC('month', close_date) AS close_month,
        SUM(revenue_leakage) AS total_leakage
    FROM master_data_processed
    WHERE close_date IS NOT NULL
    GROUP BY DATE_TRUNC('month', close_date)
)
SELECT 
    close_month,
    total_leakage,
    AVG(total_leakage) OVER (ORDER BY close_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS moving_avg_3_months_leakage
FROM monthly_leakage
ORDER BY close_month;
