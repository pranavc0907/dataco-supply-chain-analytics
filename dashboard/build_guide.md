# Power BI Desktop Build Guide — DataCo Global Supply Chain

Build the interactive `.pbix` in ~20–30 minutes using the pre-cleaned CSVs (or MySQL 8.0 tables), the custom theme [`dataco_theme.json`](dataco_theme.json), and the ready-to-paste measures in [`dax_measures.dax`](dax_measures.dax).

> **Note:** Power BI Desktop `.pbix` files are proprietary binaries and cannot be generated reliably without saving inside Power BI Desktop. Follow the exact steps below, save as `dashboard/dataco_dashboard.pbix`, and export screenshots of all 3 pages to `dashboard/screenshots/`.

---

## 1. Data Loading & Star Schema

1. **Get Data → Text/CSV** (or MySQL database `dataco_supply_chain`) and load:
   - `data/processed/customers.csv`
   - `data/processed/products.csv`
   - `data/processed/orders.csv`
   - `data/processed/order_items.csv`
2. In **Power Query**, verify data types:
   - `orders[order_date]` and `orders[shipping_date]` → **Date** (if timestamps are present, duplicate as Date-only column `order_date_only` for the Calendar join)
   - `order_id`, `customer_id`, `product_card_id`, `order_item_id` → **Whole Number**
   - `gross_sales`, `net_sales`, `profit`, `order_item_discount` → **Decimal Number (Currency)**
   - `is_deliverable`, `is_late`, `is_unprofitable` → **Whole Number**
3. **Model View Relationships** (all **Single** cross-filter direction):
   - `customers[customer_id]` **1 → \*** `orders[customer_id]`
   - `orders[order_id]` **1 → \*** `order_items[order_id]`
   - `products[product_card_id]` **1 → \*** `order_items[product_card_id]`
   - `'Calendar'[Date]` **1 → \*** `orders[order_date_only]` *(create `'Calendar'` using the snippet at the bottom of `dax_measures.dax` and mark it as Date Table)*
4. **Apply Theme:** *View → Themes → Browse for themes* → select `dashboard/dataco_theme.json`.
5. **Load Measures:** *Home → Enter Data* → name the empty table `_Measures` → add measures from `dashboard/dax_measures.dax` (and format `%` measures as Percentage, `$` measures as Currency).

---

## 2. Page-by-Page Layout (16:9 Canvas — 1280×720)

### Page 1 — Executive Overview
- **Top Slicer Bar:** `order_month` / `Year`, `orders[market]`, `orders[shipping_mode]`, `customers[customer_segment]`
- **KPI Card Row (6 cards):**
  - `Total Orders` (`65,752`)
  - `Net Sales` (`$33.05M`)
  - `Total Profit` (`$3.97M`)
  - `Weighted Profit Margin %` (`12.0%`)
  - `Late Delivery Rate %` (`57.3%`) — conditional red accent
  - `Fulfillment Rate %` (`44.1%`)
- **Main Visuals:**
  - *Left (60%):* **Line and Stacked Column Chart** — `Year-Month` on X-axis, `Net Sales` (columns) + `Late Delivery Rate %` (line). Add reference note annotating the **2017-10 basket-size regime shift** (3.00 → 1.02 items/order).
  - *Right (40%):* **Clustered Bar Chart** — `Net Sales` & `Total Profit` by `orders[market]`, sorted descending.
- **Bottom Table:** `orders[market]` summary showing Orders, Net Sales, Profit, Margin %, Profit/Order, and Late Rate %.

### Page 2 — Logistics, SLAs & Cost of Delay (PS1, PS3, PS5)
- **KPI Card Row (4 cards):** `Avg Scheduled Shipping Days` (`2.94`), `Avg Actual Shipping Days` (`3.50`), `Avg Delay Days` (`+0.57`), `Revenue Exposed to Late` (`$18.08M`)
- **Main Visuals:**
  - *Top Left:* **Clustered Column Chart** — `shipping_mode` on X-axis, `Avg Scheduled Shipping Days` vs. `Avg Actual Shipping Days` (shows First Class 1d vs. 2d, Second Class 2d vs. 4d).
  - *Top Right:* **Clustered Bar Chart** — `Late Delivery Rate %` by `shipping_mode` (data labels on; reference line at 57.3% avg).
  - *Bottom Left (55%):* **Matrix Heatmap** — Rows: `orders[order_region]`, Columns: `orders[shipping_mode]`, Values: `Late Delivery Rate %` with diverging color scale (teal `0%` → amber `55%` → red `100%`).
  - *Bottom Right (45%):* **Stacked Bar / Funnel Chart** — Delivery & Risk Exposure breakdown (`On-Time`, `Late`, `Cancel/Fraud`) showing `Net Sales` and `Total Profit`.

### Page 3 — Profitability, Discounts & Order Risk (PS6, PS8, PS11)
- **KPI Card Row (4 cards):** `Unprofitable Line Item %` (`18.7%`), `Gross Negative Profit` (`-$3.88M`), `Cancel & Fraud Orders` (`2,855`), `Revenue Lost (Cancel/Fraud)` (`$1.41M`)
- **Main Visuals:**
  - *Top Left:* **Clustered Bar Chart** — Top 12 `products[category_name]` by `Gross Negative Profit` (sorted worst-first).
  - *Top Right:* **Line and Clustered Column Chart** — `order_items[discount_band]` on X-axis, `Unprofitable Line Item %` (columns) + `Weighted Profit Margin %` (line).
  - *Bottom Left:* **Scatter Chart** — `orders[order_region]` detail, X: `Late Delivery Rate %`, Y: `Profit per Order`, Size: `Net Sales`, Legend: `orders[market]`.
  - *Bottom Right:* **100% Stacked Bar Chart** — `orders[payment_type]` on Y-axis, `Total Orders` split by `orders[order_status]` (highlights 100% of `CANCELED`/`SUSPECTED_FRAUD` in `TRANSFER`).

---

## 3. Publishing Checklist
- [ ] Save `.pbix` to `dashboard/dataco_dashboard.pbix`
- [ ] Verify headline KPIs match `README.md` (`65,752` orders, `$33.05M` net sales, `$3.97M` profit, `57.31%` late rate)
- [ ] Save screenshots of all 3 pages into `dashboard/screenshots/`
- [ ] Commit screenshots & reference them in root `README.md`
