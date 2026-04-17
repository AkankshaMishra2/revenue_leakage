import pandas as pd
import numpy as np
import os
from sqlalchemy import create_engine
import win_prediction

def load_data(base_path):
    print("Loading data...")
    pipeline = pd.read_csv(os.path.join(base_path, 'sales_pipeline.csv'))
    accounts = pd.read_csv(os.path.join(base_path, 'accounts.csv'))
    products = pd.read_csv(os.path.join(base_path, 'products.csv'))
    teams = pd.read_csv(os.path.join(base_path, 'sales_teams.csv'))
    return pipeline, accounts, products, teams

def clean_and_merge(pipeline, accounts, products, teams):
    print("Merging datasets...")
    
    # Normalize product names: sales_pipeline has e.g. "GTXPro", products has "GTX Pro"
    # Create a normalized key for joining
    pipeline['product_key'] = pipeline['product'].str.replace(' ', '', regex=False).str.strip().str.lower()
    products['product_key'] = products['product'].str.replace(' ', '', regex=False).str.strip().str.lower()
    
    # Merge pipeline with dimensions
    df = pipeline.merge(accounts, on='account', how='left')
    df = df.merge(products, on='product_key', how='left', suffixes=('', '_prod'))
    df = df.merge(teams, on='sales_agent', how='left')
    
    # Keep consistent product name from pipeline (user's input) 
    if 'product_prod' in df.columns:
        df.drop(columns=['product_prod'], inplace=True)
    df.drop(columns=['product_key'], inplace=True, errors='ignore')

    # Convert dates to datetime
    df['engage_date'] = pd.to_datetime(df['engage_date'], dayfirst=True)
    df['close_date'] = pd.to_datetime(df['close_date'], dayfirst=True)

    # Standardize stage names
    df['deal_stage'] = df['deal_stage'].str.strip().str.title()
    
    # Fill missing close_value with 0 for deals that are not Won (i.e., Lost or Engaging)
    df['close_value'] = df['close_value'].fillna(0)
    
    # Fill missing sales_price: if product merge failed, use close_value as fallback
    df['sales_price'] = df['sales_price'].fillna(df['close_value'])
    df['sales_price'] = df['sales_price'].fillna(0)
    
    return df

def feature_engineering(df):
    print("Computing fields (revenue leakage, deal delay, discount percentage)...")
    
    # 1. Expected Revenue = suggested retail price
    df['expected_revenue'] = df['sales_price']
    
    # 2. Revenue Leakage
    # If deal is Won, leakage = expected_revenue - close_value
    # If deal is Lost, leakage = expected_revenue (entire value lost)
    # If engaging, leakage is 0 (hasn't leaked yet)
    df['revenue_leakage'] = np.where(
        df['deal_stage'] == 'Won', df['expected_revenue'] - df['close_value'],
        np.where(df['deal_stage'] == 'Lost', df['expected_revenue'], 0)
    )
    # Ensure no negative leakage (if close_value > expected_revenue, cap at 0)
    df['revenue_leakage'] = np.where(df['revenue_leakage'] < 0, 0, df['revenue_leakage'])

    # 3. Derived Leakage % — reporting metric showing gap between expected and actual
    #    NOT used as ML feature (Lost deals always show 100%, distorting model learning)
    df['derived_leakage_pct'] = np.where(
        df['expected_revenue'] > 0,
        ((df['expected_revenue'] - df['close_value']) / df['expected_revenue']) * 100,
        0
    )
    df['derived_leakage_pct'] = df['derived_leakage_pct'].clip(lower=0).fillna(0)

    # 3a. Discount Percentage — CLEAN business feature for ML
    #     Actual negotiated discount off list price
    #     Only meaningful when close_value > 0 (a price was agreed/offered)
    #     When close_value is 0 (Engaging deals, no price yet) → discount = 0
    df['discount_percentage'] = np.where(
        (df['sales_price'] > 0) & (df['close_value'] > 0),
        ((df['sales_price'] - df['close_value']) / df['sales_price']) * 100,
        0
    )
    df['discount_percentage'] = df['discount_percentage'].clip(lower=0, upper=100).fillna(0)

    # 3b. Close Ratio (how much of expected revenue is captured)
    df['close_ratio'] = np.where(
        df['expected_revenue'] > 0,
        df['close_value'] / df['expected_revenue'],
        0
    )

    # 3c. Revenue Gap % — difference between sales_price and close_value as a feature
    #     This reacts to close_value changes for ALL deals without leaking the target
    #     because both Won and Lost deals can have varying close_values
    df['revenue_gap_pct'] = np.where(
        df['sales_price'] > 0,
        ((df['sales_price'] - df['close_value']).abs() / df['sales_price']) * 100,
        0
    )
    df['revenue_gap_pct'] = df['revenue_gap_pct'].fillna(0)

    # 4. Sales Cycle Duration
    df['sales_cycle_duration'] = (df['close_date'] - df['engage_date']).dt.days
    
    # 5. Deal Delay
    # Calculate average cycle per deal stage overall
    avg_cycle = df[df['sales_cycle_duration'].notnull()].groupby('deal_stage')['sales_cycle_duration'].transform('mean')
    df['deal_delay'] = df['sales_cycle_duration'] - avg_cycle

    return df

