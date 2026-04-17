"""
EXTREME TEST: Verify Layer 3 business logic quality.
When a deal gets objectively worse, does the ML model push risk UP?
"""
import pandas as pd
import numpy as np
import win_prediction

# Load the processed data
df = pd.read_csv(r'c:\Users\HP\Desktop\Revenue_Leakage\Revenue_Leakage\Dataset\master_data_processed.csv')

# Pick a Won deal to test with
test_idx = df[df['deal_stage'] == 'Won'].index[0]
original_close = df.loc[test_idx, 'close_value']
original_price = df.loc[test_idx, 'sales_price']
product_name = df.loc[test_idx, 'product']

print('=' * 60)
print('EXTREME TEST: Does risk go UP when deal gets worse?')
print('=' * 60)

# --- BEFORE (original values) ---
print(f'\nDeal: {product_name} (row index {test_idx})')
print(f'Original values: close_value={original_close}, sales_price={original_price}')
disc_before = df.loc[test_idx, 'discount_percentage']
prob_before = df.loc[test_idx, 'ml_prob_lost']
risk_before = df.loc[test_idx, 'ml_leakage_risk']
pred_before = df.loc[test_idx, 'ml_predicted_outcome']
print(f'  discount_percentage  = {disc_before:.2f}%')
print(f'  ml_prob_lost         = {prob_before}')
print(f'  ml_leakage_risk      = {risk_before}')
print(f'  ml_predicted_outcome = {pred_before}')

# --- AFTER (make deal extremely worse: close_value = 10) ---
df_test = df.copy()
df_test.loc[test_idx, 'close_value'] = 10

# Recompute features exactly like app.py does on upload
df_test['derived_leakage_pct'] = np.where(
    df_test['expected_revenue'] > 0,
    ((df_test['expected_revenue'] - df_test['close_value']) / df_test['expected_revenue']) * 100, 0
)
df_test['discount_percentage'] = np.where(
    (df_test['sales_price'] > 0) & (df_test['close_value'] > 0),
    ((df_test['sales_price'] - df_test['close_value']) / df_test['sales_price']) * 100, 0
)
df_test['discount_percentage'] = df_test['discount_percentage'].clip(lower=0, upper=100).fillna(0)
df_test['close_ratio'] = np.where(
    df_test['expected_revenue'] > 0, df_test['close_value'] / df_test['expected_revenue'], 0
)
df_test['revenue_leakage'] = np.where(
    df_test['deal_stage'] == 'Won', df_test['expected_revenue'] - df_test['close_value'],
    np.where(df_test['deal_stage'] == 'Lost', df_test['expected_revenue'], 0)
)
df_test['revenue_leakage'] = np.where(df_test['revenue_leakage'] < 0, 0, df_test['revenue_leakage'])

# Drop old ML cols and re-run ML
for col in ['ml_prob_lost', 'ml_predicted_outcome', 'ml_leakage_risk', 'predicted_revenue_leakage']:
    if col in df_test.columns:
        df_test = df_test.drop(columns=[col])

df_test = win_prediction.train_and_predict(df_test)

disc_after = df_test.loc[test_idx, 'discount_percentage']
prob_after = df_test.loc[test_idx, 'ml_prob_lost']
risk_after = df_test.loc[test_idx, 'ml_leakage_risk']
pred_after = df_test.loc[test_idx, 'ml_predicted_outcome']

print(f'\n--- AFTER changing close_value to 10 ---')
print(f'  close_value          = {df_test.loc[test_idx, "close_value"]}')
print(f'  discount_percentage  = {disc_after:.2f}%')
print(f'  ml_prob_lost         = {prob_after}')
print(f'  ml_leakage_risk      = {risk_after}')
print(f'  ml_predicted_outcome = {pred_after}')

# --- VERDICT ---
print('\n' + '=' * 60)
print('COMPARISON:')
print(f'  discount:  {disc_before:.2f}% --> {disc_after:.2f}%')
print(f'  prob_lost: {prob_before}   --> {prob_after}')
print(f'  risk:      {risk_before}       --> {risk_after}')
print(f'  predicted: {pred_before}       --> {pred_after}')
print()
if prob_after > prob_before:
    print('PASS: Risk went UP when deal got worse')
    print('Layer 3 (Business Logic Quality) is now WORKING')
else:
    print('FAIL: Risk did NOT increase when deal got worse')
    print('Layer 3 still needs investigation')
print('=' * 60)
