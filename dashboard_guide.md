# Revenue Leakage Diagnostics Dashboard Blueprint

This document contains the step-by-step instructions for creating the PowerBI / Tableau dashboard using the newly available `master_data_processed.csv` and Data Marts created in the ETL and SQL steps.

## Connect to Data
1. Open your BI Tool.
2. Import `Dataset/master_data_processed.csv` as the main fact table. 
3. (Optional) Import views/CTEs directly from SQL server if using a live database connector.

## Page 1: Executive Overview (The 'Where' it Leaks)
This page answers: Is our organization leaking revenue, and if so, how much?

### KPI Cards (Top Row)
- **Total Revenue**: `SUM([close_value])` or `SUM([expected_revenue])` (Format: Currency)
- **Total Leakage**: `SUM([revenue_leakage])` (Format: Currency)
- **Win Rate**: `SUM(IF [deal_stage]='Won' THEN 1 ELSE 0 END) / COUNT([opportunity_id])` (Format: Percentage)
- **Avg Deal Delay**: `AVERAGE([sales_cycle_duration])` (Format: Number, in Days)

### Primary Visualizations
- **Leakage by Stage (Bar Chart)** *(NEW)*
  - X-Axis: `deal_stage`
  - Y-Axis: `SUM([revenue_leakage])`
  - Color: `SUM([revenue_leakage])` (Palette: Red-Green Diverging, Reversed so High Leakage = Red, Low/Zero = Green)
  - Insight: Where in the pipeline are we losing the most money?
- **Trending Leakage (Line Chart)**
  - X-Axis: `close_date` (Month-Year)
  - Y-Axis: `SUM([revenue_leakage])`
  - Insight: Are we fixing the problem over time, or is it getting worse?
- **Leakage by Sector (Horizontal Bar Chart)**
  - Y-Axis: `sector`
  - X-Axis: `SUM([revenue_leakage])`
  - Insight: Which industry is bleeding value through severe discounting or lost deals?

## Page 2: Agent & Product Drill-down (The 'Who' and 'What')

### Primary Visualizations
- **Revenue Concentration Risk (Bar Chart - Pareto)**
  - X-Axis: `sales_agent`
  - Y-Axis: `SUM([close_value])` (Descending)
  - Secondary Line: Cumulative % of revenue.
  - Insight: Identifies if the company relies on a dangerous minority of reps.
- **Agent Discounting Habits (Scatter Plot)**
  - X-Axis: `AVERAGE([discount_percentage])`
  - Y-Axis: `Win Rate`
  - Plot points: `sales_agent`
  - Insight: Do agents who discount heavily actually win more? (Usually not).
- **Product Profitability Warning (Matrix / Table)**
  - Rows: `product`
  - Columns: Total Deals, Win Rate, Margin Erosion (`AVERAGE([discount_percentage])`)

## Page 3: Pipeline Flow & Delay (The 'When' it Leaks)

### Primary Visualizations
- **Funnel Drop-off (Funnel Chart)**
  - Value: Count of Opportunity ID
  - Categories: `deal_stage` (Prospecting -> Engaging -> Won/Lost)
- **Deal Delay Impact (Box Plot or Bar Chart)**
  - X-Axis: `deal_stage` or Final Outcome (Won vs Lost)
  - Y-Axis: `sales_cycle_duration`
  - Insight: Highlights that deals dragging significantly beyond the average cycle are likely lost causes.

## Next Steps for Analysts
1. Ensure the dashboard only refreshes upon successful execution of the `src/etl.py` script.
2. Publish and share the dashboard specifically with Sales Lead Managers. Ensure RLS (Row Level Security) is set up if agents should only see their own metrics.
