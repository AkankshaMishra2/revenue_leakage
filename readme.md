# CRM Sales & Revenue Leakage Analysis

## Building a Diagnostic Solution for Sales Operations That Actually Fixes Problems

---

## 📁 Core Project Files & How the Project is Working

This project is orchestrated through the following components. The raw data flows through a Python ETL pipeline directly into analytical tools (Streamlit, Tableau/PowerBI, SQL, and Machine Learning algorithms).

- **Machine Learning Model (Python)**: `src/win_prediction.py` (Random Forest classifier for predicting deal outcomes based on deal history and trends)
- **Interactive Dashboard (Python)**: `src/app.py` (Streamlit web application for real-time data exploration)
- **Data Pipeline (Python)**: `src/etl.py` (Cleans, merges raw data, and performs feature engineering)
- **Tableau Dashboard Guide**: `dashboard_guide.md` (Step-by-step blueprint for creating the Tableau visualization dashboard we created)
- **Full Code Base Guide**: `project_guide.md` (A deeper technical reference for understanding how the models and project are working)
- **SQL Analytics**: Scripts in the `SQL/` directory for diagnosing risk and leakage (`01_master_suite.sql`, `deal_conversion.sql`, etc.)

---

## ⚙️ Project Setup & How to Run
Follow these steps to get the project running on any machine from scratch.

### Prerequisites
- Python 3.8 or higher installed
- pip (Python package manager)
- Git (to clone the repo)

### Step 1 — Clone the Repository
```bash
git clone "add your github link"
cd Revenue_Leakage
```

### Step 2 — Create a Virtual Environment (Recommended)
```bash
python -m venv venv
```
Activate it:
- **Windows:** `venv\Scripts\activate`
- **Mac/Linux:** `source venv/bin/activate`

### Step 3 — Install All Dependencies
```bash
pip install -r requirements.txt
```
This installs the core data libraries (`pandas`, `numpy`, `scikit-learn`, `streamlit`, `plotly`) as well as the SQL drivers necessary for the built-in DB Explorer (`SQLAlchemy`, `pymysql`, `psycopg2-binary`).

### Step 4 — Run the ETL Pipeline (Process the Raw Data)
```bash
python src/etl.py
```
This reads the raw CSV files from the `Dataset/` folder, cleans & transforms them, outputs `master_data_processed.csv`, and **automatically syncs the clean data into a local SQLite database (`revenue_leakage.db`)** for querying.

> ⚠️ **You must run this step first** before doing anything else. The dashboard and ML model both depend on this output file.

### Step 5 — Launch the Interactive Dashboard
```bash
streamlit run src/app.py
```
Open your browser at `http://localhost:8501`. Upload your CSV or use the default processed file.

**✨ New Feature:** The application is elegantly split into two visual tabs:
- **Tab 1 (📊 Main Dashboard):** View the interactive charts and KPI metrics.
- **Tab 2 (🛢️ SQL Data Explorer):** Execute raw SQL queries targeting the database created in Step 4. All queries run securely from your browser!

### Step 6 — (Optional) Run the ML Win Prediction Model
```bash
python src/win_prediction.py
```
This trains a Random Forest model on closed deals and prints accuracy + a classification report in the terminal.

### Step 7 — (Optional) Database / SQL Loading & Analysis
*Note: You can instantly load and query your database via the built-in **SQL Data Explorer tab** in Step 5!* 

