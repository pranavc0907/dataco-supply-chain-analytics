# Complete Project Guide — DataCo Global Supply Chain Analytics

**Project Location:** `C:\Users\pc200\dataco-supply-chain-analytics\`

This guide explains **where every file lives**, **what each file does**, **why key analytical decisions were made**, **what the real data revealed**, and **how to run, verify, or present the project**.

---

## 1. Folder & File Map (Where Everything Is)

```text
C:\Users\pc200\dataco-supply-chain-analytics\
│
├── README.md                          # Portfolio landing page (problem, stack, KPIs, charts)
├── requirements.txt                   # Python libraries needed to run the pipeline
├── .env.example                       # Template for raw data path & MySQL credentials
├── .gitignore                         # Keeps large CSVs and .env secrets out of Git
│
├── data/                              # (.gitignored — stays local on your PC)
│   ├── raw/
│   │   ├── DataCoSupplyChainDataset.csv       # Main dataset (180,519 rows x 53 cols, 95.9 MB)
│   │   ├── DescriptionDataCoSupplyChain.csv   # Official column descriptions
│   │   └── tokenized_access_logs.csv          # Web access logs (not used in Phases 1–4)
│   └── processed/
│       ├── dataco_cleaned.csv         # Cleaned master dataset with engineered features
│       ├── customers.csv              # Normalized customers table (20,652 rows)
│       ├── products.csv               # Normalized products table (118 rows)
│       ├── orders.csv                 # Normalized orders table (65,752 rows)
│       └── order_items.csv            # Normalized order_items table (180,519 rows)
│
├── src/                               # Python pipeline (run in numeric order)
│   ├── __init__.py                    # Marks src as a Python package
│   ├── config.py                      # Central file paths, .env settings, status constants
│   ├── 01_data_prep.py                # Phase 1: Profile, clean, engineer features, split tables
│   ├── 02_load_mysql.py               # Phase 1: Bulk-load the 4 normalized CSVs into MySQL
│   ├── 03_kpi_and_eda.py              # Phase 3: KPIs, segments, NumPy percentiles/outliers, MoM
│   └── 04_visualizations.py           # Phase 3: Generates 10 annotated Matplotlib charts
│
├── sql/                               # Pure MySQL 8.0+ scripts
│   ├── 01_schema_and_load.sql         # DDL for customers, products, orders, order_items + indexes
│   ├── 02_analysis.sql                # Phase 2: All 6 problem statements + Q0 & Q7 (with insights)
│   └── results/
│       └── README.md                  # Where to export MySQL Workbench query results as CSV
│
├── outputs/
│   ├── tables/                        # 17 CSV summary & profiling tables (see Section 4)
│   └── charts/                        # 10 publication-grade PNG charts (see Section 5)
│
├── docs/                              # Documentation & business storytelling
│   ├── PROJECT_GUIDE.md               # This file — full explanation of everything
│   ├── project_brief.md               # Phase 0: Problem brief, 6 problem statements, KPI rules
│   ├── data_dictionary.md             # Engineered columns, dropped columns, table grains
│   ├── recommendations.md             # Phase 4: Finding -> Evidence -> Action -> Impact
│   └── executive_summary.md           # Phase 4: One-page leadership summary
│
├── notebooks/                         # Empty folder ready for optional Jupyter exploration
├── ml/
│   └── README.md                      # Phase 5 (optional): ML classifier & forecasting blueprint
└── dashboard/
    └── README.md                      # Phase 6 (optional): Power BI 3-page dashboard blueprint
