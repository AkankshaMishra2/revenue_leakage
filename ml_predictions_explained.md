# How ML Predictions Are Calculated — Complete Breakdown

This document explains every ML output in the project, how it's computed, and why.

---

## The Big Picture

We have ~8,800 historical sales deals. Each deal ended as either **Won** (sale completed) or **Lost** (sale fell through). Our ML model studies patterns in Won vs Lost deals, then predicts what will happen to any deal — including ones still in the pipeline.

Think of it like a doctor who has seen 8,800 patients. After studying which symptoms led to which outcomes, the doctor can look at a new patient and say: "Based on your symptoms, there's a 73% chance of X."

---

## Step 1: What the Model Learns From (Features)

The model looks at **7 features** (inputs) to make its prediction:

| # | Feature | What It Means | Example |
|---|---------|--------------|---------|
| 1 | `sales_agent` | Who is selling | Moses Frase |
| 2 | `product` | What product is being sold | GTX Plus Basic |
| 3 | `sector` | Which industry the customer belongs to | Retail, Medical, etc. |
| 4 | `sales_price` | List price (MRP) of the product | ₹4,821 |
| 5 | `deal_delay` | How many days slower/faster this deal is compared to average | +15 days (slower) |
| 6 | `sales_cycle_duration` | Total days from first contact to deal close | 132 days |
| 7 | `discount_percentage` | How much below list price the deal was actually closed at | 6.37% |

### Why these 7?
- **Agent, Product, Sector** → Some agents win more, some products sell easier, some industries are tougher
- **Sales Price** → Expensive deals may have different risk profiles
- **Deal Delay & Cycle Duration** → Deals that drag on too long tend to fail
- **Discount Percentage** → Heavy discounting signals desperation or weak deal health

