import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import os
import sys
from sqlalchemy import create_engine, text

# Add src directory to path so we can import win_prediction
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import win_prediction

st.set_page_config(page_title="Revenue Leakage Dashboard", layout="wide")

st.title("⚡ Instant Revenue Leakage Dashboard")
st.markdown("Upload your processed dataset (e.g., `master_data_processed.csv`) to instantly generate the dashboard in a snap!")

# File uploader
uploaded_file = st.file_uploader("Upload your CSV data file here:", type=['csv'])

if uploaded_file is not None:
    # Read the uploaded file
    df = pd.read_csv(uploaded_file)
    
    # ---- DYNAMIC ML: Recompute features & re-run ML on every upload ----
    # This ensures that if user edits master_data_processed.csv, ML reacts to changes
    
    # Step 1: Recompute engineered features from current data values
    if 'expected_revenue' not in df.columns and 'sales_price' in df.columns:
        df['expected_revenue'] = df['sales_price']
    
    if 'expected_revenue' in df.columns and 'close_value' in df.columns:
        df['close_value'] = df['close_value'].fillna(0)
        
        # Derived Leakage % — reporting metric (NOT used in ML)
        df['derived_leakage_pct'] = np.where(
            df['expected_revenue'] > 0,
            ((df['expected_revenue'] - df['close_value']) / df['expected_revenue']) * 100,
            0
        )
        df['derived_leakage_pct'] = df['derived_leakage_pct'].clip(lower=0).fillna(0)
        
        # Clean Discount Percentage — actual negotiated discount off list price
        # Only meaningful when close_value > 0 (a price was agreed/offered)
        price_col = df['sales_price'] if 'sales_price' in df.columns else df['expected_revenue']
        df['discount_percentage'] = np.where(
            (price_col > 0) & (df['close_value'] > 0),
            ((price_col - df['close_value']) / price_col) * 100,
            0
        )
        df['discount_percentage'] = df['discount_percentage'].clip(lower=0, upper=100).fillna(0)
        
        # Close ratio
        df['close_ratio'] = np.where(
            df['expected_revenue'] > 0,
            df['close_value'] / df['expected_revenue'],
            0
        )
        
        # Revenue Gap %
        df['revenue_gap_pct'] = np.where(
            price_col > 0,
            ((price_col - df['close_value']).abs() / price_col) * 100,
            0
        )
        df['revenue_gap_pct'] = df['revenue_gap_pct'].fillna(0)
        
        # Recompute revenue_leakage
        if 'deal_stage' in df.columns:
            df['revenue_leakage'] = np.where(
                df['deal_stage'] == 'Won', df['expected_revenue'] - df['close_value'],
                np.where(df['deal_stage'] == 'Lost', df['expected_revenue'], 0)
            )
            df['revenue_leakage'] = np.where(df['revenue_leakage'] < 0, 0, df['revenue_leakage'])
    
    # Step 2: Only recompute deal_delay if not already present (avoids double-processing)
    if 'sales_cycle_duration' not in df.columns or 'deal_delay' not in df.columns:
        if 'engage_date' in df.columns and 'close_date' in df.columns:
            df['engage_date'] = pd.to_datetime(df['engage_date'], errors='coerce')
            df['close_date'] = pd.to_datetime(df['close_date'], errors='coerce')
            df['sales_cycle_duration'] = (df['close_date'] - df['engage_date']).dt.days
            if 'deal_stage' in df.columns:
                avg_cycle = df[df['sales_cycle_duration'].notnull()].groupby('deal_stage')['sales_cycle_duration'].transform('mean')
                df['deal_delay'] = df['sales_cycle_duration'] - avg_cycle
    
    # Fill missing numeric features with 0
    for col in ['discount_percentage', 'derived_leakage_pct', 'close_ratio', 'revenue_gap_pct', 'deal_delay', 'sales_cycle_duration', 'close_value']:
        if col in df.columns:
            df[col] = df[col].fillna(0)
    
    # Step 3: Re-run ML model on the current data
    ml_features_needed = {'sales_agent', 'product', 'sector', 'sales_price', 
                          'deal_delay', 'sales_cycle_duration', 'deal_stage',
                          'discount_percentage'}
    if ml_features_needed.issubset(df.columns):
        # Drop old ML columns so they get freshly recomputed
        for old_col in ['ml_prob_lost', 'ml_predicted_outcome', 'ml_leakage_risk', 'predicted_revenue_leakage']:
            if old_col in df.columns:
                df = df.drop(columns=[old_col])
        
        df = win_prediction.train_and_predict(df)
        st.success("✅ Data loaded & ML model re-trained on your data! Predictions are LIVE. 🚀")
    else:
        st.success("Data loaded successfully! Dashboards generated in a snap. 🚀")
    
    # Check if the required columns for the pre-built dashboard exist
    required_cols = {'expected_revenue', 'close_value', 'revenue_leakage', 'discount_percentage', 'deal_stage', 'sector', 'sales_agent'}
    
    if required_cols.issubset(df.columns):
        
        # -------------------- NEW TAB LAYOUT --------------------
        tab1, tab2 = st.tabs(["📊 Main Dashboard", "🛢️ SQL Data Explorer"])
        
        with tab1:
            st.header("1. Executive Overview")
            
            total_expected = df['expected_revenue'].sum()
            total_realized = df['close_value'].sum()
            total_leaked = df['revenue_leakage'].sum()
            avg_discount = df['discount_percentage'].mean()
            won_deals = len(df[df['deal_stage'] == 'Won'])
            total_deals = len(df)
            win_rate = (won_deals / total_deals) * 100 if total_deals > 0 else 0

            col1, col2, col3, col4, col5, col6 = st.columns(6)
            col1.metric("Total Expected", f"${total_expected:,.0f}")
            col2.metric("Total Revenue", f"${total_realized:,.0f}")
            col3.metric("Total Leakage", f"${total_leaked:,.0f}")
            col4.metric("Win Rate", f"{win_rate:.1f}%")
            leakage_pct = (total_leaked / total_expected) * 100 if total_expected > 0 else 0
            col5.metric("Leakage %", f"{leakage_pct:.1f}%")
            col6.metric("Avg Discount %", f"{avg_discount:.1f}%")

            st.markdown("---")
            
            # -------------------- MACHINE LEARNING INSIGHTS --------------------
            if 'ml_prob_lost' in df.columns:
                st.header("💡 Machine Learning Strategic Insights")
                
                # Insight 1: Sector Leakage
                sector_leakage_agg = df.groupby('sector')['revenue_leakage'].sum()
                if not sector_leakage_agg.empty:
                    top_sector = sector_leakage_agg.idxmax()
                    st.info(f"🚨 **Insight 1:** The **{top_sector}** sector represents the highest volume of historical revenue leakage.")
                
                # Insight 2: Discounting impact on Risk
                if 'discount_percentage' in df.columns:
                    high_discount_df = df[df['discount_percentage'] > 10]
                    if not high_discount_df.empty:
                        avg_risk_high_disc = high_discount_df['ml_prob_lost'].mean() * 100
                        st.warning(f"⚠️ **Insight 2:** Deals discounted over 10% carry an elevated **{avg_risk_high_disc:.1f}%** average ML-predicted loss probability.")
                    
                # Insight 3: Deal Delay Impacts
                if 'deal_delay' in df.columns:
                    delayed_deals = df[df['deal_delay'] > 0]
                    if not delayed_deals.empty:
                        avg_risk_delayed = delayed_deals['ml_prob_lost'].mean() * 100
                        st.error(f"⏱️ **Insight 3:** Delayed deals carry a critically high **{avg_risk_delayed:.1f}%** risk of failing or leaking revenue according to the ML engine.")
                
                st.markdown("---")
                # ----------------- NEW ADDITION: ML LEAKAGE RISK CHART -----------------
                st.subheader("ML Leakage Risk Profile")
                risk_agg = df.groupby('ml_leakage_risk')['expected_revenue'].sum().reset_index()
                fig_risk = px.bar(risk_agg, x='ml_leakage_risk', y='expected_revenue', color='ml_leakage_risk', 
                                  title="Expected Revenue vs ML Risk", 
                                  color_discrete_map={"High":"#d62728", "Medium":"#ff7f0e", "Low":"#2ca02c"})
                st.plotly_chart(fig_risk, width='stretch')
                
                st.markdown("---")
            
            # Row 2 Charts
            st.header("1.5. Leakage Breakdowns")
            col_x, col_y = st.columns(2)
            
            with col_x:
                st.subheader("Leakage by Stage")
                stage_leakage = df.groupby('deal_stage')['revenue_leakage'].sum().reset_index()
                fig_stage = px.bar(stage_leakage, x='revenue_leakage', y='deal_stage', orientation='h', title="Leakage by Stage (Lost vs Won)")
                st.plotly_chart(fig_stage, width='stretch')
                
            with col_y:
                st.subheader("Leakage by Sector")
                sector_leakage = df.groupby('sector')['revenue_leakage'].sum().reset_index()
                fig1 = px.bar(sector_leakage, x='revenue_leakage', y='sector', orientation='h', title="Revenue Leaked by Industry")
                st.plotly_chart(fig1, width='stretch')

            st.markdown("---")
            st.header("2. Agent & Product Drill-down")
            
            col_a, col_b = st.columns(2)
            
            with col_a:
                st.subheader("Agent Discounting Habits")
                agent_stats = df[df['deal_stage'] == 'Won'].groupby('sales_agent').agg(
                    avg_discount=('discount_percentage', 'mean'),
                    deals_won=('opportunity_id', 'count')
                ).reset_index()
                fig2 = px.scatter(agent_stats, x='avg_discount', y='deals_won', color='sales_agent', size='deals_won', title="Discount % vs Deals Won by Agent")
                st.plotly_chart(fig2, width='stretch')
                
            with col_b:
                st.subheader("Revenue Concentration Risk")
                agent_revenue = df[df['deal_stage'] == 'Won'].groupby('sales_agent')['close_value'].sum().sort_values(ascending=False).reset_index()
                fig3 = px.bar(agent_revenue, x='sales_agent', y='close_value', title="Total Revenue by Sales Agent")
                st.plotly_chart(fig3, width='stretch')

            st.markdown("---")
            st.header("3. Pipeline Flow & Delay")
            
            col_c, col_d = st.columns(2)
            with col_c:
                st.subheader("Deal Drop-off")
                if 'opportunity_id' in df.columns:
                    funnel_data = df.groupby('deal_stage')['opportunity_id'].count().reset_index()
                    fig4 = px.funnel(funnel_data, x='opportunity_id', y='deal_stage', title="Deals by Stage")
                else:
                    funnel_data = df.groupby('deal_stage').size().reset_index(name='count')
                    fig4 = px.funnel(funnel_data, x='count', y='deal_stage', title="Deals by Stage")
                st.plotly_chart(fig4, width='stretch')
                
            with col_d:
                st.subheader("Deal Delay Impacts")
                if 'sales_cycle_duration' in df.columns:
                    fig5 = px.box(df[df['deal_stage'].isin(['Won', 'Lost'])], x='deal_stage', y='sales_cycle_duration', color='deal_stage', title="Sales Cycle Duration (Won vs Lost)")
                    st.plotly_chart(fig5, width='stretch')
                else:
                    st.info("No 'sales_cycle_duration' column found for this chart.")

        with tab2:
            st.header("🛢️ SQL Data Explorer")
            st.write("Run custom queries against the backend SQLite database generated by the ETL pipeline.")
            
            # Form for querying
            with st.form("sql_query_form"):
                query = st.text_area("Type your SQL Query here:", "SELECT sector, SUM(revenue_leakage) \nFROM master_data_processed \nGROUP BY sector;")
                run_query = st.form_submit_button("Execute Query")
                
                if run_query:
                    try:
                        # Auto-fix curly/smart quotes (from copy-paste) to straight quotes
                        query = query.replace('\u2018', "'").replace('\u2019', "'")  # ' '
                        query = query.replace('\u201C', '"').replace('\u201D', '"')  # " "
                        
                        # Connect directly to the SQLite DB created by etl.py
                        engine = create_engine("sqlite:///revenue_leakage.db")
                        with engine.connect() as conn:
                            result = pd.read_sql(text(query), conn)
                        st.success("Query executed successfully!")
                        st.dataframe(result, width='stretch')
                    except Exception as e:
                        st.error(f"Error executing query: {e}. (Ensure you have run src/etl.py first!)")

    else:
        st.warning("The uploaded dataset doesn't have the specific columns for the Pre-Built Revenue Leakage dashboard. Here is a preview of your data:")
        st.dataframe(df.head())

else:
    st.info("Awaiting file upload! Please drag and drop your CSV file above to instantly generate the dashboard.")
    
    # Optional logic to load default file if it exists, so the dashboard is never completely empty
    base_dir = r"c:\Users\HP\Desktop\Revenue_Leakage\Revenue_Leakage\Dataset"
    path = os.path.join(base_dir, 'master_data_processed.csv')
    if os.path.exists(path):
        st.markdown("---")
        st.write("Or use the default dataset found on your machine via standard path mode:")
        if st.button("Load Default Processed Data"):
            df_default = pd.read_csv(path)
            st.session_state['default_data'] = df_default
            st.success("Loaded default data. Please upload a file via the uploader to engage the full magic mode.")
