# DataCo Global Supply Chain Analytics

**End-to-end SQL & Python analysis of 65,752 global orders (180,519 line items, $33.05M net sales)** diagnosing late deliveries, shipping-mode SLA mismatches, margin leakage, regional profitability, and order-status risk—with quantified business recommendations.

> **Quick Links:** [Executive Summary](docs/executive_summary.md) · [Quantified Recommendations](docs/recommendations.md) · [SQL Analysis (MySQL 8.0)](sql/02_analysis.sql) · [Visual HTML Report](report.html) · [Full Project Guide](docs/PROJECT_GUIDE.md)

---

## Headline Results (`2015-01` to `2018-01`)

| KPI | Value | Analytical Context |
|-----|-------|--------------------|
| **Total Orders / Line Items** | **65,752** / **180,519** | 5 global markets · 23 regions · 37 months |
| **Net Sales / Total Profit** | **$33.05M** / **$3.97M** | **12.00%** weighted margin · **$60.33** profit/order |
| **On-Time Delivery Rate (OTD%)** | **42.69%** | **57.31% late** (36,048 of 62,897 deliverable orders) |
| **Fulfillment Rate** | **44.05%** | `COMPLETE` (21,716) + `CLOSED` (7,249) |
| **Revenue Exposed to Late Orders** | **$18.08M** (54.7%) | **$2.14M** profit exposed *(not assumed 100% lost)* |
| **Revenue Lost (Cancel / Fraud)** | **$1.41M** (4.3%) | **$160.5K** profit lost (2,855 orders) |
| **Unprofitable Line Items** | **18.71%** | **-$3.88M** gross negative profit across loss rows |

---

## Top 3 Findings

