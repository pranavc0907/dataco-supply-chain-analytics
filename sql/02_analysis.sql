-- ============================================================================
-- Phase 2: Business SQL Analysis (MySQL 8.0+)
-- Database: dataco_supply_chain
-- ============================================================================
-- BUSINESS QUESTIONS ANSWERED:
--   Q0. Executive Baseline KPIs (overall orders, revenue, profit, OTD%, fulfillment%)
--   Q1 (PS1). Late Delivery Root Causes: Which regions, shipping modes, and
--             categories drive the most late deliveries (volume + rate)?
--   Q2 (PS3). Shipping Mode Performance: Is First Class faster and more reliable
--             than Standard Class, Second Class, and Same Day?
--   Q3 (PS5). Cost of Delay: How much net revenue and profit are exposed to late
--             deliveries vs. lost on CANCELED / SUSPECTED_FRAUD orders?
--   Q4 (PS6). Unprofitable Products: Which categories and products generate
--             negative profit, and is discount depth / cancellation driving it?
--   Q5 (PS8). Market & Region Comparison: Which markets and regions are most
--             profitable/reliable vs. high-revenue but problematic?
--   Q6 (PS11). Order Status & Fraud Risk: What share of orders are canceled,
--              suspected fraud, on hold, or in payment review, and where do
--              they concentrate?
--   Q7 (Trend). Monthly Delivery & Profit Trend: MoM change (LAG) + running
--               cumulative revenue & late orders.
--
-- GRAIN NOTE:
--   - Order-level counts/rates use `orders` directly (never inflate via items).
--   - Financial metrics (net_sales, profit) aggregate from `order_items`.
--   - Delivery SLA rates filter `is_deliverable = 1` (excludes CANCELED & SUSPECTED_FRAUD).
-- ============================================================================

USE dataco_supply_chain;

-- ----------------------------------------------------------------------------
-- Q0: Executive Baseline KPIs
-- ----------------------------------------------------------------------------
WITH order_kpis AS (
    SELECT
        COUNT(*) AS total_orders,
        COUNT(CASE WHEN order_status IN ('COMPLETE', 'CLOSED') THEN 1 END) AS fulfilled_orders,
        COUNT(CASE WHEN is_deliverable = 1 THEN 1 END) AS deliverable_orders,
        COUNT(CASE WHEN is_deliverable = 1 AND is_late = 1 THEN 1 END) AS late_orders,
        COUNT(CASE WHEN is_deliverable = 1 AND is_late = 0 THEN 1 END) AS on_time_orders,
        ROUND(AVG(CASE WHEN is_deliverable = 1 THEN days_for_shipping_real END), 2) AS avg_actual_ship_days,
        ROUND(AVG(CASE WHEN is_deliverable = 1 THEN days_for_shipment_scheduled END), 2) AS avg_scheduled_ship_days,
        ROUND(AVG(CASE WHEN is_deliverable = 1 THEN delay_days END), 2) AS avg_delay_days
    FROM orders
),
finance_kpis AS (
    SELECT
        COUNT(*) AS total_line_items,
        ROUND(SUM(gross_sales), 2) AS total_gross_sales,
        ROUND(SUM(net_sales), 2) AS total_net_sales,
        ROUND(SUM(profit), 2) AS total_profit,
        ROUND(SUM(profit) / NULLIF(SUM(net_sales), 0) * 100, 2) AS weighted_profit_margin_pct
    FROM order_items
)
SELECT
    o.total_orders,
    f.total_line_items,
    ROUND(o.fulfilled_orders / NULLIF(o.total_orders, 0) * 100, 2) AS fulfillment_rate_pct,
    o.deliverable_orders,
    o.late_orders,
    ROUND(o.late_orders / NULLIF(o.deliverable_orders, 0) * 100, 2) AS late_delivery_rate_pct,
    ROUND(o.on_time_orders / NULLIF(o.deliverable_orders, 0) * 100, 2) AS on_time_delivery_rate_pct,
    o.avg_actual_ship_days,
    o.avg_scheduled_ship_days,
    o.avg_delay_days,
    f.total_gross_sales,
    f.total_net_sales,
    f.total_profit,
    ROUND(f.total_profit / NULLIF(o.total_orders, 0), 2) AS profit_per_order,
    f.weighted_profit_margin_pct
