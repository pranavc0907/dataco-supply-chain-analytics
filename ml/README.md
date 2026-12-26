# Phase 5 — Machine Learning & Demand Forecasting

Completed scikit-learn extensions built strictly on pre-shipment / non-leaking features with chronological splits:

| File | Purpose | Headline Result |
|------|---------|-----------------|
| [`01_late_delivery_model.py`](01_late_delivery_model.py) | Order-level late-delivery classifier (Baseline, Logistic Regression, Random Forest, HistGradientBoosting) | **Random Forest ROC-AUC = 0.777** (Precision 89.7%); uncovered hard `12:00` noon cutoff on `Same Day` orders |
| [`02_demand_forecast.py`](02_demand_forecast.py) | 6-month recursive demand forecast (Seasonal Naive, 3-Mo Rolling Mean, Ridge Lag Model) | **Ridge Lag MAPE = 4.87%** on Total Portfolio; winning models **3.97%–5.02% MAPE** across top 5 categories |
| [`metrics_summary.md`](metrics_summary.md) | Full metric tables, anti-leakage rules, `Same Day` cutoff discovery & late-2017 catalog shift note | Charts saved to `outputs/charts/11_*.png` and `12_*.png` |

### Run Phase 5
```bash
pip install scikit-learn
python ml/01_late_delivery_model.py
python ml/02_demand_forecast.py
```