1. **Late deliveries are a shipping-SLA mismatch, not a geography problem (PS1 & PS3):**
   Late rates are nearly flat across every market (`56.6%–57.7%`), yet **First Class misses SLA 100.0% of the time** (1.0d scheduled vs. 2.0d actual) and **Second Class misses 80.0%** (2.0d vs. 4.0d — identical to Standard's 3.99d). Because First Class is still *faster* than Standard and earns the **highest profit per order ($63.81)**, the right fix is recalibrating SLAs and cutting dispatch lag—not pushing buyers onto Standard.
2. **Negative-profit line items nearly rival total net profit (PS5 & PS6):**
   Only **3 products** have negative net total profit (*SOLE E35 Elliptical*: -$965, *Bushnell Pro X7*: -$256, *SOLE E25 Elliptical*: -$170), yet **18.71%** of all line items lose money—accumulating **-$3.88M** in gross losses vs. **$3.97M** net profit. *Fishing* (**-$729K**) and *Cleats* (**-$453K**) leak the most dollars, and weighted margin declines from **13.09%** (`0%` discount) to **11.65%** (`21%+`).
3. **100% of cancel & fraud risk concentrates in `TRANSFER` payments (PS8 & PS11):**
   All **1,367** `CANCELED` (`7.56%`) and **1,488** `SUSPECTED_FRAUD` (`8.23%`) orders come from **`TRANSFER`** payments (**15.79%** combined risk rate). Meanwhile, **Pacific Asia** is #2 in order volume (`17,577` orders) yet lags on profit per order (**$48.80** vs. **$65.78** in USCA).

---

## Key Visuals

![Shipping Mode SLA Performance](outputs/charts/01_late_rate_by_shipping_mode.png)
![Cost of Delay Exposure](outputs/charts/05_cost_of_delay_exposure.png)
![Region Comparison Bubble Scatter](outputs/charts/08_market_profit_vs_late_rate.png)

*(All 10 annotated charts live in [outputs/charts/](outputs/charts/), or view them together inside the self-contained [report.html](report.html).)*

---

## Prioritized Business Actions

| Priority | Recommended Action | Expected Impact |
|----------|--------------------|-----------------|
| **1** | Recalibrate First/Second Class promised SLAs (1d→2d, 2d→4d) & audit dispatch lag | Addresses **19,405** late orders (**53.8%** of all delays) while preserving **$63.81**/order |
| **2** | Add pre-fulfillment verification on `TRANSFER` orders | Screens **100%** of cancel/fraud exposure (**$1.41M** revenue / **$160.5K** profit) |
| **3** | Audit loss rows in top 5 categories & cap `>15%` discounts on low-margin lines | Cutting loss rows by **10%** recovers **~$388K** gross profit |
| **4** | Grow Pacific Asia basket size (2.35 vs. 3.00 items/order elsewhere) | Reaching global avg profit/order (**$60.33**) adds **~$203K** profit |

See full quantified analysis in [docs/recommendations.md](docs/recommendations.md) and data caveats (late-2017 basket-size shift & deterministic payment–status coupling) in [docs/executive_summary.md](docs/executive_summary.md).

---

## Core Problem Statements Covered

| # | Theme | Question |
|---|-------|----------|
| 1 | Delivery & Logistics | **Late delivery root causes:** Which regions, shipping modes, and categories drive the most late deliveries? |
| 3 | Delivery & Logistics | **Shipping mode performance:** Is First Class actually faster and more reliable than Standard Class? |
| 5 | Profit & Revenue | **Cost of delay:** How much net revenue and profit are exposed to late vs. canceled/fraud orders? |
| 6 | Profit & Revenue | **Unprofitable products:** Which categories and products generate negative profit, and why? |
| 8 | Customers & Markets | **Market & region comparison:** Which markets are most profitable vs. problematic? |
| 11 | Operations & Risk | **Order status & fraud:** What share of orders are canceled, suspected fraud, or on hold, and where do they concentrate? |

---

## Tech Stack & Analytical Guardrails

- **Python (`Pandas`, `NumPy`, `Matplotlib`):** `latin-1` safe ingestion, column profiling, duplicate verification before dropping 10 redundant/PII columns, feature engineering (`delay_days`, `is_late`, `is_deliverable`, `order_to_ship_days`, `profit_margin`, `discount_band`), NumPy percentiles/IQR outlier detection, MoM trends, and 10 publication-grade charts.
- **MySQL 8.0 (`sql/`):** Normalized 4-table InnoDB schema (`customers`, `products`, `orders`, `order_items`) with verified PK/FK integrity, indexes, CTEs, multi-table JOINs, `RANK()` / `DENSE_RANK()`, `LAG()`, and running totals.
- **Strict Grain & Metric Hygiene:** Order metrics (`OTD%`, fraud rate) use `orders` (65,752 rows) while financial metrics use `order_items` (180,519 rows); `CANCELED` and `SUSPECTED_FRAUD` are excluded from delivery SLA denominators; aggregate margins are weighted (`SUM(profit)/SUM(net_sales)`).

---

## Repository Structure

```text
dataco-supply-chain-analytics/
├── README.md                  # Storefront summary (KPIs, visuals, findings, setup)
├── report.html                # Self-contained visual executive report (all 10 charts embedded)
├── requirements.txt           # Python dependencies
├── .env.example               # Raw data path & MySQL credentials template
├── data/                      # (.gitignored) raw CSVs & 4 normalized processed CSVs
├── src/
│   ├── config.py              # Paths, .env config & shared constants
│   ├── 01_data_prep.py        # Phase 1: Profile, clean, engineer features, split tables
│   ├── 02_load_mysql.py       # Phase 1: Bulk-load normalized tables into MySQL 8.0
│   ├── 03_kpi_and_eda.py      # Phase 3: KPIs, segments, NumPy checks & MoM trends
│   ├── 04_visualizations.py   # Phase 3: 10 annotated Matplotlib charts
│   └── 05_build_report.py     # Builds self-contained report.html
├── sql/
│   ├── 01_schema_and_load.sql # MySQL 8.0 normalized DDL + indexes
│   └── 02_analysis.sql        # Phase 2: All 6 problem statements + verified insights
├── outputs/
│   ├── charts/                # 10 PNG charts (committed for README preview)
│   └── tables/                # (.gitignored) 17 generated KPI summary CSVs
├── docs/
│   ├── PROJECT_GUIDE.md       # Full file-by-file walkthrough & interview pitch
│   ├── project_brief.md       # Scope, problem statements & metric rules
│   ├── data_dictionary.md     # Engineered features & dropped columns
│   ├── executive_summary.md   # One-page leadership summary
│   ├── recommendations.md     # Finding -> Evidence -> Action -> Impact
│   └── portfolio_copy.md      # Resume bullets & LinkedIn post copy
├── ml/                        # Phase 5 (optional): Late-delivery ML & forecasting plan
└── dashboard/                 # Phase 6 (optional): Power BI dashboard plan
```

---

## How to Reproduce

```bash
# 1. Install dependencies
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# 2. Place Kaggle CSVs in data/raw/ (or copy .env.example -> .env and set DATACO_RAW_DIR)

# 3. Clean & split into 4 normalized tables
python src/01_data_prep.py

# 4. (Optional) Load into MySQL 8.0 & run sql/02_analysis.sql in Workbench
python src/02_load_mysql.py --init-schema --replace

# 5. Compute KPIs, generate all 10 charts & rebuild visual report.html
python src/03_kpi_and_eda.py
python src/04_visualizations.py
python src/05_build_report.py
```