FROM order_kpis o
CROSS JOIN finance_kpis f;
-- Insight: 65,752 orders (180,519 items), $33.05M net sales, $3.97M profit (12.00% margin, $60.33/order), 44.05% fulfilled, 57.31% late (42.69% OTD), +0.57d avg delay.


-- ----------------------------------------------------------------------------
-- Q1A (PS1): Late Delivery Root Causes — Region x Shipping Mode (Ranked)
-- ----------------------------------------------------------------------------
WITH region_mode AS (
    SELECT
        order_region,
        shipping_mode,
        COUNT(*) AS deliverable_orders,
        SUM(is_late) AS late_orders,
        ROUND(SUM(is_late) / NULLIF(COUNT(*), 0) * 100, 2) AS late_rate_pct,
        ROUND(AVG(delay_days), 2) AS avg_delay_days
    FROM orders
    WHERE is_deliverable = 1
    GROUP BY order_region, shipping_mode
)
SELECT
    order_region,
    shipping_mode,
    deliverable_orders,
    late_orders,
    late_rate_pct,
    avg_delay_days,
    RANK() OVER (ORDER BY late_orders DESC) AS volume_rank,
    DENSE_RANK() OVER (ORDER BY late_rate_pct DESC) AS rate_rank,
    ROUND(late_orders / NULLIF(SUM(late_orders) OVER (), 0) * 100, 2) AS share_of_all_late_pct
FROM region_mode
ORDER BY late_orders DESC
LIMIT 20;
-- Insight: Western Europe & Central America top late volume across Standard, First & Second Class (100% late for First Class in both regions).


-- ----------------------------------------------------------------------------
-- Q1B (PS1): Late Delivery Root Causes — Top Product Categories (Line-Item Grain)
-- ----------------------------------------------------------------------------
SELECT
    p.category_name,
    COUNT(oi.order_item_id) AS deliverable_items,
    SUM(o.is_late) AS late_items,
    ROUND(SUM(o.is_late) / NULLIF(COUNT(oi.order_item_id), 0) * 100, 2) AS late_rate_pct,
    ROUND(AVG(o.delay_days), 2) AS avg_delay_days,
    ROUND(SUM(CASE WHEN o.is_late = 1 THEN oi.net_sales ELSE 0 END), 2) AS late_net_sales,
    RANK() OVER (ORDER BY SUM(o.is_late) DESC) AS late_volume_rank
FROM order_items oi
INNER JOIN orders o ON oi.order_id = o.order_id
INNER JOIN products p ON oi.product_card_id = p.product_card_id
WHERE o.is_deliverable = 1
GROUP BY p.category_name
ORDER BY late_items DESC
LIMIT 15;
-- Insight: Cleats (13,496), Men's Footwear (12,121), Women's Apparel (11,476), and Indoor/Outdoor Games (10,565) drive the highest late item volume (~57% rate each).


-- ----------------------------------------------------------------------------
-- Q2 (PS3): Shipping Mode Performance — SLA vs. Actual Delivery
-- ----------------------------------------------------------------------------
SELECT
    o.shipping_mode,
    COUNT(DISTINCT o.order_id) AS deliverable_orders,
    ROUND(AVG(o.days_for_shipment_scheduled), 2) AS avg_scheduled_days,
    ROUND(AVG(o.days_for_shipping_real), 2) AS avg_actual_days,
    ROUND(AVG(o.delay_days), 2) AS avg_delay_days,
    ROUND(AVG(o.order_to_ship_days), 2) AS avg_order_to_ship_days,
    ROUND(SUM(o.is_late) / NULLIF(COUNT(*), 0) * 100, 2) AS late_rate_pct,
    ROUND((1 - SUM(o.is_late) / NULLIF(COUNT(*), 0)) * 100, 2) AS on_time_rate_pct,
    SUM(CASE WHEN o.delivery_status = 'Advance shipping' THEN 1 ELSE 0 END) AS early_orders,
    SUM(CASE WHEN o.delivery_status = 'Shipping on time' THEN 1 ELSE 0 END) AS exact_on_time_orders,
    SUM(CASE WHEN o.delivery_status = 'Late delivery' THEN 1 ELSE 0 END) AS late_orders
