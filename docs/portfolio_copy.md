# Portfolio Copy — Resume Bullets & LinkedIn Post

Copy, tweak tone to match your voice, and link directly to your live [GitHub repo](https://github.com/pranavc0907/dataco-supply-chain-analytics) and [interactive visual report](https://pranavc0907.github.io/dataco-supply-chain-analytics/report.html).

---

## Resume Bullets (Pick 2–3 Depending on Role)

**Compact (2 bullets — Data Analyst / BI Analyst):**
- **DataCo Global Supply Chain Analytics** | *Python (Pandas, NumPy, Matplotlib), MySQL 8.0*
  - Modeled **180,519 order line items (65,752 orders, $33.05M net sales)** into a PK/FK-verified 4-table MySQL 8.0 schema and built a reproducible Python KPI pipeline separating order-level and line-item grains (CTEs, `RANK`, `LAG`, running totals, NumPy IQR outlier checks).
  - Uncovered that **First Class missed its 1-day SLA 100%** (actual 2.0d) despite earning the highest profit/order (**$63.81**), **18.7%** of line items lost **-$3.88M** gross profit, and **100%** of cancel/fraud orders (**$1.41M**) originated on `TRANSFER`—delivering quantified recommendations addressing **19,405** late orders and **~$388K** recoverable profit (at a 10% loss-row cut).

**Alternate short bullets (if formatting as 3 bullets):**
- Cleaned and normalized **180.5K** global supply chain rows into a 4-table **MySQL 8.0** schema, writing analytical queries with CTEs, `RANK()`, `LAG()`, and running totals across 6 business problem statements.
- Identified root causes behind a **57.3%** late-delivery rate (**$18.08M** revenue exposed), revealing an SLA mismatch (**First Class 100% late, Second Class 80% late**) rather than a regional bottleneck.
- Built 10 executive **Matplotlib** charts and quantified margin/risk levers: **18.7%** unprofitable line items (**-$3.88M** gross loss), **100%** of cancel/fraud concentrated on `TRANSFER` (**$1.41M**), and a **25.8%** profit/order gap in Pacific Asia.

---

## Short LinkedIn Post

> I just finished an end-to-end supply chain analytics project on **65,752 global orders ($33.05M net sales)** — and 3 assumptions I started with turned out to be completely wrong once I looked at the real data.
>
> **What I built:**
> - Cleaned & normalized 180,519 line items into a 4-table **MySQL 8.0** schema (`customers`, `products`, `orders`, `order_items`)
> - Answered 6 business questions with SQL CTEs, `RANK()`, `LAG()`, and running totals
> - Built a reproducible **Pandas / NumPy / Matplotlib** pipeline with 10 annotated charts + a one-page executive report
>
> **3 findings that surprised me:**
> 1. **Late deliveries weren't a geography problem — they were an SLA problem.** Late rates sat around 57% in every region, while **First Class missed its 1-day SLA 100% of the time** (actual: 2 days). Yet it was still faster than Standard and generated the highest profit/order ($63.81).
> 2. **Net-profit averages hide big leaks.** Only 3 products had negative total profit, but **18.7% of line items lost money** — totaling **-$3.88M in gross losses**, nearly matching the company's entire **$3.97M** net profit.
> 3. **100% of cancellations & suspected fraud ($1.41M) came from one payment type (`TRANSFER`)** — a 15.8% combined risk rate (and a reminder to always check whether a pattern reflects real workflow rules vs. dataset labeling!).
>
> Every finding ends with a quantified action and an honest data-quality caveat (like a late-2017 basket-size drop from 3.0 to 1.0 items/order).
>
> Full code, SQL queries, executive summary & live visual report:
> Repo: https://github.com/pranavc0907/dataco-supply-chain-analytics
> Live report: https://pranavc0907.github.io/dataco-supply-chain-analytics/report.html
>
> #DataAnalytics #SQL #Python #SupplyChain #Pandas #PortfolioProject
