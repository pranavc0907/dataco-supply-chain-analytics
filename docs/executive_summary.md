# Executive Summary — DataCo Global Supply Chain Analytics

## Context & Objective
Analysis of **65,752 unique orders** (**180,519 line items**) across **2015-01-01 to 2018-01-31** spanning **5 global markets** and **23 regions**. The goal was to diagnose late-delivery root causes, shipping-mode SLA reliability, cost of delay, margin leakage, regional performance, and order-status risk—translating findings into quantified recommendations.

## Headline KPIs

| KPI | Value | Analytical Note |
|-----|-------|-----------------|
| Total Orders / Line Items | **65,752** / **180,519** | 37 months (`2015-01` to `2018-01`) |
| Gross / Net Sales | **$36.78M** / **$33.05M** | Net sales = `order_item_total` after discount |
| Total Profit | **$3.97M** | Weighted profit margin: **12.00%** |
| Profit per Order | **$60.33** | Order grain (`SUM(profit) / COUNT(orders)`) |
| On-Time Delivery Rate (OTD%) | **42.69%** | 26,849 of 62,897 deliverable orders |
| Late Delivery Rate (%) | **57.31%** | 36,048 late deliverable orders |
| Fulfillment Rate (%) | **44.05%** | `COMPLETE` (21,716) + `CLOSED` (7,249) |
| Avg Scheduled / Actual Shipping | **2.94d** / **3.50d** | Avg delay: **+0.57 days** (p50 = +1.0d, p95 = +3.0d) |
| Revenue Exposed to Late Orders | **$18.08M** (54.7%) | **$2.14M** profit exposed (not 100% lost) |
| Revenue Lost (Cancel / Fraud) | **$1.41M** (4.3%) | **$160.5K** profit lost (2,855 orders) |
| Unprofitable Line Items | **18.71%** | **-$3.88M** gross negative profit across loss rows |

## Top 3 Findings
1. **Chronic Late Deliveries Are Driven by Unrealistic Tier SLAs, Not Geography (PS1 & PS3):** Late rates cluster tightly across every market (**56.6%–57.7%**) and customer segment (**57.2%–57.7%**), but swing wildly by **shipping mode**. **First Class misses SLA 100.0% of the time** (scheduled 1.0d vs. actual 2.0d), and **Second Class misses 80.0%** (scheduled 2.0d vs. actual 4.0d). Yet First Class is *faster* than Standard (2.0d vs. 3.99d) and generates the highest profit per order (**$63.81**).
2. **Margin Leakage Inside Profitable Categories Dwarfs Net Loss Products (PS5 & PS6):** **$18.08M** (54.7% of net sales) is exposed to late deliveries, and **18.71%** of all line items lose money—accumulating **-$3.88M** in gross negative profit (nearly matching DataCo's entire **$3.97M** net profit). Only **3 products** have negative net total profit (led by *SOLE E35 Elliptical*, **-$965**), while high-volume categories like *Fishing* (**-$729K** gross loss) and *Cleats* (**-$453K**) drive the dollar leak. Discounting reduces weighted margin from **13.09%** (`0%` discount) to **11.65%** (`21%+`).
3. **Payment Type Concentrates 100% of Order Risk; Pacific Asia Lags on Profit/Order (PS8 & PS11):** **100%** of `CANCELED` (**1,367**) and `SUSPECTED_FRAUD` (**1,488**) orders occur on **`TRANSFER`** payments (**15.79%** combined cancel/fraud rate). Meanwhile, **Pacific Asia** generates **$7.43M** net sales but delivers the lowest margin (**11.54%**) and profit per order (**$48.80**, **25.8% below** USCA's **$65.78**).

## Prioritized Action Plan

| Priority | Action | Target Segment | Expected Impact | Effort |
|----------|--------|----------------|-----------------|--------|
| **1** | Recalibrate promised SLA windows (First Class 1d → 2d; Second Class 2d → 4d) or cut 1–2d warehouse dispatch lag | First & Second Class (21,858 deliverable orders) | Cuts SLA-miss rate from **57.3%** to **~26.5%** (SLA alignment) or protects **19,405** late orders | Low–Med |
| **2** | Enforce pre-fulfillment verification / 2-step approval on `TRANSFER` orders | `TRANSFER` (18,077 orders; 15.8% cancel/fraud) | Screens **100%** of cancel/fraud risk (**$1.41M** revenue / **$160.5K** profit) before shipping | Low |
| **3** | Audit negative-profit rows in top 5 categories & tighten `>15%` discount caps | *Fishing*, *Cleats*, *Camping & Hiking*, *Cardio*, *Water Sports* | Cutting loss rows by just **10%** recovers **~$388K** gross profit | Med |
| **4** | Diagnose basket size / unit economics in Pacific Asia & Western Europe | Pacific Asia (`$48.80`/order), Western Europe (`58.4%` late) | Lifting Pacific Asia to global avg profit/order (**$60.33**) adds **~$203K** profit | Med–High |

## Key Limitations & Data Notes
- **Basket-size regime shift (late 2017):** From `2015-01` to `2017-09`, orders averaged **3.00 items/order** (`~$930K–$1.03M/mo`). In `2017-10` to `2018-01`, orders rose +22% (`~2,100/mo`) while items/order dropped to **1.02**, pushing monthly sales down to **$298K** in Jan 2018.
- **Deterministic payment–status coupling:** In this dataset, `TRANSFER` holds 100% of `CANCELED` and `SUSPECTED_FRAUD`, `DEBIT` holds 100% of `ON_HOLD` (3,624), `PAYMENT` holds 100% of `PAYMENT_REVIEW` (704), and `CASH` is 100% `CLOSED` (7,249). Validate whether this reflects real gateway workflows before deploying production fraud rules.
- **Exposed vs. lost revenue:** Late-order revenue (**$18.08M**) is *exposed* to churn/refund risk, not assumed 100% lost.