FROM orders o
WHERE o.is_deliverable = 1
GROUP BY o.shipping_mode
ORDER BY avg_actual_days ASC;
-- Insight: First Class is 100.0% late (1.0d sched vs 2.0d actual) and Second Class is 79.99% late (2.0d vs 4.0d); Standard Class is most reliable (39.85% late, -0.01d avg delay).


-- ----------------------------------------------------------------------------
-- Q2B (PS3): Shipping Mode Profitability Comparison
-- ----------------------------------------------------------------------------
SELECT
    o.shipping_mode,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(oi.net_sales), 2) AS net_sales,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND(SUM(oi.profit) / NULLIF(COUNT(DISTINCT o.order_id), 0), 2) AS profit_per_order,
    ROUND(SUM(oi.profit) / NULLIF(SUM(oi.net_sales), 0) * 100, 2) AS profit_margin_pct
FROM order_items oi
INNER JOIN orders o ON oi.order_id = o.order_id
GROUP BY o.shipping_mode
ORDER BY profit_per_order DESC;
-- Insight: First Class earns the highest profit/order ($63.81, 12.61% margin) despite 100% SLA misses—fix its promised SLA rather than pushing buyers to Standard ($60.28).


-- ----------------------------------------------------------------------------
-- Q3 (PS5): Cost of Delay — Exposure on Late vs. Cancelled / Fraud Orders
-- ----------------------------------------------------------------------------
WITH classified_items AS (
    SELECT
        oi.order_id,
        oi.order_item_id,
        oi.net_sales,
        oi.profit,
        CASE
            WHEN o.order_status IN ('CANCELED', 'SUSPECTED_FRAUD') THEN 'Canceled / Suspected Fraud'
            WHEN o.is_late = 1 THEN 'Late Delivery (Exposed)'
            ELSE 'On-Time / Early Delivery'
        END AS delivery_outcome
    FROM order_items oi
    INNER JOIN orders o ON oi.order_id = o.order_id
)
SELECT
    delivery_outcome,
    COUNT(DISTINCT order_id) AS orders,
    COUNT(order_item_id) AS line_items,
    ROUND(SUM(net_sales), 2) AS net_sales,
    ROUND(SUM(net_sales) / NULLIF(SUM(SUM(net_sales)) OVER (), 0) * 100, 2) AS share_of_sales_pct,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(SUM(profit) / NULLIF(SUM(SUM(profit)) OVER (), 0) * 100, 2) AS share_of_profit_pct,
    ROUND(SUM(profit) / NULLIF(SUM(net_sales), 0) * 100, 2) AS profit_margin_pct
FROM classified_items
GROUP BY delivery_outcome
ORDER BY net_sales DESC;
-- Insight: $18.08M net sales (54.7%, $2.14M profit) is exposed to late deliveries; $1.41M (4.3%, $160.5K profit) is lost on CANCELED/SUSPECTED_FRAUD orders.


