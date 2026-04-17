# Why We Made These 5 Changes — Explained Simply

This document explains the five changes we made to fix how the ML model understands "discount" and predicts deal risk.

---

## Fix 1: Renamed the old "discount_percentage" → "derived_leakage_pct"

**What was happening:**
The column called `discount_percentage` was never a real discount. It was calculated as:
> "How much money was lost compared to what we expected to make?"

For a Lost deal (where close_value = 0), this always came out as 100%. But a Lost deal isn't a "100% discount" — it's simply a deal that never happened. Calling it "discount" was misleading.

**What we did:**
We renamed this column to `derived_leakage_pct` (derived leakage percentage). The math stays the same — it's still useful for reporting — but the name now honestly reflects what it actually measures: leakage, not discount.

**Why it matters:**
If someone in an interview or meeting asks "what does discount_percentage mean?", you can now answer clearly. The old name would've caused confusion because it mixed up two different business concepts.

---

## Fix 2: Created a clean "discount_percentage" (actual business discount)

**What was happening:**
There was no column that represented a true business discount — the negotiated difference between the list price and what the customer actually paid.

**What we did:**
We created a new, clean `discount_percentage` that means:
> "How much below list price was this deal closed at?"

Formula: `(list_price - close_value) / list_price × 100`

But with one important rule: **this only kicks in when a price actually exists** (close_value > 0). If no price was agreed (like a deal still in the pipeline), discount is set to 0 — because you can't have a discount on a deal that hasn't been priced yet.

**Why it matters:**
This column now represents something a real salesperson would understand: "We listed it at ₹5,000, sold it at ₹4,000 — that's a 20% discount." Simple, clean, and honest.

---

## Fix 3: Added clean discount_percentage as an ML model feature

**What was happening:**
The ML model was trained on these features: sales_agent, product, sector, sales_price, deal_delay, sales_cycle_duration. Notice — **none of these react to how much discount was given**. So even if a deal had a 99% discount (aka they're practically giving it away), the model had no idea. It would still happily predict "Won, Low Risk."

**What we did:**
We added `discount_percentage` (the clean version from Fix #2) to the model's feature list. Now the model can learn during training:
- Low discount → deal is healthy → likely Won
- High discount → something is wrong → more likely Lost

**Why it matters:**
This is the single most important fix. Without this, the model was essentially blind to the deal's commercial health. It's like asking a doctor to diagnose a patient but not telling them the patient's temperature — they might still guess right sometimes, but they're missing a critical vital sign.

---

## Fix 4: Retrained the model with the corrected feature setup

**What was happening:**
The old model was trained without ever seeing discount information. Its internal "brain" didn't know that heavy discounting signals trouble.

**What we did:**
We re-ran the entire pipeline (ETL → Feature Engineering → ML Training → Export) so the model is freshly trained on the updated, corrected features including the clean discount signal.

**Why it matters:**
A model is only as good as what it learned from. If it never saw discount data during training, it can't use it during prediction. By retraining, the model now has discount baked into its decision-making.

---

## Fix 5: The extreme test should now work logically

**What was happening:**
When you tested an extreme case (e.g., close_value = 10 on a ₹5,000 product), the model still predicted "Won" with "Low Risk." This made the ML look unreliable, even though the pipeline was technically working.

**What should happen now:**
With the clean discount as a feature:
- close_value = 10 on a ₹5,000 product → discount_percentage = 99.8%
- The model sees 99.8% discount → learned from training that this is abnormal → pushes probability of loss way up
- Result: ML prediction shifts toward "Lost" with "High Risk"

**Why it matters:**
This is what the client calls "Layer 3 — business logic quality." The model now doesn't just produce numbers that move (dynamic) — it produces numbers that move **in the right direction** (logical). When a deal gets worse, risk goes up. When a deal is healthy, risk stays low. That's the standard for a believable ML system.

---

## Summary Table

| # | What Changed | One-Line Reason |
|---|-------------|-----------------|
| 1 | Old discount renamed to `derived_leakage_pct` | Honest naming — it measures leakage, not discount |
| 2 | New clean `discount_percentage` created | Real business discount off list price |
| 3 | Clean discount added as ML feature | Model can now "see" deal health |
| 4 | Model retrained with updated features | Model now "knows" discount matters |
| 5 | Extreme test should make sense | Risk goes up when deal gets worse |
