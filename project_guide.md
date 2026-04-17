# 📘 Project Guide — Revenue Leakage Analysis

> **Purpose of this file:** A complete reference for understanding every file, folder, module, and library in this project. Use this to revise, explain to others, or onboard new contributors.

---

## 🗂️ Project Folder Structure

```
Revenue_Leakage/
│
├── src/                        ← All Python source code
│   ├── etl.py                  ← Data pipeline (raw → processed)
│   ├── app.py                  ← Streamlit dashboard (web app)
│   └── win_prediction.py       ← Machine Learning model
│
├── SQL/                        ← All SQL analytics queries
│   ├── 01_master_suite.sql     ← Main SQL file with all queries
│   ├── deal_conversion.sql     ← Funnel conversion analysis
│   ├── product_discount_leakage.sql  ← Product-level discount analysis
│   ├── revenue_concentration_risk.sql ← Agent revenue concentration
│   └── speed_vs_value.sql      ← Sales cycle speed vs deal value
│
├── Dataset/                    ← Raw and processed data files
│   ├── sales_pipeline.csv      ← Core deal data (stage, value, dates)
│   ├── accounts.csv            ← Company/sector info
│   ├── products.csv            ← Product pricing info
│   ├── sales_teams.csv         ← Agent and manager info
│   └── master_data_processed.csv ← OUTPUT of etl.py (used by dashboard & ML)
│
├── requirements.txt            ← Python libraries to install
├── readme.md                   ← Project overview and setup guide
├── dashboard_guide.md          ← Blueprint for building Tableau dashboard
└── project_guide.md            ← THIS FILE — full code explanation
```

---

## 🐍 Python Source Files (`src/`)

---

### 1. `src/etl.py` — The Data Pipeline

**What it does:**
This is the **first file you run**. It takes 4 raw CSV files, cleans them, merges them into one table, engineers new features (calculated columns), and saves the result as `master_data_processed.csv`.

**Why it exists:**
The raw data is spread across 4 separate files (pipeline, accounts, products, teams). Before any analysis or dashboard can work, all this data needs to be combined and cleaned in one place. This is standard ETL (Extract, Transform, Load) practice.

**Functions inside:**

| Function | What it does |
|---|---|
| `load_data()` | Reads all 4 raw CSVs from the Dataset folder |
| `clean_and_merge()` | Merges the 4 tables on common keys (account, product, sales_agent), converts date columns, standardizes text |
| `feature_engineering()` | Creates 5 new calculated columns needed for analysis |
| `export_data()` | Saves the final merged DataFrame as a CSV |
| `main()` | Runs all the above steps in order |

**New columns created by this file:**

| New Column | Formula / Logic | Why it matters |
|---|---|---|
| `expected_revenue` | = `sales_price` (the suggested retail price) | Baseline to measure against actual close |
| `revenue_leakage` | Won deals: `expected - close_value`. Lost deals: full `expected_revenue`. Active: 0. | Core metric — how much value was destroyed |
| `discount_percentage` | `(revenue_leakage / expected_revenue) * 100` for Won deals | Measures how heavily reps discount to win |
| `sales_cycle_duration` | `close_date - engage_date` in days | How long each deal took |
| `deal_delay` | `actual duration - average duration` for that stage | Flags deals taking longer than normal |

---

### 2. `src/app.py` — The Streamlit Dashboard

**What it does:**
This is the **interactive web dashboard**. Run it with `streamlit run src/app.py` and it opens in your browser. You can upload any CSV file and it auto-generates charts.

**Why it exists:**
Instead of a static report, this gives a live, interactive view of the data. It runs entirely in the browser with no Tableau or Power BI license needed.

**Sections of the dashboard:**

| Section | Charts/Metrics |
|---|---|
| Executive Overview | 5 KPI cards: Total Expected, Total Realized, Total Leaked, Avg Discount %, Win Rate |
| Leakage by Sector | Horizontal bar chart — which industries leak the most |
| Agent Drill-down | Scatter plot (discount vs deals won) + Bar chart (revenue by agent) |
| Pipeline Flow | Funnel chart (deal drop-off by stage) + Box plot (sales cycle duration) |

**Key feature — File Upload:**
Instead of a hardcoded file path, the app has a file uploader so anyone can drop in their CSV and see the dashboard instantly. Falls back to the default processed file if it exists on disk.

---

### 3. `src/win_prediction.py` — The ML Model

**What it does:**
Trains a **Random Forest Classifier** to predict whether a deal will be **Won or Lost**, based on the agent, product, sector, and price.

**Why it exists:**
Dashboards explain the past. This ML model starts to **predict the future** — given a new deal's characteristics, how likely is it to close? This is the step from BI (Business Intelligence) to predictive analytics.

**How it works step by step:**