-- ----------------------------------------------------------------------------
-- Q4A (PS6): Unprofitable Categories & Loss Drivers
-- ----------------------------------------------------------------------------
SELECT
    p.category_name,
    COUNT(oi.order_item_id) AS line_items,
    ROUND(SUM(oi.net_sales), 2) AS net_sales,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND(SUM(oi.profit) / NULLIF(SUM(oi.net_sales), 0) * 100, 2) AS profit_margin_pct,
    ROUND(AVG(oi.order_item_discount_rate) * 100, 2) AS avg_discount_pct,
    SUM(oi.is_unprofitable) AS unprofitable_items,
    ROUND(SUM(oi.is_unprofitable) / NULLIF(COUNT(oi.order_item_id), 0) * 100, 2) AS unprofitable_item_pct,
    ROUND(SUM(CASE WHEN oi.profit < 0 THEN oi.profit ELSE 0 END), 2) AS gross_negative_profit,
    RANK() OVER (ORDER BY SUM(oi.profit) ASC) AS worst_profit_rank
FROM order_items oi
INNER JOIN products p ON oi.product_card_id = p.product_card_id
GROUP BY p.category_name
ORDER BY unprofitable_item_pct DESC, gross_negative_profit ASC
LIMIT 15;
-- Insight: Every category is net profitable, but 18.71% of line items lose money (-$3.88M gross loss); Fishing (-$729K) & Cleats (-$453K) leak the most dollars.


-- ----------------------------------------------------------------------------
-- Q4B (PS6): Top 20 Products with Lowest Total Profit / Largest Loss
-- ----------------------------------------------------------------------------
SELECT
    p.product_card_id,
    p.product_name,
    p.category_name,
    COUNT(oi.order_item_id) AS line_items,
    ROUND(SUM(oi.net_sales), 2) AS net_sales,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND(SUM(CASE WHEN oi.profit < 0 THEN oi.profit ELSE 0 END), 2) AS total_loss_rows,
    ROUND(SUM(oi.is_unprofitable) / NULLIF(COUNT(oi.order_item_id), 0) * 100, 2) AS loss_row_pct,
    ROUND(AVG(oi.order_item_discount_rate) * 100, 2) AS avg_discount_pct,
    ROUND(SUM(CASE WHEN o.order_status IN ('CANCELED', 'SUSPECTED_FRAUD') THEN 1 ELSE 0 END)
          / NULLIF(COUNT(oi.order_item_id), 0) * 100, 2) AS cancel_fraud_pct
FROM order_items oi
INNER JOIN products p ON oi.product_card_id = p.product_card_id
INNER JOIN orders o ON oi.order_id = o.order_id
GROUP BY p.product_card_id, p.product_name, p.category_name
ORDER BY total_profit ASC
LIMIT 20;
-- Insight: Only 3 SKUs have negative net total profit: SOLE E35 Elliptical (-$965), Bushnell Pro X7 Rangefinder (-$256), and SOLE E25 Elliptical (-$170).


-- ----------------------------------------------------------------------------
-- Q4C (PS6 supporting): Profitability by Discount Band
-- ----------------------------------------------------------------------------
SELECT
    discount_band,
    COUNT(order_item_id) AS line_items,
    ROUND(SUM(net_sales), 2) AS net_sales,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(SUM(profit) / NULLIF(SUM(net_sales), 0) * 100, 2) AS profit_margin_pct,
    ROUND(AVG(profit), 2) AS avg_profit_per_item,
    ROUND(SUM(is_unprofitable) / NULLIF(COUNT(order_item_id), 0) * 100, 2) AS unprofitable_item_pct
FROM order_items
GROUP BY discount_band
ORDER BY FIELD(discount_band, '0%', '1-5%', '6-10%', '11-15%', '16-20%', '21%+');
-- Insight: Weighted profit margin declines from 13.09% (0% discount) to 11.65% (21%+ discount), while loss-row share edges up from 18.38% to 19.03%.


