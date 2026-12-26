# Phase 6 (Optional Upgrade) — Power BI Dashboard & Publishing

Planned deliverables once Phases 1–4 are complete:

## Power BI Dashboard (`dataco_dashboard.pbix`)
Connect directly to the normalized MySQL tables (`customers`, `products`, `orders`, `order_items`) or the CSVs in `data/processed/`.

1. **Page 1 — Executive Overview**
   - KPI cards: Total Orders, Net Sales, Total Profit, Profit Margin %, OTD%, Late Rate %, Fulfillment %.
   - Filters: Market, Region, Year/Month, Customer Segment, Shipping Mode.
   - Monthly revenue & late-rate trend visual.
2. **Page 2 — Logistics & Delays (PS1, PS3, PS5)**
   - Scheduled vs. actual shipping days by mode.
   - Region × Shipping Mode late-rate matrix/heatmap.
   - Revenue/profit exposed to late deliveries vs. canceled/fraud orders.
3. **Page 3 — Profit, Categories & Risk (PS6, PS8, PS11)**
   - Unprofitable categories & products table (sorted by gross loss).
   - Margin vs. discount-band chart.
   - Region scatter plot (Late Rate vs. Profit Margin) + Order status / fraud breakdown by payment type.

## Publishing Checklist
- Save screenshots of all 3 dashboard pages in `dashboard/screenshots/`.
- Embed key chart & dashboard images in the root `README.md`.
- Add concise case study (Problem -> Method -> Findings -> Impact) to portfolio site, CV, and LinkedIn post.
