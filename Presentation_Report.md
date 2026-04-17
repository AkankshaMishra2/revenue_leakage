# Revenue Leakage & Sales Diagnostics Report
**An End-to-End Advanced Analytics Solution**

---

## 1. Problem Statement
Every day, sales organizations bleed revenue in ways that go entirely unnoticed by standard CRM reporting. While traditional dashboards focus on "total sales," they fail to answer critical business questions:
- Why do deals with massive potential consistently stall and die?
- Which agents are offering systemic, unnecessary discounts to meet their quotas?
- Are we dangerously dependent on a tiny percentage of top-performing sales reps?

This project was built to stop treating the symptoms (hiring more reps, pushing more volume) and instead diagnose the structural failures causing **Revenue Leakage**—the silent gap between expected revenue and realized revenue.

---

## 2. Dataset Explanation
To conduct causal rather than surface-level analysis, we synthesized four separate data entities:
1. **Sales Pipeline Data (`sales_pipeline.csv`)**: The core deals tracked from Prospecting to Won/Lost, including cycle timelines and deal statuses.
2. **Account Profiles (`accounts.csv`)**: Crucial firmographic data like industry/sector and company size.
3. **Product Catalog (`products.csv`)**: Details on product categories and baseline retail pricing.
4. **Sales Teams (`sales_teams.csv`)**: Agent profiles and managerial hierarchy.

*(Include Screenshot: A preview of the raw CSVs or basic tables)*
> `![Raw Dataset Preview](path/to/raw_data_screenshot.png)`

---

## 3. ETL Explanation (Extract, Transform, Load)
Raw data is rarely analytical-ready. Our custom Python data pipeline (`src/etl.py`) acts as the project's foundation. It extracts the fragmented CSVs and executes intelligent joins to create a single, unified analytical fabric called `master_data_processed.csv`.

*Key Feature Engineering During ETL:*
- **`revenue_leakage`**: Calculates exactly how much value is physically lost (e.g., failed deals = 100% leakage, overly discounted deals = margin leakage).
- **`discount_percentage`**: Maps exactly how much a rep is dropping the price compared to the base product value.
- **`deal_delay`**: Flags deals dragging well beyond the average closing cycle.

---

## 4. Key Project Features
Our solution breaks the mold of traditional BI by incorporating four pillars into one accessible portal:
- **Interactive Visualizations**: Real-time Streamlit and PowerBI logic.
- **Root-Cause Diagnostics**: Not just *how much* we lost, but *where* and *why*.
- **Machine Learning Integration**: Forward-looking predictive indicators.
- **Direct SQL Execution Environment**: allowing analysts to deeply interrogate the data without leaving the browser.

---

## 5. SQL Implementation & Usage
While visualizations serve leadership, advanced analytics require depth. We deployed a localized database loading function allowing engineers to query the CRM data using customized SQL scripts (`SQL/01_master_suite.sql`):
- **Funnel Collapse Tracking (`deal_conversion.sql`)**: Pinpoints the exact pipeline stage where potential money disappears.
- **Concentration Risk (`revenue_concentration_risk.sql`)**: Ranks agents to identify fragile revenue streams dependent on minority performers.

*(Include Screenshot: Running SQL queries inside the Streamlit SQL Data Explorer)*
> `![Streamlit SQL Explorer](path/to/sql_tab_screenshot.png)`

---

## 6. Machine Learning Explanation
Looking purely at historical data is akin to driving via the rearview mirror. To make this tool truly proactive, we built an ML engine (`src/win_prediction.py`).
- **Algorithm**: A `RandomForestClassifier` consisting of an ensemble of decision trees.
- **Execution**: The model is trained on previously closed deals. By analyzing the variables—such as the agent handling the deal, the sector, the product, and its listed price—the model attempts to classify if currently unclosed deals are trending toward a "Win" or a "Loss". This transforms our application from descriptive analytics to **predictive analytics**.

---

## 7. Dashboard Explanation
The client-facing frontend is a dynamic Streamlit application (`src/app.py`). Designed for accessibility, a user can simply drag-and-drop the processed pipeline data to instantly generate insights.

**The dashboard features an elegant split design:**
- **Tab 1: Main Dashboard📊**: Houses interactive KPI metrics (Total Expected vs. Realized), Pipeline Drop-off Funnels, Revenue Risk scatter-plots, and Industry breakdowns.
- **Tab 2: SQL Data Explorer🛢️**: A built-in database environment where users can load data into local SQLite, MySQL, or Postgres servers and run raw SQL execution scripts seamlessly.

*(Include Screenshot: The Main Streamlit Dashboard with Charts)*
> `![Streamlit Dashboard Charts](path/to/main_dashboard_screenshot.png)`

---

## 8. Final Insights & Business Outcomes
Through the deployment of this tool, organizations can shift from measuring motion to driving progression. 
Key findings from our baseline data indicate:
1. **Activity ≠ Revenue**: High activity metrics across prospecting do not automatically correlate with pipeline flow. Strict lead qualifications must be prioritized.
2. **The Cost of Discounting**: Heavy discounting habits are localized to specific reps, eroding margins systematically rather than strategically.
3. **Stalled Deals Predict Failure**: Sales cycles heavily exceeding the average `deal_delay` drastically drop in probability. Management should institute automatic reviews for delayed deals.
 
> **End Result:** Scalable, measurable, and predictable revenue growth.