def export_data(df, output_path):
    import time
    print(f"Exporting cleaned data to {output_path}...")
    for attempt in range(3):
        try:
            df.to_csv(output_path, index=False)
            print("Export complete!")
            return
        except PermissionError:
            if attempt < 2:
                print(f"[WARNING] File is locked by another process. Close Excel or any app using the CSV. Retrying in 3s... (attempt {attempt+1}/3)")
                time.sleep(3)
            else:
                print("[ERROR] Could not write CSV — file is still locked. Please close the program using it and re-run the pipeline.")
                raise

def export_to_sql(df, db_name="revenue_leakage.db"):
    print(f"Pushing data to SQL Database ({db_name})...")
    engine = create_engine(f"sqlite:///{db_name}")
    
    # Push main fact table
    df.to_sql('master_data_processed', con=engine, if_exists='replace', index=False)
    
    # Dimension Tables extraction and upload
    print("Extracting and pushing dimension tables...")
    
    dim_agents = df[['sales_agent', 'manager', 'regional_office']].drop_duplicates().dropna(subset=['sales_agent'])
    dim_products = df[['product', 'series', 'sales_price']].drop_duplicates().dropna(subset=['product'])
    dim_accounts = df[['account', 'sector', 'year_established', 'revenue', 'employees', 'office_location', 'subsidiary_of']].drop_duplicates().dropna(subset=['account'])
    
    dim_agents.to_sql('dim_agents', con=engine, if_exists='replace', index=False)
    dim_products.to_sql('dim_products', con=engine, if_exists='replace', index=False)
    dim_accounts.to_sql('dim_accounts', con=engine, if_exists='replace', index=False)
    
    print("Database sync complete with Star Schema integration!")

def main():
    base_dir = r"c:\Users\HP\Desktop\Revenue_Leakage\Revenue_Leakage\Dataset"
    output_file = os.path.join(base_dir, 'master_data_processed.csv')
    
    pipeline, accounts, products, teams = load_data(base_dir)
    df_merged = clean_and_merge(pipeline, accounts, products, teams)
    df_final = feature_engineering(df_merged)
    
    # Run the Machine Learning Prediction Engine purely in memory
    print("\n--- Pushing to Machine Learning Pipeline ---")
    df_fully_processed = win_prediction.train_and_predict(df_final)
    
    # Finally, export the combined Data once
    export_data(df_fully_processed, output_file)
    export_to_sql(df_fully_processed)

if __name__ == "__main__":
    main()