| Step | Code action | Plain English |
|---|---|---|
| 1 | Filter `deal_stage` to Won/Lost | Only closed deals can be used for training. Open deals have no outcome yet. |
| 2 | Select 4 features | `sales_agent`, `product`, `sector`, `sales_price` are the inputs the model learns from |
| 3 | Label Encoding | Converts text columns (agent name, sector, product) into numbers. ML models only work with numbers. |
| 4 | Train/Test Split (80/20) | 80% of data teaches the model. 20% is kept hidden to test how well it learned. |
| 5 | Random Forest (100 trees) | Builds 100 decision trees and combines their votes for the final prediction |
| 6 | Evaluate | Prints Accuracy, Precision, Recall, F1-Score |

---

## 🗄️ SQL Files (`SQL/`)

---

### 1. `01_master_suite.sql` — Main Analytics File
**What it does:** Contains all the key SQL queries organized into logical sections (validation checks, KPI calculations, advanced analytics). This is the **single source of truth** for SQL-level analysis.
**When to use:** Run these queries if you connect directly to a database instead of using the CSV files.

### 2. `deal_conversion.sql`
**What it does:** Calculates the conversion rate between pipeline stages — how many deals move from Prospecting → Engaging → Won.
**Business question answered:** Where does the funnel collapse most aggressively?

### 3. `product_discount_leakage.sql`
**What it does:** Groups revenue leakage and discount percentage by product.
**Business question answered:** Which products require the most discounting to sell? Are some products structurally unprofitable?

### 4. `revenue_concentration_risk.sql`
**What it does:** Ranks sales agents by total revenue won to identify if a tiny minority of reps drives most of the revenue.
**Business question answered:** Is our revenue model dangerously dependent on a few individuals?

### 5. `speed_vs_value.sql`
**What it does:** Analyses the relationship between how fast a deal closes and its final value.
**Business question answered:** Do fast-closing deals yield higher value, or do slow deals indicate the client is more committed?

---
---

## 📊 Tableau / Power BI Dashboard (`dashboard_guide.md`)

**What it does:**
It provides a detailed blueprint for reconstructing our core analytical visualizations in traditional drag-and-drop BI tools like Tableau or Power BI. By importing the `Dataset/master_data_processed.csv` file into Tableau, developers can build equivalent charts using the exact KPIs defined by our pipeline.

**Why it exists:**
While Streamlit is an excellent rapid-prototyping solution running entirely on Python code, enterprise clients frequently mandate the use of centralized BI solutions (Tableau) for their final internal dashboards. The `dashboard_guide.md` file ensures any BI Developer knows exactly how to map our cleaned dataset to match the critical Python insights without having to start from scratch.

---

## 📦 Libraries Used & Why

---

### Data Processing

| Library | Why we used it |
|---|---|
| `pandas` | The standard Python library for working with tabular data (like Excel, but in code). Used in all 3 Python files to read CSVs, merge tables, filter rows, and compute new columns. |
| `numpy` | Used for fast numerical operations, especially the `np.where()` function which works like an IF statement for entire columns at once (used in ETL to calculate revenue leakage). |

### Visualization & Dashboard

| Library | Why we used it |
|---|---|
| `streamlit` | Turns a regular Python script into a shareable web app with zero web development knowledge needed. Used for the interactive dashboard. |
| `plotly` | Creates interactive, professional-quality charts (hover effects, zoom, etc.) that work inside Streamlit. Used for all charts: bar, scatter, funnel, and box plots. |

### Machine Learning

| Library | Why we used it |
|---|---|
| `scikit-learn` | The most widely used ML library in Python. We use 4 components from it: |
| → `RandomForestClassifier` | The ML algorithm itself. A Random Forest builds many decision trees and averages them to avoid overfitting. Better than a single decision tree. |
| → `train_test_split` | Splits data into training and testing sets so we can evaluate the model on data it has never seen. |
| → `LabelEncoder` | Converts text values (like "retail", "Darcel Schlecht") into numbers so the ML model can process them. |
| → `accuracy_score`, `classification_report` | Evaluation tools. Accuracy tells you what % of predictions were correct. The classification report breaks it down by Won vs Lost separately. |

---

## 🔁 How All Files Connect (Data Flow)

```
Raw CSVs (Dataset/)
       ↓
  src/etl.py              ← Run first. Produces master_data_processed.csv
       ↓
master_data_processed.csv
       ↓
  ┌────────────────────────────┐
  │                            │
src/app.py               src/win_prediction.py
(Dashboard)              (ML Model)
       ↓                       ↓
Browser at              Accuracy + Report
localhost:8501          in terminal
```

---

## 💡 Key Concepts to Remember When Explaining the Project

1. **ETL** (Extract, Transform, Load) — The process of taking raw data and making it analysis-ready. `etl.py` does this.
2. **Revenue Leakage** — The gap between what a deal *should* have been worth and what was actually collected. Caused by discounting or losing deals.
3. **Feature Engineering** — Creating new columns from existing ones to give the analysis more useful information (e.g., `deal_delay` = actual duration minus average duration).
4. **Random Forest** — An ensemble ML model that builds many decision trees and lets them vote on the answer. More robust than a single tree.
5. **Label Encoding** — Converting text to numbers (e.g., "retail" → 3, "finance" → 1) so ML models can process them.
6. **Win Rate** — A calculated metric: `Won Deals / Total Deals`. Not in the raw data; must be computed.