-- ----------------------------------------------------------------------------
-- Q5 (PS8): Market & Region Profitability and Reliability Comparison
-- ----------------------------------------------------------------------------
WITH order_metrics AS (
    SELECT
        market,
        order_region,
        COUNT(*) AS total_orders,
        COUNT(CASE WHEN is_deliverable = 1 THEN 1 END) AS deliverable_orders,
        SUM(CASE WHEN is_deliverable = 1 THEN is_late ELSE 0 END) AS late_orders,
        COUNT(CASE WHEN order_status IN ('CANCELED', 'SUSPECTED_FRAUD') THEN 1 END) AS cancel_fraud_orders
    FROM orders
    GROUP BY market, order_region
),
finance_metrics AS (
    SELECT
        o.market,
        o.order_region,
        ROUND(SUM(oi.net_sales), 2) AS net_sales,
        ROUND(SUM(oi.profit), 2) AS total_profit
    FROM order_items oi
    INNER JOIN orders o ON oi.order_id = o.order_id
    GROUP BY o.market, o.order_region
)
SELECT
    om.market,
    om.order_region,
    om.total_orders,
    fm.net_sales,
    fm.total_profit,
    ROUND(fm.total_profit / NULLIF(fm.net_sales, 0) * 100, 2) AS profit_margin_pct,
    ROUND(fm.total_profit / NULLIF(om.total_orders, 0), 2) AS profit_per_order,
    ROUND(om.late_orders / NULLIF(om.deliverable_orders, 0) * 100, 2) AS late_rate_pct,
    ROUND(om.cancel_fraud_orders / NULLIF(om.total_orders, 0) * 100, 2) AS cancel_fraud_pct,
    RANK() OVER (ORDER BY fm.total_profit DESC) AS profit_rank,
    RANK() OVER (ORDER BY om.late_orders / NULLIF(om.deliverable_orders, 0) DESC) AS worst_delay_rank
FROM order_metrics om
INNER JOIN finance_metrics fm
    ON om.market = fm.market AND om.order_region = fm.order_region
ORDER BY fm.total_profit DESC;
-- Insight: Europe ($1.17M) & LATAM ($1.12M) lead profit; USCA leads margin (12.39%); Pacific Asia lags ($48.80/order, 57.68% late); Western Europe combines high volume & 58.4% late.


-- ----------------------------------------------------------------------------
-- Q6A (PS11): Order Status Distribution & Financial Exposure
-- ----------------------------------------------------------------------------
SELECT
    o.order_status,
    COUNT(DISTINCT o.order_id) AS orders,
    ROUND(COUNT(DISTINCT o.order_id) / NULLIF(SUM(COUNT(DISTINCT o.order_id)) OVER (), 0) * 100, 2) AS order_share_pct,
    ROUND(SUM(oi.net_sales), 2) AS net_sales,
    ROUND(SUM(oi.profit), 2) AS total_profit
FROM orders o
INNER JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY o.order_status
ORDER BY orders DESC;
-- Insight: Risk statuses total 10.92% of orders: ON_HOLD (5.51%), SUSPECTED_FRAUD (2.26%), CANCELED (2.08%), and PAYMENT_REVIEW (1.07%).


-- ----------------------------------------------------------------------------
-- Q6B (PS11): High-Risk Order Concentration by Market & Region
-- ----------------------------------------------------------------------------
SELECT
    market,
    order_region,
    COUNT(*) AS total_orders,
    SUM(CASE WHEN order_status = 'CANCELED' THEN 1 ELSE 0 END) AS canceled_orders,
    SUM(CASE WHEN order_status = 'SUSPECTED_FRAUD' THEN 1 ELSE 0 END) AS suspected_fraud_orders,
    SUM(CASE WHEN order_status = 'ON_HOLD' THEN 1 ELSE 0 END) AS on_hold_orders,
    SUM(CASE WHEN order_status = 'PAYMENT_REVIEW' THEN 1 ELSE 0 END) AS payment_review_orders,
    ROUND(SUM(CASE WHEN order_status IN ('CANCELED', 'SUSPECTED_FRAUD', 'ON_HOLD', 'PAYMENT_REVIEW')
                   THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0) * 100, 2) AS total_risk_rate_pct,
    ROUND(SUM(CASE WHEN order_status = 'SUSPECTED_FRAUD' THEN 1 ELSE 0 END)
          / NULLIF(COUNT(*), 0) * 100, 2) AS fraud_rate_pct
