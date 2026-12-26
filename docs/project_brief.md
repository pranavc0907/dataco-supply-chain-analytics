# Phase 0 — Project Brief

## Problem Brief

DataCo wants to reduce late deliveries and protect profit across its global markets. While sales span multiple continents, regions, product categories, and shipping tiers, persistent delivery delays, margin-eroding discounts, and high-risk orders (cancellations, holds, and suspected fraud) threaten both customer trust and net profitability. This project diagnoses the root causes behind late deliveries, shipping-mode trade-offs, unprofitable products, regional profit gaps, and order-status risk using normalized MySQL analysis and reproducible Python KPI/visualization pipelines—delivering prioritized, quantified recommendations for operations and commercial teams.

## Selected Core Problem Statements

1. **PS1 — Late Delivery Root Causes (Delivery & Logistics)**
   Which regions, shipping modes, and categories drive the most late deliveries (both volume and rate)?
2. **PS3 — Shipping Mode Performance (Delivery & Logistics)**
   Is First Class actually faster and more reliable than Standard Class (and Second Class / Same Day), and does its performance justify its promised SLA?
3. **PS5 — Cost of Delay (Profit & Revenue)**
   How much net revenue and profit are tied to late deliveries vs. cancelled/suspected-fraud orders?
4. **PS6 — Unprofitable Products (Profit & Revenue)**
   Which categories and products generate negative profit, and why (discount depth, order status, or category economics)?
5. **PS8 — Market and Region Comparison (Customers & Markets)**
   Which markets and regions are the most profitable and reliable, and which are the most problematic (high sales but poor margin or high delay rate)?
6. **PS11 — Order Status and Fraud (Operations & Risk)**
   What share of orders are `CANCELED`, `SUSPECTED_FRAUD`, `ON_HOLD`, or `PAYMENT_REVIEW`, and where do they concentrate by market, region, shipping mode, and category?

## Analytical Guardrails (Grain & Metric Definitions)

Because DataCo's raw CSV is at the **order line-item** grain (`order_item_id`), mixing grains causes double-counting. All SQL and Python analyses strictly follow these definitions:

| Metric | Grain | Formula / Rule |
|--------|-------|----------------|
| **Deliverable (Shipped) Orders** | Order or Item | Exclude `CANCELED` and `SUSPECTED_FRAUD` (and `Delivery Status = 'Shipping canceled'`) when computing on-time / late-delivery rates. |
| **Is Late (`is_late`)** | Item / Order | `1` if `delivery_status = 'Late delivery'` (or `delay_days > 0` among deliverable rows); verify agreement with `late_delivery_risk`. |
| **On-Time Delivery Rate (OTD%)** | Deliverable | `COUNT(not late) / COUNT(deliverable) * 100` (includes `Shipping on time` and `Advance shipping`). |
| **Late Delivery Rate (%)** | Deliverable | `COUNT(late) / COUNT(deliverable) * 100`. |
| **Fulfillment Rate (%)** | All Orders | `COUNT(DISTINCT order_id WHERE order_status IN ('COMPLETE', 'CLOSED')) / COUNT(DISTINCT order_id) * 100`. |
| **Delay Days (`delay_days`)** | Item / Order | `days_for_shipping_real - days_for_shipment_scheduled` (positive = late, 0 = on time, negative = early). |
| **Order-to-Ship Days (`order_to_ship_days`)** | Item / Order | `(shipping_date - order_date)` in fractional days (timestamp delta). |
| **Net Revenue (`order_item_total`)** | Line Item | Sales **after** discount (note: `sales` is gross before discount; `sales_per_customer` equals `order_item_total`). |
| **Profit (`order_profit_per_order`)** | Line Item | Line-item profit (note: `benefit_per_order` equals `order_profit_per_order`). |
| **Profit Margin (`profit_margin`)** | Line Item / Segment | `order_profit_per_order / NULLIF(order_item_total, 0)` (aggregate margin = `SUM(profit) / SUM(net_revenue)` — never average row margins!). |
| **Profit per Order** | Order | `SUM(order_profit_per_order) / COUNT(DISTINCT order_id)`. |
| **Revenue / Profit at Risk (Late)** | Deliverable | Sum of `order_item_total` / `order_profit_per_order` on late deliverable items (framed as *revenue exposed to late delivery*, not assumed 100% lost). |
| **Revenue / Profit Lost (Cancelled/Fraud)** | Order | Sum of `order_item_total` / `order_profit_per_order` on `CANCELED` and `SUSPECTED_FRAUD` orders (reported separately from late deliveries). |

## Optional Extensions

- **Phase 5 (`ml/`):** Late-delivery classification (Logistic Regression, Random Forest) and monthly demand forecasting.
- **Phase 6 (`dashboard/`):** Power BI dashboard (Executive KPIs, Logistics & Delays, Profit & Categories) and portfolio write-up.
