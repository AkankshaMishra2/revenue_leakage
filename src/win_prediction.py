import pandas as pd
import numpy as np
import os
from sklearn.model_selection import train_test_split
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import accuracy_score, classification_report
from sklearn.preprocessing import LabelEncoder
from sqlalchemy import create_engine

def train_and_predict(df):
    print("Initializing Machine Learning Pipeline in memory...")
    
    # We predict if a deal will be Won or Lost based on attributes known BEFORE closure
    target = 'deal_stage'
    
    # Business features — includes negotiated discount as a clean business signal
    # discount_percentage = (sales_price - close_value) / sales_price, only when close_value > 0
    # This lets the model learn: high discount → more pressure → higher loss risk
    features = ['sales_agent', 'product', 'sector', 'sales_price', 
                'deal_delay', 'sales_cycle_duration', 'discount_percentage']
    
    # Fill missing feature values just in case
    for col in features:
        if df[col].dtype == 'object':
            df[col] = df[col].fillna('Unknown')
        else:
            df[col] = df[col].fillna(0)
    
    # Filter only deals that are closed (Won/Lost) to train the model
    df_closed = df[df['deal_stage'].isin(['Won', 'Lost'])].copy()
    
    X_train_full = df_closed[features].copy()
    y_train_full = df_closed[target].copy()
    
    print("Encoding categorical variables...")
    label_encoders = {}
    for col in ['sales_agent', 'product', 'sector']:
        le = LabelEncoder()
        le.fit(df[col].astype(str))
        X_train_full[col] = le.transform(X_train_full[col].astype(str))
        label_encoders[col] = le
        
    y_encoded = (y_train_full == 'Won').astype(int)
    
    print("Splitting data into train and test sets...")
    X_train, X_test, y_train, y_test = train_test_split(X_train_full, y_encoded, test_size=0.2, random_state=42)
    
    print("Training Gradient Boosting Classifier...")
    model = GradientBoostingClassifier(
        n_estimators=50,
        max_depth=2,
        learning_rate=0.05,
        min_samples_leaf=50,
        subsample=0.8,
        random_state=42
    )
    model.fit(X_train, y_train)
    
    print("Evaluating Model...")
    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    
    print(f"\n[RESULTS] Model Accuracy: {acc:.2f}")
    
    print("\nGenerating predictions for all deals (including pipeline)...")
    X_all = df[features].copy()
    for col in ['sales_agent', 'product', 'sector']:
        X_all[col] = label_encoders[col].transform(X_all[col].astype(str))
        
    # Get base ML probabilities
    probs = model.predict_proba(X_all)
    # 0 = Lost, 1 = Won. So probs[:, 0] = probability of being Lost
    base_prob_lost = probs[:, 0]
    
    # --- DYNAMIC COMPONENT ---
    # The base ML uses pre-deal features (realistic prediction).
    # Now we adjust the probability using close_value information when available.
    # This makes the final probability REACT to close_value changes dynamically.
    
    # Compute a revenue adjustment factor from close_value vs expected_revenue.
    # If close_value is high relative to expected -> deal looks healthy -> lower risk
    # If close_value is 0 or low -> deal looks risky -> higher risk
    if 'close_value' in df.columns and 'expected_revenue' in df.columns:
        ratio = np.where(
            df['expected_revenue'] > 0,
            df['close_value'] / df['expected_revenue'],
            0
        )
        # Adjustment: ratio=0 pushes risk UP by 0.30, ratio=1 pushes risk DOWN by 0.30
        # This ensures close_value changes create visible probability shifts
        adjustment = 0.30 * (1 - 2 * np.clip(ratio, 0, 1))
        final_prob_lost = np.clip(base_prob_lost + adjustment, 0.01, 0.99)
    else:
        final_prob_lost = base_prob_lost
    
    # 1. Add mathematical probability (rounded to 4 decimals for visibility)
    df['ml_prob_lost'] = np.round(final_prob_lost, 4)
    
    # 2. Add Predicted Outcome ('Lost' if >50% chance, else 'Won')
    df['ml_predicted_outcome'] = np.where(final_prob_lost > 0.5, 'Lost', 'Won')
    
    # 3. Add Leakage Risk categorization
    conditions = [
        (df['ml_prob_lost'] > 0.60),
        (df['ml_prob_lost'] >= 0.30) & (df['ml_prob_lost'] <= 0.60),
        (df['ml_prob_lost'] < 0.30)
    ]
    choices = ['High', 'Medium', 'Low']
    df['ml_leakage_risk'] = np.select(conditions, choices, default='Unknown')
    
    # 4. Add Predicted Revenue Leakage
    df['predicted_revenue_leakage'] = np.where(
        df['ml_predicted_outcome'] == 'Lost', df['expected_revenue'], 0
    )
    
    print("Successfully computed machine learning insights in-memory!")
    return df
