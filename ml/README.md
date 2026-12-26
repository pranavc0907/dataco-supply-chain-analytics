# Phase 5 (Optional Upgrade) — ML & Forecasting

Planned extensions once Phases 1–4 are complete:

1. **Late-Delivery Classifier (PS13)**
   - Goal: Flag orders at risk of late delivery **before** they ship.
   - Important anti-leakage rule: **Exclude** `days_for_shipping_real`, `delay_days`, `delivery_status`, `order_to_ship_days`, and `shipping_date` from model features! Only use information known at order placement (`shipping_mode`, `days_for_shipment_scheduled`, `order_region`, `market`, `category_name`, `customer_segment`, `order_month`/day-of-week, `payment_type`, `order_item_quantity`, `order_item_discount_rate`).
   - Models: Logistic Regression baseline -> Random Forest classifier.
   - Metrics: Precision, Recall, F1-score, ROC-AUC, and permutation / feature importance.
2. **Monthly Demand Forecasting (PS14)**
   - Goal: Forecast next-month units sold for top categories.
   - Approach: Time-based train/test split (no random shuffle!), seasonal naive baseline -> rolling average / Prophet or SARIMA / gradient-boosted lag features.
   - Metrics: MAE, RMSE, MAPE.

Suggested files to add later:
- `ml/01_late_delivery_model.py`
- `ml/02_demand_forecast.py`
- `ml/metrics_summary.md`
