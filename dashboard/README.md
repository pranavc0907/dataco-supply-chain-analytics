# Phase 6 — Power BI Dashboard Assets

Ready-to-use assets for building the 3-page interactive executive dashboard (`dataco_dashboard.pbix`) in **Power BI Desktop**:

| File | Purpose |
|------|---------|
| [`build_guide.md`](build_guide.md) | Step-by-step star-schema setup, page wireframes, visuals, slicers & checklist |
| [`dax_measures.dax`](dax_measures.dax) | Complete `_Measures` DAX library (strict order vs. line-item grain separation) + `Calendar` table |
| [`dataco_theme.json`](dataco_theme.json) | Custom executive Power BI JSON theme matching the Matplotlib chart palette |

### Dashboard Pages
1. **Executive Overview** — Headline KPI cards, monthly sales & late-rate trend (annotated with the late-2017 shift), market summary.
2. **Logistics, SLAs & Cost of Delay (PS1, PS3, PS5)** — Scheduled vs. actual days by shipping mode, Region × Mode late-rate heatmap, revenue/profit exposure.
3. **Profitability, Discounts & Order Risk (PS6, PS8, PS11)** — Gross negative profit by category, discount-band margin erosion, region bubble scatter, payment × order-status risk.

> **Note:** Because `.pbix` files are proprietary binaries, open Power BI Desktop, follow [`build_guide.md`](build_guide.md), save `dashboard/dataco_dashboard.pbix`, and export page screenshots to `dashboard/screenshots/`.