If you prefer connecting via an external client (like DBeaver or MySQL Workbench):
1. Connect to your MySQL/PostgreSQL client.
2. Create a database: `CREATE DATABASE revenue_leakage;` and switch to it.
3. Import `Dataset/master_data_processed.csv` into a new table (e.g., via the client's import wizard or `LOAD DATA INFILE`).
4. Run basic verification:
   ```sql
   SHOW TABLES;
   SELECT * FROM master_data_processed LIMIT 10;
   ```
5. Extract deeper insights by executing the advanced analytics and grouping queries available in `SQL/01_master_suite.sql`.

---

## Why I Built This Project

I built this project after repeatedly observing the same structural failure across multiple sales organizations, regardless of industry, company size, or CRM maturity.

Most companies believe that having a CRM system automatically means they are “data driven.”  
They assume that because they track opportunities, activities, pipeline stages, and revenue numbers, they understand their sales performance.

In reality, most organizations are only **recording activity**, not **understanding outcomes**.

They invest heavily in CRM licenses, implementation partners, reporting tools, and dashboards.  
They collect enormous volumes of data: calls made, meetings booked, demos delivered, proposals sent, follow-ups completed.

Dashboards look impressive.  
Pipelines look full.  
Activity metrics trend upward.

But when you isolate outcomes actual closed revenue, margin realized, predictability of cash flow performance consistently falls short of expectations.

This disconnect between **visible effort** and **economic output** is what triggered this project.

Sales teams are almost always busy.  
Calendars are packed.  
Reps feel overloaded.  
Managers feel pressure.

Yet despite all this effort, companies still struggle to answer basic questions such as:

- Why are we losing so many deals?
- Why do deals that close require heavy discounts?
- Why does forecasting keep missing reality?
- Why do only a few reps consistently perform?
- Why does increasing activity not increase revenue proportionally?

The most troubling part is that leadership is usually aware that something is wrong.

They can feel it:
- Revenue targets are missed despite strong pipeline
- Margins erode quietly
- Forecasts keep slipping
- Growth feels fragile and stressful rather than controlled

But they lack diagnostic clarity.

They know **that** revenue is leaking, but not:
- **Where** it leaks
- **When** it leaks
- **Why** it leaks
- **Which decisions caused it**
- **What specific changes would stop it**

As a result, organizations default to reactive decisions:
- Hiring more salespeople
- Increasing activity targets
- Launching discount programs
- Entering new markets
- Pushing harder on volume

These actions treat symptoms, not causes.

I did not want to build another dashboard that simply reported historical numbers in visually appealing formats.

I wanted to build a **diagnostic system** that functions the way a medical scan does:
- It does not just say “the patient is unwell”
- It shows **where the problem is**
- It shows **severity**
- It helps decide **what intervention actually matters**

This project reflects my belief that business intelligence should not exist to explain the past, but to **change future decisions**.

## What I Set Out to Accomplish

Before working with any data, I forced myself to slow down and define the **business intent** of the analysis.

This step is often skipped, and that is why many analytics projects fail to deliver value.

Most analytics work starts with:
- “What data do we have?”
- “What charts can we build?”
- “What patterns look interesting?”

I deliberately reversed that approach.

I started with one constraint:

> If an insight cannot clearly support a business decision, it does not belong in this project.

This forced discipline throughout the analysis.

Every metric, segmentation, and visualization had to answer:
- A real operational question
- Faced by sales leadership
- With financial consequences

Anything that was merely “interesting” but not **actionable** was excluded.

## Understanding Where Revenue Disappears in the Sales Process

The first major objective was to locate **exactly where revenue disappears** as opportunities move through the sales pipeline.

Most organizations can tell you:
- Total pipeline value
- Total closed revenue
- Overall win rate

Very few can tell you:
- At which exact stages value is destroyed
- Whether losses happen early or late
- Which losses are preventable
- Which losses are structural

This distinction matters because **early losses and late losses are not equal**.

Early stage losses usually indicate:
- Poor targeting
- Weak lead qualification
- Misaligned ICP
- Low-cost mistakes

Late stage losses usually indicate:
- Pricing failure
- Value communication failure
- Competitive positioning issues
- High-cost mistakes

I needed to answer questions such as:
- Where does the funnel collapse most aggressively?
- Which stage destroys the most potential revenue?
- Are losses evenly distributed or concentrated?
- How much revenue is lost at each failure point?

Without this breakdown, leadership cannot prioritize improvements rationally.

Fixing the wrong stage wastes time and money.

## Diagnosing Why the Sales Funnel Is Inefficient

A functional sales funnel is not just about conversion rates.

It is about **flow consistency**.

Deals of similar nature should behave similarly:
- Similar timelines
- Similar stage progression
- Similar outcomes

In reality, most funnels show extreme variance.

Two deals of similar size, product, and industry can behave completely differently:
- One closes in 30 days
- Another drags for 150 days and then dies

This variance has cascading effects:
- Forecasts become unreliable
- Sales capacity gets locked in dead deals
- Reps become emotionally attached to stalled opportunities
- Discounting increases as desperation rises

I focused on understanding:
- Which deals stall
- How long they stall
- Where they stall
- What characteristics predict stalling

The goal was not to blame sales reps, but to understand **system behavior**.

A chaotic funnel is not a people problem it is a process problem.


## Sales Cycle Duration Analysis

The distribution shows two realities:
- High-fit, fast-moving deals
- Low-fit, slow-decaying deals

The second category destroys value silently.

## Evaluating Sales Performance Distribution and Business Risk

Most organizations accept performance imbalance as inevitable.

However, there is a difference between **normal variation** and **dangerous concentration**.

In a healthy system:
- Top performers outperform average performers by a reasonable margin
- Success is teachable
- Results are repeatable

In unhealthy systems:
- A tiny minority carries the organization
- Performance drops sharply after the top few
- Success depends on individual personality, not process

This creates hidden business risk.

If a few people generate a disproportionate share of revenue:
- Attrition becomes existential
- Scaling becomes impossible
- Hiring becomes inefficient

I wanted to quantify:
- How concentrated revenue truly is
- Whether performance is consistent or volatile
- Whether success is systematic or accidental

## Identifying Where Pricing Discipline Breaks Down

Revenue leakage is often framed as “lost deals.”

That is incomplete.

Revenue also leaks when deals close at values far below what they should have achieved.

Discounting is not inherently bad.  
But **systematic heavy discounting** is a signal of failure.

I needed to understand:
- Which products require discounting
- Whether discounts improve win probability
- Whether discounting is rep-driven or product-driven
- Whether discounting is habitual or situational

If discounting does not improve outcomes, it is not a strategy it is value destruction.


## Product Performance Across Industries


Products are not universally good or bad.

They succeed contextually.

Ignoring this leads to wasted effort.

## The Business Problems Being Solved

| Problem | Business Impact | Why It Matters |
|------|---------------|---------------|
| High Activity, Low Conversion | Massive wasted capacity | Effort does not translate to revenue |
| Revenue Loss Through Discounting | Silent margin erosion | Profit disappears invisibly |
| Unpredictable Sales Cycles | Planning instability | Forecasts cannot be trusted |
| Performance Concentration Risk | Structural fragility | Business depends on few individuals |

Each of these problems compounds the others.

They do not exist independently.

## High Activity But Low Conversion

Sales organizations often confuse effort with effectiveness.

High activity creates psychological comfort:
- Reps feel productive
- Managers feel control
- Leadership feels momentum

But win rates of 15–20% mean that the majority of effort produces no economic return.

This indicates:
- Weak qualification
- Poor opportunity filtering
- Lack of prioritization

Sales capacity is expensive.

When it is wasted, the business pays twice:
- Once in cost
- Once in missed opportunity

## Revenue Loss Through Discounting

Discounting often becomes normalized.

Reps discount because:
- Customers ask
- Deals take too long
- Targets loom
- Confidence erodes

Over time, customers learn this behavior.

Price becomes negotiable by default.

This is one of the most damaging patterns in B2B sales because it permanently resets value perception.

## Unpredictable Sales Cycles

Long and inconsistent cycles:
- Reduce win probability
- Increase cost of sale
- Encourage poor decisions

Deals that exceed expected timelines are rarely healthy.

They should trigger scrutiny, not optimism.

## Performance Concentration Risk

Extreme performance gaps indicate:
- Absence of systemization
- Knowledge trapped in individuals
- Fragile revenue streams

If success cannot be taught, it cannot scale.

## The Data Used

This project used a structured CRM dataset with multiple related entities:

- Accounts: industry, size, geography
- Products: pricing, categories
- Pipeline: stages, timelines, outcomes
- Sales agents: tenure, territory, performance

This structure allowed causal analysis rather than surface metrics.


## Revenue Leakage Dashboard Design

The dashboard was designed to **expose failure**, not hide it.

Every metric exists to answer:
> Where is value being destroyed?

## Core Metrics Explained

- **Total Revenue** – Actual realized value  
- **Total Deals** – Total opportunities created  
- **Closed Deals** – Finalized outcomes  
- **Win Rate** – Effectiveness indicator  
- **Revenue Leakage** – Lost + discounted + stalled value  


## Sales Performance Dashboard

This dashboard answers one question:

> Is our revenue model sustainable?

## Metrics That Reveal System Health

- Total Deals Closed  
- Average Deal Size  
- Revenue by Product  
- Revenue by Sales Agent  

These metrics expose structural risk.

## Key Insights

### Revenue Leakage Is a Value Communication Failure

Discounted wins indicate weak value defense, not weak products.

### Funnel Failures Are Predictable

Patterns repeat.  
Failures are preventable.

### Revenue Concentration Is Dangerous

Dependence is not scalability.

### Activity Metrics Are Misleading

Motion is not progress.

### Sales Cycle Variance Destroys Planning

Variance is a system failure.


## Recommendations

| Priority | Action | Expected Impact |
|--------|-------|----------------|
| Immediate | Stricter qualification | Capacity recovery |
| Immediate | Discount governance | Margin recovery |
| Q1 | Systematize top performers | Scalability |
| Q1 | Deal-type sales motions | Predictability |
| Ongoing | Cycle-time discipline | Efficiency |
| Ongoing | Portfolio focus | Capacity optimization |

## What Impact Will Look Like

Success is not more activity.

Success is:
- Higher win rates
- Better margins
- Predictable cycles
- Transferable success
- Controlled growth

[Live Dashboard Access]("add your dashboard link")