FROM orders
GROUP BY market, order_region
ORDER BY total_risk_rate_pct DESC, suspected_fraud_orders DESC
LIMIT 15;
-- Insight: Overall risk rate is fairly flat across markets (10.3%–11.2%); Canada (3.56%) and West of USA (2.92%) show the highest suspected-fraud rates.


-- ----------------------------------------------------------------------------
-- Q6C (PS11): Suspected Fraud & Cancellation by Payment Type
-- ----------------------------------------------------------------------------
SELECT
    payment_type,
    COUNT(*) AS total_orders,
    SUM(CASE WHEN order_status = 'CANCELED' THEN 1 ELSE 0 END) AS canceled_orders,
    SUM(CASE WHEN order_status = 'SUSPECTED_FRAUD' THEN 1 ELSE 0 END) AS suspected_fraud_orders,
    ROUND(SUM(CASE WHEN order_status = 'SUSPECTED_FRAUD' THEN 1 ELSE 0 END)
          / NULLIF(COUNT(*), 0) * 100, 2) AS fraud_rate_pct,
    ROUND(SUM(CASE WHEN order_status = 'CANCELED' THEN 1 ELSE 0 END)
          / NULLIF(COUNT(*), 0) * 100, 2) AS cancel_rate_pct
FROM orders
GROUP BY payment_type
ORDER BY suspected_fraud_orders DESC;
-- Insight: 100% of CANCELED (1,367) & SUSPECTED_FRAUD (1,488) occur on TRANSFER (15.79% combined); DEBIT=100% of ON_HOLD; PAYMENT=100% of PAYMENT_REVIEW; CASH=100% CLOSED.


-- ----------------------------------------------------------------------------
-- Q7: Monthly Performance Trend — MoM Change (LAG) & Running Totals
-- ----------------------------------------------------------------------------
WITH monthly_orders AS (
    SELECT
        order_month,
        COUNT(*) AS total_orders,
        COUNT(CASE WHEN is_deliverable = 1 THEN 1 END) AS deliverable_orders,
        SUM(CASE WHEN is_deliverable = 1 THEN is_late ELSE 0 END) AS late_orders,
        ROUND(SUM(CASE WHEN is_deliverable = 1 THEN is_late ELSE 0 END)
              / NULLIF(COUNT(CASE WHEN is_deliverable = 1 THEN 1 END), 0) * 100, 2) AS late_rate_pct
    FROM orders
    GROUP BY order_month
),
monthly_finance AS (
    SELECT
        o.order_month,
        ROUND(SUM(oi.net_sales), 2) AS net_sales,
        ROUND(SUM(oi.profit), 2) AS total_profit
    FROM order_items oi
    INNER JOIN orders o ON oi.order_id = o.order_id
    GROUP BY o.order_month
)
SELECT
    mo.order_month,
    mo.total_orders,
    mo.late_orders,
    mo.late_rate_pct,
    ROUND(mo.late_rate_pct - LAG(mo.late_rate_pct) OVER (ORDER BY mo.order_month), 2) AS mom_late_rate_pp,
    mf.net_sales,
    ROUND((mf.net_sales - LAG(mf.net_sales) OVER (ORDER BY mo.order_month))
          / NULLIF(LAG(mf.net_sales) OVER (ORDER BY mo.order_month), 0) * 100, 2) AS mom_sales_pct,
    mf.total_profit,
    ROUND(SUM(mf.net_sales) OVER (ORDER BY mo.order_month), 2) AS running_net_sales,
    SUM(mo.late_orders) OVER (ORDER BY mo.order_month) AS running_late_orders
FROM monthly_orders mo
INNER JOIN monthly_finance mf ON mo.order_month = mf.order_month
ORDER BY mo.order_month;
-- Insight: Late rate stays ~55%–60% every month. From 2017-10 to 2018-01, orders jump +22% while basket size drops from 3.00 to 1.02 items/order, slashing monthly sales to $298K.