```

---

## 2. What Each Python Script Does (`src/`)

| Script | Phase | Purpose | Main Outputs |
|--------|-------|---------|--------------|
| `src/config.py` | Shared | Stores all paths relative to project root, loads `.env` if `python-dotenv` is installed, and defines status lists (`NON_DELIVERABLE_STATUSES`, `AT_RISK_STATUSES`, `FULFILLED_STATUSES`). | Imported by other scripts |
| `src/01_data_prep.py` | Phase 1 | Reads CSV safely (`latin-1`), profiles raw nulls/duplicates/dtypes, converts column names to `snake_case`, parses order & shipping timestamps, verifies `delivery_status` vs. `late_delivery_risk` (0 mismatches!), drops 10 PII/null/duplicate columns only after verifying equality, creates 10 engineered features, and splits into 4 PK/FK-verified relational tables. | `data/processed/*.csv`, `outputs/tables/raw_data_profile.csv`, `cleaned_data_profile.csv`, `raw_column_descriptions.csv` |
| `src/02_load_mysql.py` | Phase 1 | Connects to MySQL 8.0+ via SQLAlchemy + PyMySQL, optionally creates tables (`--init-schema`) or truncates cleanly (`--replace`), bulk-loads all 4 tables in FK-safe order (`customers` → `products` → `orders` → `order_items`), and prints row-count checks. | Populated MySQL database `dataco_supply_chain` |
| `src/03_kpi_and_eda.py` | Phase 3 | Loads the 4 normalized tables to enforce strict order vs. line-item grain. Calculates headline KPIs, segments by 10 dimensions, runs NumPy percentiles (`p10`–`p99`) and IQR outlier checks, computes MoM changes and running totals, and builds the cost-of-delay table. | 14 KPI & analysis CSVs in `outputs/tables/` |
| `src/04_visualizations.py` | Phase 3 | Reads the summary CSVs in `outputs/tables/` and builds 10 clean, despined Matplotlib charts with titles, axis labels, dynamic takeaway subtitles (`parse_math=False` so `$` renders cleanly), and source footers. | 10 PNGs in `outputs/charts/` |

---

## 3. What Each SQL File Does (`sql/`)

- **`sql/01_schema_and_load.sql`** — Creates the `dataco_supply_chain` database (`utf8mb4`) and 4 normalized InnoDB tables with proper data types, primary keys, foreign keys, and indexes on common filter/group columns (`order_month`, `order_status`, `shipping_mode`, `market + order_region`, `discount_band`).
- **`sql/02_analysis.sql`** — Answers every core question using **MySQL 8.0+ CTEs, JOINs, `GROUP BY`, `RANK()`, `DENSE_RANK()`, `LAG()`, and running totals**:
  - **Q0:** Executive baseline KPIs (orders, line items, fulfillment %, OTD%, late %, sales, profit, margin, profit/order).
  - **Q1A & Q1B (PS1):** Late delivery root causes by region × shipping mode (ranked by volume & rate) and by product category.
  - **Q2 & Q2B (PS3):** Shipping mode SLA comparison (scheduled vs. actual vs. delay days) and shipping mode profitability.
  - **Q3 (PS5):** Cost of delay — net sales & profit split across *On-Time/Early*, *Late (Exposed)*, and *Canceled/Suspected Fraud (Lost)*.
  - **Q4A, Q4B, Q4C (PS6):** Unprofitable categories, worst 20 products by net profit, and profitability by discount band (`0%` to `21%+`).
  - **Q5 (PS8):** Market & region comparison ranking profit vs. delay rate.
  - **Q6A, Q6B, Q6C (PS11):** Order status distribution, risk concentration by market/region, and fraud/cancellation by payment type.
  - **Q7 (Trend):** Monthly order volume, late rate, MoM changes (`LAG`), running net sales, and running late orders.
  - Every query already has its verified one-line `-- Insight:` comment underneath it.

---

## 4. Guide to All 17 Output Tables (`outputs/tables/`)

| File | Contents |
|------|----------|
| `raw_column_descriptions.csv` | Copy of official field descriptions from `DescriptionDataCoSupplyChain.csv` |
| `raw_data_profile.csv` | Null count, null %, dtype, and unique count for every raw column |
| `cleaned_data_profile.csv` | Same profile after cleaning and feature engineering |
| `kpi_headline.csv` | All 23 headline KPIs (orders, OTD%, lead times, sales, profit, exposures) |
| `cost_of_delay_summary.csv` | Revenue & profit split: Late (Exposed) vs. On-Time vs. Canceled/Fraud |
| `kpi_by_shipping_mode.csv` | SLA, delay, risk, and profit metrics for First, Second, Same Day, Standard |
| `kpi_by_market.csv` | Metrics for Africa, Europe, LATAM, Pacific Asia, USCA |
| `kpi_by_region.csv` | Metrics for all 23 global order regions |
| `kpi_by_region_mode.csv` | All 92 region × shipping mode combinations |
| `kpi_by_customer_segment.csv` | Consumer, Corporate, Home Office comparison |
| `kpi_by_order_status.csv` | All 9 order statuses (`COMPLETE`, `CLOSED`, `PENDING`, `ON_HOLD`, etc.) |
| `kpi_by_payment_type.csv` | `CASH`, `DEBIT`, `PAYMENT`, `TRANSFER` risk & profit comparison |
| `kpi_by_category.csv` | All 50 product categories (line-item grain) |
| `kpi_by_product.csv` | All 118 products with net sales, total profit, gross loss, discount % |
| `kpi_by_discount_band.csv` | Metrics across `0%`, `1-5%`, `6-10%`, `11-15%`, `16-20%`, `21%+` |
| `numpy_percentiles_outliers.csv` | `p10`–`p99`, IQR fences, and outlier counts/percentages |
| `monthly_trend_mom.csv` | 37 months (`2015-01`–`2018-01`) with MoM deltas and cumulative totals |

---

## 5. Guide to All 10 Charts (`outputs/charts/`)

| Chart | Problem | What It Shows |
|-------|---------|---------------|
| `01_late_rate_by_shipping_mode.png` | PS3 | Late rate % + scheduled vs. actual shipping days by tier |
| `02_top_regions_late_deliveries.png` | PS1 | Top 12 regions ranked by late delivery order volume (with rate %) |
| `03_late_rate_heatmap_region_mode.png` | PS1 & PS3 | 23 regions × 4 shipping modes late-rate heatmap |
| `04_monthly_late_rate_and_orders.png` | Trend | Monthly orders bar chart + monthly late rate line chart |
| `05_cost_of_delay_exposure.png` | PS5 | Net revenue & profit across Late, On-Time, and Canceled/Fraud |
| `06_top_unprofitable_categories.png` | PS6 | Top 12 categories by gross negative profit & loss-row share % |
| `07_discount_band_profit_margin.png` | PS6 | Weighted profit margin bars + unprofitable item % line by discount |
| `08_market_profit_vs_late_rate.png` | PS8 | Region bubble scatter (Late Rate vs. Margin, size = Net Sales) |
| `09_order_status_breakdown.png` | PS11 | Order status counts highlighting the 4 risk statuses in red |
| `10_fraud_cancel_by_payment_and_market.png` | PS11 | Suspected fraud & cancel rate by payment type and market |

---

## 6. Key Analytical Decisions & Data Quirks (Why This Project Is "Proper")

1. **Encoding:** Raw DataCo CSV uses `latin-1`, not `utf-8` (`01_data_prep.py` handles this automatically).
2. **Dropped columns verified first:** Before dropping `benefit_per_order`, `sales_per_customer`, `order_customer_id`, `order_item_cardprod_id`, and `product_category_id`, the script checks they are 100% identical to their canonical counterparts.
3. **Grain separation (zero double counting):** Each raw row is an **order line item** (`order_item_id`). Order counts, late rates, and fraud rates are computed from `orders` (65,752 rows); sales and profit come from `order_items` (180,519 rows).
4. **Excluding canceled/fraud from SLA denominators:** Raw `late_delivery_risk` marks canceled orders as `0`, which falsely inflates OTD% if not filtered. All delivery SLA KPIs filter `is_deliverable = 1` (62,897 orders).
5. **Weighted profit margin:** Always `SUM(profit) / SUM(net_sales)` — never the average of row-level `profit_margin`.
6. **Exposed vs. lost revenue:** Late orders usually still generate revenue, so **$18.08M** (late) is labeled *exposed*, while **$1.41M** (`CANCELED` + `SUSPECTED_FRAUD`) is labeled *lost*.
7. **Deterministic payment–status mapping (important caveat):** In this dataset, `TRANSFER` accounts for 100% of `CANCELED` and `SUSPECTED_FRAUD`, `DEBIT` for 100% of `ON_HOLD`, `PAYMENT` for 100% of `PAYMENT_REVIEW`, and `CASH` is 100% `CLOSED`. Flag this transparently as a potential business-rule or synthetic-data artifact!
8. **Late-2017 basket-size shift (important caveat):** From `2015-01` to `2017-09`, orders averaged **3.00 items/order** (`~$930K–$1.03M/mo`). From `2017-10` to `2018-01`, order count rose **+22%**, but basket size dropped to **1.02 items/order**, lowering Jan 2018 net sales to **$298K**.
9. **Anti-leakage rule for Phase 5 ML:** Never use post-order features (`days_for_shipping_real`, `delay_days`, `delivery_status`, `order_to_ship_days`, `shipping_date`) when predicting late delivery!

---

## 7. Quick Summary of Real Findings

- **Headline:** 65,752 orders, 180,519 items, **$33.05M** net sales, **$3.97M** profit (**12.00%** margin, **$60.33**/order), **44.05%** fulfilled, **57.31%** late (**42.69% OTD**).
- **PS1 (Root Causes):** Delays are systemic across regions (52.6%–60.0%), with **Western Europe** (5,585 late) and **Central America** (5,156) driving the highest volume.
- **PS3 (Shipping Mode):** **First Class is late 100.0%** (1.0d scheduled vs. 2.0d actual) and **Second Class is late 80.0%** (2.0d vs. 4.0d). Yet First Class is faster than Standard (2.0d vs. 3.99d) and earns the highest profit/order (**$63.81**).
- **PS5 (Cost of Delay):** **$18.08M** (54.7% of net sales, $2.14M profit) is exposed to late deliveries; **$1.41M** (4.3%, $160.5K profit) is lost to canceled/fraud orders.
- **PS6 (Unprofitable Items):** **18.71%** of line items lose money (**-$3.88M** gross loss). Only 3 SKUs are net negative overall; *Fishing* (**-$729K**) and *Cleats* (**-$453K**) leak the most dollars. Margin dips from **13.09%** (`0%` discount) to **11.65%** (`21%+`).
- **PS8 (Markets & Regions):** **Europe** ($1.17M profit) and **LATAM** ($1.12M) lead; **USCA** has the best margin (**12.39%**, $65.78/order); **Pacific Asia** lags (**$48.80**/order, 57.68% late).
- **PS11 (Risk & Fraud):** **10.92%** of orders are in risk statuses; **100%** of `CANCELED` (1,367) and `SUSPECTED_FRAUD` (1,488) come from **`TRANSFER`** (**15.79%** combined risk rate).