### What the model does NOT see:
- It does NOT see the `deal_stage` label during prediction (that's what it's trying to guess)
- It does NOT directly use `revenue_leakage` (that's a reporting metric, not a prediction input)

---

## Step 2: How the Model Trains (Learning Phase)

### Algorithm: Gradient Boosting Classifier

Think of it as building a team of 50 small "decision makers" (called trees), where each one learns from the mistakes of the previous ones.

**Settings used:**
| Parameter | Value | What It Does |
|-----------|-------|-------------|
| `n_estimators` | 50 | 50 small decision trees work together |
| `max_depth` | 2 | Each tree can only ask 2 questions deep (keeps it simple, avoids overfitting) |
| `learning_rate` | 0.05 | Each tree only corrects mistakes slowly (cautious learning) |
| `min_samples_leaf` | 50 | Each decision must be backed by at least 50 deals (no decisions based on tiny samples) |
| `subsample` | 0.8 | Each tree only sees 80% of data (adds randomness, prevents memorization) |
| `random_state` | 42 | Fixed seed so results are reproducible every time |

### Training Process:
1. Filter only **closed deals** (Won + Lost) — we can't learn from deals still in progress
2. Split into **80% training** and **20% testing** (random but reproducible)
3. Convert text features (agent name, product name, sector) into numbers using **Label Encoding**
   - e.g., "Moses Frase" → 15, "Darcel Schlecht" → 7
4. Train the 50-tree team on the 80% training data
5. Test on the 20% held-out data → **Accuracy: 84%**

---

## Step 3: How Each Prediction Output Is Calculated

### Output 1: `ml_prob_lost` (Probability of Losing)

**What it is:** A number between 0 and 1 representing how likely the deal is to be Lost.

**How it's calculated — Two components:**

#### Component A: Base ML Probability
The trained model looks at a deal's 7 features and outputs a raw probability.
```
Example: Deal with agent=Moses, product=GTX Pro, sector=Retail, 
         sales_price=4821, deal_delay=5, cycle=120, discount=6%
         
         Model internally calculates → base_prob_lost = 0.07 (7% chance of losing)
```

#### Component B: Dynamic Adjustment (Business Logic Layer)
On top of the base ML probability, we apply a **revenue adjustment** based on how the deal's close_value compares to the expected_revenue:

```
ratio = close_value / expected_revenue

If ratio = 1.0 (full price paid)     → adjustment = -0.30 (risk goes DOWN)
If ratio = 0.5 (half price)          → adjustment =  0.00 (no change) 
If ratio = 0.0 (nothing paid)        → adjustment = +0.30 (risk goes UP)

Formula: adjustment = 0.30 × (1 - 2 × ratio)
```

#### Final Probability:
```
ml_prob_lost = base_prob_lost + adjustment

Example (healthy deal):  0.07 + (-0.06) = 0.01  → 1% risk
Example (bad deal):      0.07 + (+0.27) = 0.34  → 34% risk
```

The final value is capped between **0.01 and 0.99** (never exactly 0 or 1).

---

### Output 2: `ml_predicted_outcome` (Won or Lost)

**What it is:** A simple label — "Won" or "Lost"

**How it's calculated:**
```
If ml_prob_lost > 0.50 → Predicted "Lost"
If ml_prob_lost ≤ 0.50 → Predicted "Won"
```

**The 0.50 threshold** is the decision boundary. Think of it as a coin flip — if the model is more than 50% sure the deal will be Lost, it calls it Lost. Otherwise, it calls it Won.

**Why a deal can be actually Lost but predicted Won:**
The model is 84% accurate, not 100%. About 16% of deals will be misclassified. If a Lost deal's features (agent, product, sector) closely resemble Won deals in the training data, the model may lean toward Won. This is normal for any ML system.

---

### Output 3: `ml_leakage_risk` (High / Medium / Low)

**What it is:** A business-friendly risk category

**How it's calculated:**
```
If ml_prob_lost > 0.60        → "High" risk    🔴
If ml_prob_lost 0.30 to 0.60  → "Medium" risk  🟡
If ml_prob_lost < 0.30        → "Low" risk     🟢
```

**Why these thresholds?**
- **High (>60%):** More likely to lose than win — needs immediate attention
- **Medium (30-60%):** Uncertain territory — worth monitoring closely
- **Low (<30%):** Model is fairly confident this deal will close successfully

---

### Output 4: `predicted_revenue_leakage` (Dollar Amount at Risk)

**What it is:** How much money could be lost if this deal fails

**How it's calculated:**
```
If ml_predicted_outcome = "Lost" → predicted_revenue_leakage = expected_revenue
If ml_predicted_outcome = "Won"  → predicted_revenue_leakage = 0
```

**Logic:** If the model predicts a deal will be Lost, the entire expected revenue from that deal is "at risk." If the model predicts Won, there's no predicted leakage (though there may still be actual leakage from discounting).

---

## Step 4: End-to-End Example

Let's trace one deal through the entire pipeline:

### Deal: GTX Pro sold by Darcel Schlecht to Isdom (Medical sector)

**Raw inputs:**
- sales_price = ₹4,821 (list price)
- close_value = ₹4,514 (what customer actually paid)
- engage_date = Oct 25, 2016
- close_date = Mar 11, 2017

**Feature Engineering (ETL computes):**
- discount_percentage = (4821 - 4514) / 4821 × 100 = **6.37%**
- sales_cycle_duration = 137 days
- deal_delay = 137 - avg_for_won_deals = **~85 days above average**

**ML Prediction:**
1. Model sees: agent=Darcel, product=GTX Pro, sector=Medical, price=4821, delay=85, cycle=137, discount=6.37%
2. Base probability from model → ~0.07
3. Revenue ratio = 4514/4821 = 0.936
4. Adjustment = 0.30 × (1 - 2 × 0.936) = 0.30 × (-0.872) = -0.26
5. Final ml_prob_lost = 0.07 + (-0.26) = **0.01** (capped at 0.01)

**Final Outputs:**
| Output | Value | Meaning |
|--------|-------|---------|
| `ml_prob_lost` | 0.01 | Only 1% chance of losing |
| `ml_predicted_outcome` | Won | Model predicts success |
| `ml_leakage_risk` | Low | Minimal risk |
| `predicted_revenue_leakage` | ₹0 | No predicted leakage |

---

## Step 5: What Makes the Model React (Dynamic Behavior)

If someone edits the `close_value` of the above deal from ₹4,514 → ₹10:

**Recomputed features:**
- discount_percentage = (4821 - 10) / 4821 × 100 = **99.79%** (extreme!)
- revenue ratio = 10 / 4821 = 0.002

**New ML Prediction:**
1. Model sees the same deal but with discount=99.79% → base probability shifts higher
2. Adjustment = 0.30 × (1 - 2 × 0.002) = 0.30 × 0.996 = **+0.30**
3. Final ml_prob_lost jumps from 0.01 to **~0.37**

**Result:** Risk correctly moves from Low → Medium. The model reacts in the **right direction** — worse deal = higher risk.

---

## Summary: The Four ML Columns at a Glance

| Column | Type | Range | Meaning |
|--------|------|-------|---------|
| `ml_prob_lost` | Decimal | 0.01 – 0.99 | Mathematical probability of the deal being Lost |
| `ml_predicted_outcome` | Text | Won / Lost | Binary prediction based on 50% threshold |
| `ml_leakage_risk` | Text | High / Medium / Low | Business-friendly risk bucket |
| `predicted_revenue_leakage` | Number | 0 or expected_revenue | Dollar amount at risk if predicted Lost |

---

## Interview-Ready Answers

**Q: "What algorithm did you use and why?"**
> Gradient Boosting Classifier — it builds an ensemble of small decision trees, where each tree corrects the errors of the previous ones. It's strong for tabular business data, handles mixed feature types well, and doesn't require feature scaling.

**Q: "Why not use a neural network or deep learning?"**
> Our dataset has ~8,800 rows and 7 features. Deep learning excels with millions of rows and unstructured data (images, text). For structured tabular data of this size, Gradient Boosting consistently outperforms neural networks and is much more interpretable.

**Q: "What is your model accuracy and what does it mean?"**
> 84% on a held-out 20% test set. This means for every 100 deals the model hasn't seen before, it correctly predicts 84 of them. The remaining 16% are misclassifications — deals predicted Won that were actually Lost, or vice versa.

**Q: "Why does the model sometimes predict Won for a Lost deal?"**
> The model predicts based on patterns in features, not labels. If a Lost deal has features (agent, product, sector, discount) that closely resemble Won deals in the training data, the model leans toward Won. No model is 100% accurate — 84% means ~16% will be misclassified. The important thing is that the overall predictions are reliable and the model reacts logically to changes.

**Q: "How does discount affect the prediction?"**
> Discount percentage is one of the 7 input features. The model learned during training that deals with higher discounts are more likely to be Lost. When you increase the discount (by lowering close_value), the model's probability of loss increases. This is the core business logic — heavy discounting signals deal pressure.
