# Phase 5 ML — Metrics Summary & Key Findings

Both scripts run cleanly against `data/processed/` with **strict anti-leakage hygiene** and **chronological train/test splits** (no random shuffling).

---

## 1. Late-Delivery Risk Classifier (`ml/01_late_delivery_model.py`)

- **Grain & Target:** `orders` table filtered to deliverable orders (`62,897` orders; `57.31%` late). `CANCELED` and `SUSPECTED_FRAUD` are excluded.
- **Anti-Leakage Rule:** Strictly excludes `days_for_shipping_real`, `delay_days`, `delivery_status`, `late_delivery_risk`, `order_to_ship_days`, `shipping_date`, and `order_status`. Only information known at order placement is used.
- **Chronological 80/20 Split:**
  - Train: `50,317` orders (`2015-01-01` → `2017-07-10`)
  - Test: `12,580` orders (`2017-07-10` → `2018-01-31`)

### Holdout Metrics

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|-------|----------|-----------|--------|----|---------|
| Majority Baseline | 0.5745 | 0.5745 | 1.0000 | 0.7297 | 0.5000 |
| Logistic Regression | 0.7041 | 0.8911 | 0.5524 | 0.6820 | 0.7511 |
| HistGradientBoosting | 0.7120 | 0.8279 | 0.6296 | 0.7152 | 0.7750 |
| **Random Forest (Best)** | **0.7250** | **0.8971** | **0.5889** | **0.7111** | **0.7772** |

**Regime-Shift Stability Check (Random Forest):**
- Test slice *before* `2017-10-01` (`4,537` orders): **ROC-AUC = 0.7737**
- Test slice *from* `2017-10-01` (`8,043` orders): **ROC-AUC = 0.7789**

### Top 5 Pre-Shipment Features (Permutation Importance on ROC-AUC)

| Rank | Feature | Mean AUC Drop | Std |
|------|---------|---------------|-----|
| 1 | `shipping_mode` | 0.1660 | 0.0021 |
| 2 | `order_hour` | 0.0417 | 0.0017 |
| 3 | `days_for_shipment_scheduled` | 0.0075 | 0.0022 |
| 4 | `order_region` | 0.0034 | 0.0013 |
| 5 | `payment_type` | 0.0022 | 0.0007 |

### New Business Discovery from ML
Investigating why `order_hour` ranked #2 uncovered a **hard 12:00 noon dispatch cutoff on `Same Day` orders** (`3,407` deliverable orders):
- Placed `00:00–11:59` (`hour < 12`): **0.0% late**
- Placed `12:00–23:59` (`hour >= 12`): **100.0% late**

**Actionable Fix:** Hide or gate the *Same Day* shipping option after `11:59` (or clearly promise *Next Day* dispatch for afternoon orders) to eliminate 100% of afternoon `Same Day` SLA misses.

![Late-Delivery Classifier Evaluation](../outputs/charts/11_ml_late_delivery_eval.png)

---

## 2. Monthly Demand Forecasting (`ml/02_demand_forecast.py`)

### Critical Data-Quality Finding (Catalog Regime Shift)
From **`2017-10` onward**, DataCo's product catalog switches abruptly:
- Historical top 5 categories (`Cleats`, `Women's Apparel`, `Indoor/Outdoor Games`, `Cardio Equipment`, `Shop By Sport`) drop to **0 units** in `2017-11` through `2018-01`.
- They are replaced by 31 other categories (led by `Video Games`, `Children's Clothing`, `Women's Clothing`, `Cameras`, `Toys`) at `1.02` items/order.

To avoid meaningless errors against zeros, evaluation runs on a clean chronological split **inside the stable catalog regime**:
- **Train:** `2015-01` → `2017-03` (`27` months)
- **Test:** `2017-04` → `2017-09` (`6` months)
- **Shaded Callout:** `2017-10` → `2018-01` (catalog shift)

### Holdout Metrics (6-Month Recursive Forecast)

| Series | Seasonal Naive (lag-12) MAPE | 3-Mo Rolling Mean MAPE | Ridge Lag Model MAPE | Winner (Lowest MAPE) |
|--------|------------------------------|------------------------|----------------------|----------------------|
| **Total Portfolio** | 5.19% (MAE 555.7) | 5.71% (MAE 605.1) | **4.87% (MAE 518.3)** | Ridge Lag Model |
| **Cleats** | 5.23% (MAE 109.5) | **5.02% (MAE 105.4)** | 5.81% (MAE 120.0) | 3-Mo Rolling Mean |
| **Women's Apparel** | 4.76% (MAE 89.0) | 7.08% (MAE 128.4) | **3.97% (MAE 71.7)** | Ridge Lag Model |
| **Indoor/Outdoor Games** | 5.06% (MAE 86.8) | 4.96% (MAE 81.3) | **4.73% (MAE 79.3)** | Ridge Lag Model |
| **Cardio Equipment** | **4.54% (MAE 48.5)** | 7.77% (MAE 82.9) | 5.17% (MAE 55.1) | Seasonal Naive (lag-12) |
| **Shop By Sport** | 5.66% (MAE 56.7) | 6.13% (MAE 62.0) | **4.45% (MAE 44.8)** | Ridge Lag Model |

All winning models achieve **< 5.1% MAPE** across the 6-month holdout (`3.97%–5.02%`).

![Monthly Demand Forecast](../outputs/charts/12_ml_demand_forecast.png)