For the full prioritized action plan, read [docs/executive_summary.md](executive_summary.md) and [docs/recommendations.md](recommendations.md).

---

## 8. How to Re-Run Everything Yourself

Open PowerShell in `C:\Users\pc200\dataco-supply-chain-analytics`:

```powershell
# 1. Install all dependencies (needed once if you plan to load into MySQL)
pip install -r requirements.txt

# 2. Phase 1: Clean raw CSV & build 4 normalized CSVs
python src/01_data_prep.py

# 3. Phase 3: Compute KPIs, segments, NumPy percentiles/outliers & MoM trends
python src/03_kpi_and_eda.py

# 4. Phase 3: Regenerate all 10 Matplotlib charts
python src/04_visualizations.py
```

### Optional: Load Into MySQL 8.0 / Workbench (Phase 2 Live Execution)

1. Copy `.env.example` to `.env` and enter your MySQL host, user, and password.
2. Run `sql/01_schema_and_load.sql` in MySQL Workbench (or pass `--init-schema` below).
3. Load the normalized tables:
   ```powershell
   python src/02_load_mysql.py --replace
   ```
4. Execute `sql/02_analysis.sql` in MySQL Workbench and export query results to `sql/results/` if desired.

---

## 9. 60-Second Interview / Portfolio Pitch

> "I analyzed 65,752 global orders (180,519 line items, $33M net sales) from DataCo using a normalized 4-table MySQL 8.0 schema and a reproducible Pandas/NumPy/Matplotlib pipeline. I separated order-level and line-item grains and excluded canceled/fraud orders from SLA denominators so KPIs wouldn't distort. The biggest surprise was that late deliveries aren't mainly a geography problem—they're a shipping-SLA problem: First Class missed its 1-day SLA 100% of the time (actual 2 days), yet it was still faster than Standard and generated the highest profit per order ($63.81). On the financial side, 18.7% of line items lost money (-$3.88M gross loss vs. $3.97M net profit), and 100% of canceled and suspected-fraud orders ($1.41M) came from `TRANSFER` payments. I also flagged two dataset caveats—a deterministic payment-to-status mapping and a late-2017 basket-size drop from 3.0 to 1.0 items per order—and turned each problem statement into a quantified recommendation."
